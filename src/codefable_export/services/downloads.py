"""Platform metadata and HTTPS transfers. Signed URLs never enter the queue."""

import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess as sp
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from codefable_export.core.model import FORMATS, VIDEO, Item, Options, State, qualities

from .library import local, reference
from .media import BIN, convert, inspect

LIMIT = 16 * 1024**3
Progress = Callable[[int, int], None]


def ref_url(ref: str) -> str:
    playlist = ref.startswith("list:")
    key = ref.split(":", 1)[-1]
    url = "https://www.youtube.com/" + ("playlist?list=" if playlist else "watch?v=") + key
    prefix = ref.partition(":")[0]
    hosts = {
        "ig": "www.instagram.com/p/",
        "tt": "www.tiktok.com/",
        "short": "",
        "sc": "soundcloud.com/",
    }
    if prefix in hosts:
        url = "https://" + hosts[prefix] + key + ("/" if prefix in ("ig", "short") else "")
    if reference(url).ref != ref:
        raise ValueError("Identificador inválido.")
    return url


def _kill_tree(proc: sp.Popen) -> None:
    sp.run(
        [
            str(Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"),
            "/T",
            "/F",
            "/PID",
            str(proc.pid),
        ],
        creationflags=sp.CREATE_NO_WINDOW,
        capture_output=True,
    )
    if proc.poll() is None:
        proc.kill()


def _ytdlp_env() -> dict[str, str]:
    return {
        **os.environ,
        "PYINSTALLER_RESET_ENVIRONMENT": "1",
        "DENO_NO_UPDATE_CHECK": "1",
        "DENO_NO_PROMPT": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    }


def _ytdlp_error(stderr: str) -> str:
    reason = stderr.lower()
    if "drm" in reason:
        return "Esta mídia possui proteção DRM e não pode ser baixada."
    if "blocked" in reason or "forbidden" in reason or "403" in reason:
        return "A plataforma bloqueou o acesso a este item."
    if "sign in" in reason or "private" in reason:
        return "A plataforma exige login ou restringiu este vídeo. Importe uma cópia local."
    if "requested format" in reason:
        return "A plataforma não disponibilizou uma faixa compatível."
    if "file is larger than max-filesize" in reason:
        return "O vídeo excede o limite de 16 GB."
    return "Fonte indisponível. Verifique o link, a conexão e o acesso público."


def metadata(ref: str, stop: threading.Event, selector: str = "") -> dict:
    playlist = ref.startswith("list:")
    url = ref_url(ref)
    args = [
        str(BIN / "yt-dlp.exe"),
        "--ignore-config",
        "--no-plugin-dirs",
        "--no-cache-dir",
        "--no-remote-components",
        "--no-js-runtimes",
        "--js-runtimes",
        f"deno:{BIN / 'deno.exe'}",
        "--no-warnings",
        "--socket-timeout",
        "12",
        "--retries",
        "1",
        "--extractor-retries",
        "1",
        "--encoding",
        "utf-8",
        "--skip-download",
        "--dump-single-json",
    ]
    args += (
        ["--flat-playlist", "--playlist-end", "501"]
        if playlist
        else ["--no-playlist"] + (["-f", selector] if selector else [])
    )
    args.append(url)
    if stop.is_set():
        raise InterruptedError
    with sp.Popen(
        args,
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        stdin=sp.DEVNULL,
        creationflags=sp.CREATE_NO_WINDOW,
        env=_ytdlp_env(),
    ) as proc:
        until = time.monotonic() + 100
        while True:
            try:
                data, err = proc.communicate(timeout=0.25)
                break
            except sp.TimeoutExpired:
                if stop.is_set() or time.monotonic() > until:
                    _kill_tree(proc)
                    if stop.is_set():
                        raise InterruptedError
                    raise ValueError("A plataforma demorou para responder. Tente novamente.")
    if proc.returncode:
        raise ValueError(_ytdlp_error(err.decode(errors="replace")))
    return json.loads(data)


def _fmt_size(f: dict, duration: float) -> int:
    size = f.get("filesize") or f.get("filesize_approx") or 0
    if not size and duration > 0:
        rate = f.get("tbr") or f.get("vbr") or f.get("abr") or 0
        if rate:
            size = int(float(rate) * 1000 / 8 * duration)
    return int(size)


def estimate_sizes(info: dict) -> dict[str, int]:
    duration = float(info.get("duration") or 0)
    formats = info.get("formats") or ([info] if info.get("url") else [])
    videos = [f for f in formats if f.get("vcodec") and f.get("vcodec") != "none"]
    audios = [
        f
        for f in formats
        if f.get("acodec")
        and f.get("acodec") != "none"
        and (not f.get("vcodec") or f.get("vcodec") == "none")
    ]

    def best_audio(prefix: str = "") -> int:
        pool = (
            [f for f in audios if str(f.get("acodec") or "").startswith(prefix)] if prefix else []
        )
        pool = pool or audios
        if not pool:
            return 0
        best = max(
            pool, key=lambda f: (float(f.get("abr") or f.get("tbr") or 0), _fmt_size(f, duration))
        )
        return _fmt_size(best, duration)

    def best_video(fmt: str, max_h: int) -> int:
        if not videos:
            return 0
        candidates = [f for f in videos if not max_h or (f.get("height") or 0) <= max_h]
        if not candidates:
            candidates = [min(videos, key=lambda f: f.get("height") or 99999)]
        pref = "avc1" if fmt == "MP4" else "vp9" if fmt == "WebM" else ""
        preferred = (
            [f for f in candidates if str(f.get("vcodec") or "").startswith(pref)] if pref else []
        )
        pool = preferred or candidates
        best = max(
            pool,
            key=lambda f: (
                int(f.get("height") or 0),
                float(f.get("tbr") or f.get("vbr") or 0),
                _fmt_size(f, duration),
            ),
        )
        total = _fmt_size(best, duration)
        if not best.get("acodec") or best.get("acodec") == "none":
            total += best_audio("mp4a" if fmt == "MP4" else "opus" if fmt == "WebM" else "")
        return total

    estimates: dict[str, int] = {}
    for fmt in FORMATS:
        for q in qualities(fmt):
            key = f"{fmt}|{q}"
            if fmt in ("MP3", "M4A"):
                if duration > 0:
                    estimates[key] = int(int(q.split()[0]) * 1000 / 8 * duration)
                else:
                    estimates[key] = best_audio("mp4a" if fmt == "M4A" else "")
            elif fmt == "WAV":
                estimates[key] = int(48000 * 2 * 3 * duration) if duration > 0 else best_audio()
            elif fmt == "FLAC":
                estimates[key] = int(900 * 1000 / 8 * duration) if duration > 0 else best_audio()
            else:
                max_h = 0 if q == "Original" else int(q[:-1])
                estimates[key] = best_video(fmt, max_h)
    return {k: v for k, v in estimates.items() if v > 0}


def probe(ref: str, stop: threading.Event) -> dict:
    info = metadata(ref, stop, "")
    return dict(
        title=info.get("title") or "",
        seconds=float(info.get("duration") or 0),
        estimates=estimate_sizes(info),
    )


def playlist_items(ref: str, stop: threading.Event) -> list[Item]:
    entries = metadata(ref, stop).get("entries", [])
    if not entries:
        raise ValueError("Playlist vazia ou indisponível.")
    if len(entries) > 500:
        raise ValueError("Playlist acima de 500 itens. Importe os links em lotes menores.")
    result = []
    for entry in entries:
        if not entry or not re.fullmatch(r"[a-zA-Z0-9_-]{11}", entry.get("id") or ""):
            continue
        item = reference("https://youtu.be/" + entry["id"])
        item.title = entry.get("title") or item.title
        result.append(item)
    if not result:
        raise ValueError("Nenhum vídeo disponível na playlist.")
    return result


def validate_url(url: str):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or not re.fullmatch(
            r"v[0-9]+-[a-z0-9-]+\.tiktok\.com|[a-z0-9.-]+\.(?:googlevideo\.com|cdninstagram\.com|fbcdn\.net|tiktokcdn\.com|tiktokcdn-us\.com|tiktokcdn-eu\.com|tiktokv\.com|sndcdn\.com)",
            u.netloc,
        )
        or (u.netloc.endswith(".googlevideo.com") and u.path != "/videoplayback")
    ):
        raise ValueError("Endereço de mídia recusado.")
    for addr in socket.getaddrinfo(u.netloc, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(str(addr[4][0])).is_global:
            raise ValueError("Endereço privado recusado.")


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def transfer(
    track: dict, dest: Path, stop: threading.Event, report: Callable[[int], None], budget: int
) -> int:
    url = track["url"]
    validate_url(url)
    headers = {
        k: v
        for k, v in track.get("http_headers", {}).items()
        if k.lower() in ("user-agent", "accept", "referer", "origin", "accept-language")
    }
    client = build_opener(ProxyHandler({}), Redirects())
    size = track.get("filesize") or 0
    received = 0
    with dest.open("xb") as file:
        while not size or received < size:
            if stop.is_set():
                raise InterruptedError
            end = received + 8 * 1024**2 - 1
            if size:
                end = min(end, size - 1)
            req = Request(url, headers={**headers, "Range": f"bytes={received}-{end}"})
            with client.open(req, timeout=12) as response:
                if response.headers.get_content_maintype() not in ("video", "audio"):
                    raise ValueError("Resposta sem mídia válida.")
                if response.status == 206:
                    m = re.fullmatch(
                        r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
                    )
                    if not m or int(m[1]) != received:
                        raise ValueError("Trecho de mídia incompleto.")
                    total = int(m[3])
                elif response.status == 200 and not received:
                    total = int(response.headers.get("Content-Length", "0"))
                else:
                    raise ValueError("Resposta de mídia inesperada.")
                if not 0 < total <= budget or (size and total != size):
                    raise ValueError("Tamanho de mídia inválido ou acima de 16 GB.")
                size = total
                if shutil.disk_usage(dest.parent).free < size - received:
                    raise ValueError("Espaço insuficiente para o download.")
                before = received
                while chunk := response.read(256 * 1024):
                    if stop.is_set():
                        raise InterruptedError
                    received += len(chunk)
                    if received > size:
                        raise ValueError("Tamanho de mídia inconsistente.")
                    file.write(chunk)
                    report(received)
                if before == received:
                    raise ValueError("Transferência interrompida.")
    return received


def selector(o: Options) -> str:
    if o.fmt not in VIDEO:
        if o.fmt == "M4A":
            return "ba[acodec^=mp4a]/ba/b"
        return "ba/b"
    limit = "" if o.quality == "Original" else f"[height<={int(o.quality[:-1])}]"
    if o.fmt == "MP4":
        return f"bv[vcodec^=avc1]{limit}+ba[acodec^=mp4a]/bv[vcodec^=avc1]{limit}+ba/bv{limit}+ba/b{limit}/bv+ba/b/bv"
    if o.fmt == "WebM":
        return f"bv[vcodec^=vp9]{limit}+ba[acodec^=opus]/bv{limit}+ba/b{limit}/bv+ba/b/bv"
    return f"bv{limit}+ba/b{limit}/bv+ba/b/bv"


def allowed(info: dict, ref: str) -> list[dict]:
    if info.get("_type") in ("playlist", "multi_video"):
        raise ValueError("Use o link de um vídeo individual.")
    if ref.startswith("tt:") and info.get("id") != ref.split("/")[-1]:
        raise ValueError("Vídeo divergente.")
    if (
        (ref.startswith("v:") and info.get("id") != ref[2:])
        or info.get("is_live")
        or info.get("live_status") == "is_upcoming"
    ):
        raise ValueError("Este vídeo não está disponível como arquivo.")
    tracks = info.get("requested_formats") or [info]
    if len(tracks) > 2 or any(t.get("has_drm") or t.get("protocol") != "https" for t in tracks):
        raise ValueError("Não há mídia HTTPS disponível sem proteção.")
    return tracks


def fetch_media(
    ref: str,
    fmt_selector: str,
    dest_dir: Path,
    stop: threading.Event,
    progress: Progress,
    on_meta: Callable[[str, float, int], None],
) -> tuple[Path, str]:
    url = ref_url(ref)
    if stop.is_set():
        raise InterruptedError
    args = [
        str(BIN / "yt-dlp.exe"),
        "--ignore-config",
        "--no-plugin-dirs",
        "--no-cache-dir",
        "--no-remote-components",
        "--no-js-runtimes",
        "--js-runtimes",
        f"deno:{BIN / 'deno.exe'}",
        "--ffmpeg-location",
        str(BIN),
        "--no-warnings",
        "--socket-timeout",
        "15",
        "--retries",
        "3",
        "--extractor-retries",
        "2",
        "--encoding",
        "utf-8",
        "--no-playlist",
        "--concurrent-fragments",
        "8",
        "--http-chunk-size",
        "10M",
        "--buffer-size",
        "16K",
        "--max-filesize",
        "16G",
        "--match-filter",
        "!is_live & live_status!=is_upcoming",
        "--newline",
        "--progress",
        "--progress-template",
        "download:PROGRESS:%(progress.downloaded_bytes)s:%(progress.total_bytes)s:%(progress.total_bytes_estimate)s:%(progress.eta)s",
        "--print",
        "before_dl:META:%(duration)s|%(filesize,filesize_approx)s|%(title)s",
        "--print",
        "after_move:FILE:%(filepath)s",
        "-f",
        fmt_selector,
        "-o",
        str(dest_dir / "media.%(ext)s"),
        url,
    ]
    title = ""
    file_path: Path | None = None
    previous = -1
    last_emit = 0.0
    dl_started = 0.0
    with tempfile.TemporaryFile() as errors:
        with sp.Popen(
            args,
            stdout=sp.PIPE,
            stderr=errors,
            stdin=sp.DEVNULL,
            creationflags=sp.CREATE_NO_WINDOW,
            env=_ytdlp_env(),
        ) as proc:

            def watch():
                while proc.poll() is None:
                    if stop.wait(0.1):
                        if proc.poll() is None:
                            _kill_tree(proc)
                        break

            monitor = threading.Thread(target=watch, daemon=True)
            monitor.start()
            assert proc.stdout
            for raw in proc.stdout:
                line = raw.decode("utf-8", errors="replace").strip()
                if line.startswith("META:"):
                    parts = line[5:].split("|", 2)
                    if len(parts) == 3:
                        dur = float(parts[0]) if parts[0].replace(".", "", 1).isdigit() else 0.0
                        size = int(parts[1]) if parts[1].isdigit() else 0
                        title = parts[2]
                        on_meta(title, dur, size)
                elif line.startswith("PROGRESS:"):
                    parts = line[9:].split(":")
                    if len(parts) >= 3 and parts[0].isdigit():
                        now = time.monotonic()
                        if not dl_started:
                            dl_started = now
                        done = int(parts[0])
                        total = (
                            int(parts[1])
                            if parts[1].isdigit()
                            else int(parts[2])
                            if parts[2].isdigit()
                            else 0
                        )
                        eta = -1
                        if len(parts) >= 4 and parts[3].replace(".", "", 1).isdigit():
                            eta = max(0, int(float(parts[3])))
                        elif total > done > 0 and now - dl_started >= 0.5:
                            rate = done / (now - dl_started)
                            if rate > 0:
                                eta = max(0, int((total - done) / rate))
                        if total > 0:
                            pct = min(99, int(100 * done / total))
                            if pct != previous or now - last_emit >= 0.5:
                                progress(pct, eta)
                                previous = pct
                                last_emit = now
                elif line.startswith("FILE:"):
                    candidate = Path(line[5:].strip())
                    if candidate.is_file():
                        file_path = candidate
            code = proc.wait()
            monitor.join()
            if stop.is_set():
                raise InterruptedError
            if code:
                errors.seek(0)
                raise ValueError(_ytdlp_error(errors.read().decode("utf-8", errors="replace")))
    if not file_path:
        files = [p for p in dest_dir.iterdir() if p.is_file() and not p.name.endswith(".part")]
        if files:
            file_path = max(files, key=lambda p: p.stat().st_size)
        else:
            raise ValueError("Este vídeo não está disponível como arquivo.")
    progress(100, 0)
    return file_path, title


def download(
    x: Item,
    o: Options,
    index: int,
    stop: threading.Event,
    progress: Progress,
    protected: set[Path],
    details: Callable,
) -> tuple[State, str]:
    if x.ref.startswith("sc:") and o.fmt in VIDEO:
        raise ValueError("Escolha MP3, M4A, WAV ou FLAC para uma faixa.")
    folder = local(Path(o.folder))
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cf-", dir=folder) as tmp:
        title = x.title

        def on_meta(found_title: str, duration: float, total: int):
            nonlocal title
            title = found_title or x.title
            details(title, duration, total, "Baixando")

        path, found_title = fetch_media(x.ref, selector(o), Path(tmp), stop, progress, on_meta)
        title = found_title or title
        media = inspect(path, stop)
        details(title, media["seconds"], media["size"], "Convertendo")
        source = replace(x, path=str(path), title=title, **media)
        return convert(source, replace(o, copy=True), index, stop, progress, protected)

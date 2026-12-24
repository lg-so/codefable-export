import json
import math
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path

from codefable_export.core.model import VIDEO, Item, Options, State

from .library import local, scan

BIN = (
    Path(sys.executable).parent / "bin"
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[3] / ".tools/ffmpeg-9.1-essentials_build/bin"
)
FLAGS = [
    "-v",
    "error",
    "-protocol_whitelist",
    "file",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav,flac,ogg,avi,asf,aac,mpeg,mpegts",
]


# FFmpeg uses the complete comma-separated alias list for some demuxers.
def inspect(p: Path, stop: threading.Event) -> dict:
    local(p)
    if not p.is_file():
        raise ValueError("Arquivo não encontrado.")
    args = [
        BIN / "ffprobe.exe",
        *FLAGS,
        "-show_entries",
        "stream=codec_type,codec_name,height,width:stream_disposition=attached_pic:format=duration,format_name",
        "-of",
        "json",
        p,
    ]
    with sp.Popen(
        list(map(str, args)), stdout=sp.PIPE, stderr=sp.PIPE, creationflags=sp.CREATE_NO_WINDOW
    ) as proc:
        for _ in range(150):
            if stop.is_set():
                proc.kill()
                raise InterruptedError
            try:
                out, err = proc.communicate(timeout=0.2)
                break
            except sp.TimeoutExpired:
                continue
        else:
            proc.kill()
            raise ValueError("Tempo esgotado na leitura.")
        if proc.returncode:
            raise ValueError("Mídia inválida ou ilegível.\n" + err.decode(errors="replace")[-500:])
    data = json.loads(out)
    streams = data["streams"]

    def codec(kind):
        return next(
            (
                s.get("codec_name", "")
                for s in streams
                if s["codec_type"] == kind and not s.get("disposition", {}).get("attached_pic")
            ),
            "",
        )

    height = next(
        (
            int(s.get("height") or 0)
            for s in streams
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        0,
    )
    sec = float(data["format"].get("duration", 0))
    return dict(
        video=codec("video"),
        audio=codec("audio"),
        height=height,
        seconds=sec if math.isfinite(sec) and sec > 0 else 0,
        size=p.stat().st_size,
    )


def load(values: list[str], stop: threading.Event) -> list[Item]:
    from codefable_export.services import downloads

    result = []
    for it in scan(values):
        if stop.is_set():
            break
        if it.path:
            try:
                info = inspect(Path(it.path), stop)
                if not info["audio"] and not info["video"]:
                    raise ValueError("Sem áudio ou vídeo reconhecível.")
                vars(it).update(info)
            except Exception as exc:
                it.state = State.ERROR
                it.checked = False
                it.error = describe(exc)
        elif it.online:
            try:
                meta = downloads.probe(it.ref, stop)
                if meta.get("title"):
                    it.title = meta["title"]
                if meta.get("seconds"):
                    it.seconds = meta["seconds"]
                if meta.get("estimates"):
                    it.estimates = meta["estimates"]
            except InterruptedError:
                break
            except Exception:
                pass
        result.append(it)
    return result


def describe(exc: Exception) -> str:
    if isinstance(exc, PermissionError):
        return "Acesso negado. Confira as permissões e feche arquivos em uso.\n" + str(exc)
    if isinstance(exc, FileNotFoundError):
        return "Arquivo ou ferramenta FFmpeg ausente.\n" + str(exc)
    if isinstance(exc, OSError):
        return "Falha de leitura ou gravação. Confira o espaço disponível.\n" + str(exc)
    return str(exc)


def codecs(x: Item, o: Options) -> list[str]:
    if o.fmt not in VIDEO:
        if not x.audio:
            raise ValueError("Este arquivo não contém áudio.")
        enc = {"MP3": "libmp3lame", "M4A": "aac", "WAV": "pcm_s24le", "FLAC": "flac"}[o.fmt]
        return ["-map", "0:a:0", "-c:a", enc] + (
            ["-b:a", o.quality.split()[0] + "k"] if o.fmt in ("MP3", "M4A") else []
        )
    if not x.video:
        raise ValueError("Este arquivo não contém vídeo.")
    web = o.fmt == "WebM"
    fits = o.quality == "Original" or (x.height > 0 and x.height <= int(o.quality[:-1]))
    copy = o.copy and fits
    video_ok = o.fmt == "MKV" or x.video in (
        ("vp8", "vp9", "av1") if web else ("h264", "hevc", "av1")
    )
    audio_ok = o.fmt == "MKV" or x.audio in (("", "opus", "vorbis") if web else ("", "aac"))
    args = ["-map", "0:V:0", "-map", "0:a:0?"]
    if copy and video_ok and audio_ok:
        return args + ["-c", "copy"]
    if copy and video_ok:
        return args + ["-c:v", "copy", "-c:a", "libopus" if web else "aac"]
    h = o.quality[:-1] if o.quality != "Original" else "ih"
    return (
        args
        + [
            "-vf",
            f"scale=w=iw:h='min(ih,{h})':force_original_aspect_ratio=decrease:force_divisible_by=2",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libvpx-vp9" if web else "libx264",
            "-threads",
            "0",
            "-crf",
            "31" if web else "20",
            "-c:a",
            "libopus" if web else "aac",
        ]
        + (["-b:v", "0", "-cpu-used", "5", "-row-mt", "1"] if web else ["-preset", "superfast"])
    )


def safe_name(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(". ") or "Mídia"
    return "_" + name if Path(name).is_reserved() else name


lock = threading.Lock()


def publish(
    tmp: Path, name: str, mode: str, protected: set[Path], stop: threading.Event
) -> Path | None:
    with lock:
        for n in range(1, 10001):
            target = local(tmp.with_name(name + ("" if n == 1 else f" ({n})") + tmp.suffix))
            if stop.is_set():
                raise InterruptedError
            if mode == "Substituir":
                if target in protected or (
                    target.exists() and any(f.exists() and target.samefile(f) for f in protected)
                ):
                    raise ValueError("O destino é um original. Escolha Renomear.")
                os.replace(tmp, target)
                return target
            try:
                os.rename(tmp, target)
                return target
            except FileExistsError:
                if mode == "Pular":
                    return None
    raise ValueError("Muitos nomes repetidos.")


def convert(
    x: Item,
    o: Options,
    index: int,
    stop: threading.Event,
    progress: Callable[[int, int], None],
    protected: set[Path],
    audio_path: Path | None = None,
) -> tuple[State, str]:
    src = local(Path(x.path))
    if stop.is_set():
        raise InterruptedError
    if not src.is_file():
        raise ValueError("Original indisponível.")
    enc = codecs(x, o)
    extra = []
    if audio_path:
        extra = [*FLAGS[2:], "-i", local(audio_path)]
        enc[enc.index("0:a:0?")] = "1:a:0"
    folder = local(Path(o.folder) / (o.fmt if o.folders else ""))
    folder.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(folder).free < max(1024**2, min(src.stat().st_size, 64 * 1024**2)):
        raise ValueError("Espaço livre insuficiente.")
    name = safe_name(
        ((f"{index:03} - " if o.numbered else "") + safe_name(x.title))[
            : max(1, min(120, 220 - len(str(folder))))
        ]
    )
    with tempfile.NamedTemporaryFile(
        dir=folder, prefix=".cf-", suffix="." + o.fmt.lower(), delete=False
    ) as file:
        tmp = Path(file.name)
    try:
        with tempfile.TemporaryFile() as errors:
            args = [
                BIN / "ffmpeg.exe",
                "-nostdin",
                "-y",
                "-xerror",
                *FLAGS,
                "-i",
                src,
                *extra,
                *enc,
                "-progress",
                "pipe:1",
                tmp,
            ]
            with sp.Popen(
                list(map(str, args)),
                creationflags=sp.CREATE_NO_WINDOW,
                stdout=sp.PIPE,
                stderr=errors,
            ) as proc:

                def watch():
                    while proc.poll() is None:
                        if stop.wait(0.1):
                            if proc.poll() is None:
                                proc.kill()
                            break

                monitor = threading.Thread(target=watch, daemon=True)
                monitor.start()
                assert proc.stdout
                started = time.monotonic()
                for line in proc.stdout:
                    if x.seconds and line.startswith(b"out_time_us="):
                        value = line.split(b"=")[1].strip()
                        if value.isdigit():
                            us = int(value)
                            pct = min(99, int(us / 10000 / x.seconds))
                            frac = us / (x.seconds * 1_000_000)
                            elapsed = time.monotonic() - started
                            eta = (
                                max(0, int(elapsed * (1.0 - frac) / frac))
                                if frac >= 0.02 and elapsed >= 0.5
                                else -1
                            )
                            progress(pct, eta)
                code = proc.wait()
                monitor.join()
                if stop.is_set():
                    raise InterruptedError
                if code:
                    errors.seek(max(0, errors.tell() - 800))
                    raise ValueError(
                        "Falha na conversão. Confira a mídia e o espaço em disco.\n"
                        + errors.read().decode(errors="replace")
                    )
        info = inspect(tmp, stop)
        if (
            (o.fmt in VIDEO and not info["video"])
            or (x.audio and not info["audio"])
            or (x.seconds and info["seconds"] and info["seconds"] < x.seconds * 0.95 - 1)
        ):
            raise ValueError("Saída incompleta. Arquivo descartado.")
        final = publish(tmp, name, o.collision, protected | {src}, stop)
        return (State.DONE, str(final)) if final else (State.SKIP, "")
    finally:
        tmp.unlink(missing_ok=True)

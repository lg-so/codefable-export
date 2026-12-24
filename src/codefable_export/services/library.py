import csv
import ctypes
import json
import os
import re
import sqlite3
import stat
from dataclasses import asdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from codefable_export.core.model import Item, State

MEDIA = set(
    [
        "mp4",
        "mkv",
        "webm",
        "avi",
        "mov",
        "m4v",
        "wmv",
        "mp3",
        "flac",
        "aac",
        "m4a",
        "wav",
        "wma",
        "ogg",
        "opus",
        "mpeg",
        "mpg",
        "mts",
        "m2ts",
    ]
)
ID = r"[\w-]{11}"


def reference(value: str) -> Item:
    u = urlsplit(value)
    q = parse_qs(u.query)
    host = u.netloc.lower()
    key = ""
    playlist = False
    if u.scheme in ("https", "http"):
        path = u.path.rstrip("/")
        if host in ("instagram.com", "www.instagram.com"):
            m = re.fullmatch(r"/(?:reels?|p|tv)/([A-Za-z0-9_-]{5,32})", path)
            if m:
                return Item("Instagram · " + m[1], ref="ig:" + m[1], state=State.LINK)
        if host in ("www.tiktok.com", "tiktok.com", "m.tiktok.com"):
            m = re.fullmatch(r"/(@[a-zA-Z0-9_.]{1,32}/video/[0-9]{10,24})", path)
            if m:
                return Item("TikTok · " + m[1].split("/")[0], ref="tt:" + m[1], state=State.LINK)
        if (
            host in ("vm.tiktok.com", "vt.tiktok.com", "www.tiktok.com")
            and re.fullmatch(r"/(?:t/)?[a-zA-Z0-9_-]{5,24}", path)
            and (host != "www.tiktok.com" or path.startswith("/t/"))
        ):
            return Item(
                "TikTok · " + path.split("/")[-1], ref="short:" + host + path, state=State.LINK
            )
        if host in ("soundcloud.com", "www.soundcloud.com") and re.fullmatch(
            r"/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+", path
        ):
            return Item(path.split("/")[-1], ref="sc:" + path[1:], state=State.LINK)
        if host == "youtu.be":
            key = u.path.removeprefix("/")
        elif host in {"youtube.com", "www.youtube.com", "music.youtube.com", "m.youtube.com"}:
            if u.path == "/watch":
                key = q.get("v", [""])[0]
            elif u.path == "/playlist":
                playlist = True
                key = q.get("list", [""])[0]
            elif re.fullmatch("/(shorts|embed|live)/[^/]+", u.path):
                key = u.path.split("/")[-1]
    if not re.fullmatch(r"[\w-]{10,100}" if playlist else ID, key, re.ASCII):
        raise ValueError("Link inválido ou não suportado. Importe o arquivo local.")
    return Item(
        ("Playlist " if playlist else "Vídeo ") + key,
        ref=("list:" if playlist else "v:") + key,
        state=State.REF if playlist else State.LINK,
        checked=not playlist,
    )


def local(p: Path) -> Path:
    if not p.is_absolute() or len(p.drive) != 2 or ".." in p.parts or len(str(p)) > 245:
        raise ValueError("Use um caminho local absoluto e mais curto.")
    if ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor)) not in (2, 3, 5, 6):
        raise ValueError("Escolha uma unidade local.")
    for a in [*reversed(p.parents), p]:
        if a.is_reserved() or ":" in a.name or a.name.endswith((" ", ".")):
            raise ValueError("Caminho reservado.")
        try:
            attr = a.lstat().st_file_attributes
        except FileNotFoundError:
            continue
        if attr & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Atalho ou ponto de redirecionamento bloqueado.")
    return p


def manifest(p: Path) -> list[Item]:
    if p.stat().st_size > 2000000:
        raise ValueError("Manifesto muito grande.")
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        result = []
        for row in reader:
            key = row.get("Video ID") or row.get("ID do vídeo") or row.get("video_id", "")
            if not key:
                continue
            it = reference("https://youtu.be/" + key)
            if it.ref != "v:" + key:
                raise ValueError("Identificador inválido.")
            it.title = row.get("title") or row.get("Title") or it.title
            it.state = State.WAIT
            it.checked = False
            result.append(it)
            if len(result) > 10000:
                raise ValueError("Limite de itens excedido.")
    return result


def scan(values: list[str]):
    for value in values:
        try:
            if "://" in value:
                yield reference(value)
                continue
            p = local(Path(value))
            if p.is_dir():
                files: list[Path] = []
                for root, dirs, names in os.walk(p):
                    dirs[:] = sorted(
                        d
                        for d in dirs
                        if not (Path(root) / d).lstat().st_file_attributes
                        & stat.FILE_ATTRIBUTE_REPARSE_POINT
                    )
                    files.extend(
                        Path(root) / n
                        for n in sorted(names)
                        if Path(n).suffix.lower()[1:] in MEDIA | {"csv"}
                    )
                if not files:
                    raise ValueError("Pasta sem mídia compatível.")
                yield from scan(
                    [str(f) for f in sorted(files, key=lambda x: x.suffix.lower() != ".csv")]
                )
            elif not p.is_file():
                raise ValueError("Arquivo indisponível.")
            elif p.suffix.lower() == ".csv":
                rows = manifest(p)
                if not rows:
                    raise ValueError("CSV sem coluna Video ID.")
                yield from rows
            elif p.suffix.lower()[1:] in MEDIA:
                m = re.fullmatch(ID, p.stem, re.ASCII) or re.search(
                    r"\[(" + ID + r")\]$", p.stem, re.ASCII
                )
                yield Item(p.stem, str(p), "v:" + m.group(m.lastindex or 0) if m else "")
            else:
                raise ValueError("Formato de entrada não suportado. Extraia arquivos ZIP primeiro.")
        except (OSError, ValueError, csv.Error) as e:
            yield Item("Entrada indisponível", state=State.ERROR, error=str(e), checked=False)


def merge(items: list[Item], incoming: list[Item], copies: bool = False):
    known = {x.ref for x in items + incoming if x.ref and not x.path}
    for new in incoming:
        if new.path and new.ref not in known and re.fullmatch(ID, Path(new.path).stem, re.ASCII):
            new.ref = ""
        same = [
            x
            for x in items
            if new.ref
            and x.ref == new.ref
            and (x.state == State.WAIT or new.state == State.WAIT or bool(x.path) == bool(new.path))
        ]
        if (
            new.path
            and same
            and not any(x.path for x in same)
            and sum(x.ref == new.ref and bool(x.path) for x in incoming) == 1
        ):
            old = same[0]
            if not old.title.startswith("Vídeo "):
                new.title = old.title
            items[items.index(old)] = new
        elif copies or not (
            any(new.path and Path(x.path) == Path(new.path) for x in items)
            or (same and (not new.path or any(x.path for x in same)))
        ):
            items.append(new)


class Store:
    def __init__(self, folder: Path):
        self.db = sqlite3.connect(folder / "library.sqlite")
        self.db.executescript("""CREATE TABLE IF NOT EXISTS prefs(k TEXT PRIMARY KEY,v TEXT);
  CREATE TABLE IF NOT EXISTS history(t DEFAULT (datetime('now','localtime')),title,state,path);
  PRAGMA user_version=1;""")

    def get(self, key, default):
        r = self.db.execute("SELECT v FROM prefs WHERE k=?", (key,)).fetchone()
        return json.loads(r[0]) if r else default

    def save(self, items, settings, event=None):
        with self.db:
            self.db.executemany(
                "REPLACE INTO prefs VALUES(?,?)",
                [
                    ("items", json.dumps([asdict(x) for x in items])),
                    ("settings", json.dumps(settings)),
                ],
            )
            if event:
                self.db.execute(
                    "INSERT INTO history(title,state,path) VALUES(?,?,?)",
                    (event.title, event.state, event.output),
                )

    def restore(self) -> list[Item]:
        items = [Item(**r) for r in self.get("items", [])]
        for x in items:
            x.state = State(x.state)
            if x.online and x.state == State.REF:
                x.state = State.LINK
                x.checked = True
            if x.state in (State.RUN, State.QUEUE):
                x.state = State.STOP
                x.checked = False
        return items

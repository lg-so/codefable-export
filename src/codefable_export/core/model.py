from dataclasses import dataclass, field
from enum import StrEnum
from uuid import uuid4


class State(StrEnum):
    REF = "Referência"
    LINK = "Pronto para baixar"
    WAIT = "Aguardando arquivo"
    READY = "Pronto para exportar"
    RUN = "Processando"
    DONE = "Concluído"
    STOP = "Cancelado"
    ERROR = "Falha"
    QUEUE = "Na fila"
    SKIP = "Ignorado"


@dataclass
class Item:
    title: str
    path: str = ""
    ref: str = ""
    state: State = State.READY
    seconds: float = 0
    size: int = 0
    video: str = ""
    audio: str = ""
    height: int = 0
    output: str = ""
    error: str = ""
    checked: bool = True
    estimates: dict[str, int] = field(default_factory=dict)

    def estimated_size(self, fmt: str, quality: str) -> int:
        if self.estimates:
            return self.estimates.get(f"{fmt}|{quality}", 0) or self.size
        return self.size

    @property
    def online(self) -> bool:
        return not self.path and self.ref.startswith(("v:", "ig:", "tt:", "short:", "sc:"))

    @property
    def platform(self) -> str:
        return {
            "v": "YouTube",
            "list": "YouTube",
            "ig": "Instagram",
            "tt": "TikTok",
            "short": "TikTok",
            "sc": "SoundCloud",
        }.get(self.ref.partition(":")[0], "Local")

    @property
    def selectable(self) -> bool:
        return self.online or bool(self.path)

    uid: str = field(default_factory=lambda: uuid4().hex)


@dataclass(frozen=True)
class Options:
    folder: str
    fmt: str = "MP4"
    quality: str = "Original"
    collision: str = "Renomear"
    numbered: bool = False
    folders: bool = False
    copy: bool = False


VIDEO = ("MP4", "MKV", "WebM")
FORMATS = VIDEO + ("MP3", "M4A", "WAV", "FLAC")


def qualities(fmt: str) -> list[str]:
    if fmt in VIDEO:
        return ["Original", "1080p", "720p", "480p"]
    if fmt in ("MP3", "M4A"):
        return ["192 kbps", "128 kbps", "256 kbps", "320 kbps"]
    return ["Sem perdas"]

import json
import subprocess as sp
import threading
from pathlib import Path

import pytest

from codefable_export.core.model import Options, State, qualities
from codefable_export.services.library import local, merge, reference, scan
from codefable_export.services.media import BIN, convert, load, safe_name


def test_import(sources):
    assert len(list(scan([sources[0]]))) == 1
    assert len(list(scan(sources))) == 3
    folder = Path(sources[0]).parent
    (folder / "playlist.csv").write_text(
        "Video ID,Title\nabcdefghijk,Primeiro\n12345678901,Segundo\n"
    )
    items = []
    incoming = list(scan([str(folder)]))
    merge(items, incoming)
    assert items[0].path == sources[0] and items[0].title == "Primeiro"
    assert items[1].state == State.WAIT
    merge(items, incoming)
    assert len(items) == 4
    merge(items, [items[0]], True)
    assert len(items) == 5


@pytest.mark.parametrize(
    "link",
    [
        "https://youtube.com.evil/watch?v=abcdefghijk",
        "file:///C:/a.mp4",
        "https://youtu.be/ab",
        "https://localhost/abc",
        "https://youtube.com/watch?v=abcdefghij!",
    ],
)
def test_invalid(link):
    with pytest.raises(ValueError):
        reference(link)
    assert list(scan([link]))[0].state == State.ERROR


def test_refs():
    assert reference("https://www.youtube.com/watch?v=abcdefghijk&secret=10").ref == "v:abcdefghijk"
    assert reference("https://youtube.com/playlist?list=PL123456789").ref == "list:PL123456789"
    assert reference("https://youtu.be/abcdefghijk").path == ""


@pytest.mark.parametrize(
    "fmt,idx,codec,container",
    [
        ("MP4", 0, "h264", "mp4"),
        ("MKV", 0, "h264", "matroska"),
        ("MP3", 0, "mp3", "mp3"),
        ("WAV", 2, "pcm_s24le", "wav"),
        ("FLAC", 2, "flac", "flac"),
        ("M4A", 0, "aac", "m4a"),
        ("WebM", 0, "vp9", "webm"),
        ("MP4", 1, "h264", "mp4"),
    ],
)
def test_export(sources, tmp_path, fmt, idx, codec, container):
    stop = threading.Event()
    x = load([sources[idx]], stop)[0]
    opts = Options(
        str(tmp_path / "Saída com espaços"),
        fmt,
        "720p" if fmt == "MP4" else qualities(fmt)[0],
        numbered=True,
        folders=True,
    )
    state, path = convert(x, opts, 1, stop, print, set())
    assert state == State.DONE and Path(path).name.startswith("001 - ")
    info = json.loads(
        sp.check_output(
            [
                BIN / "ffprobe.exe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                path,
            ]
        )
    )
    assert container in info["format"]["format_name"]
    assert abs(float(info["format"]["duration"]) - 4) < 0.2
    streams = info["streams"]
    assert streams[0]["codec_name"] == codec
    if x.video and fmt in ("MP4", "WebM", "MKV"):
        assert (streams[0]["width"], streams[0]["height"]) == (640, 360)
        assert len(streams) == (1 if idx == 1 else 2)
    else:
        assert len(streams) == 1 and streams[0]["codec_type"] == "audio"


def test_paths(tmp_path):
    assert safe_name("CON") == "_CON" and "/" not in safe_name("a/b?")
    for path in [
        tmp_path / ".." / "a",
        tmp_path / "nul.txt",
        tmp_path / ("a" * 270),
        Path(r"\\host\abc"),
        Path("a"),
        tmp_path / "name:stream",
    ]:
        with pytest.raises(ValueError):
            local(path)


def test_conflicts(sources, tmp_path):
    stop = threading.Event()
    x = load(sources[:1], stop)[0]

    def run(mode, dest=tmp_path):
        return convert(x, Options(str(dest), collision=mode, copy=True), 1, stop, print, set())

    first = run("Renomear")[1]
    assert run("Pular")[0] == State.SKIP
    assert "(2)" in run("Renomear")[1]
    assert run("Substituir")[1] == first
    with pytest.raises(ValueError, match="original"):
        run("Substituir", Path(x.path).parent)
    assert not list(tmp_path.glob(".cf-*"))


def test_failures(sources, tmp_path, monkeypatch):
    stop = threading.Event()
    x = load([sources[1]], stop)[0]
    with pytest.raises(ValueError, match="áudio"):
        convert(x, Options(str(tmp_path), "MP3"), 1, stop, print, set())

    def run():
        convert(x, Options(str(tmp_path)), 1, stop, print, set())

    with monkeypatch.context() as m:
        m.setattr("shutil.disk_usage", lambda p: type("Disk", (), {"free": 0}))
        with pytest.raises(ValueError, match="Espaço"):
            run()

    def denied(**kw):
        raise PermissionError()

    monkeypatch.setattr("tempfile.NamedTemporaryFile", denied)
    with pytest.raises(PermissionError):
        run()


def test_corrupt_and_missing(sources, tmp_path, monkeypatch):
    stop = threading.Event()
    bad = tmp_path / "incompleto.mp4"
    bad.write_bytes(b"not a movie")
    item = load([str(bad)], stop)[0]
    assert item.state == State.ERROR and not item.checked
    valid = load(sources[:1], stop)[0]
    monkeypatch.setattr("codefable_export.services.media.BIN", tmp_path)
    with pytest.raises(FileNotFoundError):
        convert(valid, Options(str(tmp_path)), 1, stop, print, set())
    assert list(tmp_path.iterdir()) == [bad]


def test_interrupted(tmp_path):
    from codefable_export.core.model import Item
    from codefable_export.services.library import Store

    db = Store(tmp_path)
    db.save([Item("Interrompido", state=State.RUN)], {})
    db.db.close()
    reopened = Store(tmp_path)
    row = reopened.restore()[0]
    assert row.state == State.STOP and not row.checked
    reopened.db.close()

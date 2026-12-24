import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from codefable_export.ui.window import State, Window


@pytest.fixture(scope="module")
def app():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    return app


@pytest.fixture(autouse=True)
def mock_probe(monkeypatch):
    from codefable_export.services import downloads

    def fake_probe(ref, stop):
        return {
            "title": "Vídeo de teste",
            "seconds": 600.0,
            "estimates": {
                "MP4|Original": int(2.4 * 1024**3),
                "MP4|720p": 420 * 1024**2,
                "MP3|192 kbps": 20 * 1024**2,
            },
        }

    monkeypatch.setattr(downloads, "probe", fake_probe)


def wait(app, w):
    deadline = time.monotonic() + 60
    while w.busy():
        app.processEvents()
        time.sleep(0.01)
        assert time.monotonic() < deadline
    app.processEvents()


def shot(w, name):
    folder = Path("build/screens")
    folder.mkdir(exist_ok=True, parents=True)
    QApplication.processEvents()
    assert w.grab().save(str(folder / (name + ".png")))


def test_flow(app, tmp_path, sources):
    w = Window(tmp_path)
    w.show()
    w.activateWindow()
    QTest.qWait(100)
    shot(w, "vazio")
    w.dest.setText(str(tmp_path / "Saídas"))
    ctrl = Qt.KeyboardModifier.ControlModifier
    QTest.keyClick(w, Qt.Key.Key_L, ctrl)
    assert w.entry.hasFocus()
    w.entry.setPlainText("\n".join(sources[:2] + ["https://youtu.be/12345678901"]))
    QTest.keyClick(w.entry, Qt.Key.Key_Return, ctrl)
    wait(app, w)
    assert len(w.items) == 3 and w.items[2].state == State.LINK
    w.table.item(2, 0).setCheckState(Qt.CheckState.Unchecked)
    shot(w, "selecionado")
    w.fmt.setFocus()
    QTest.keyClick(w.fmt, Qt.Key.Key_M)
    w.fmt.setCurrentText("MP3")
    QTest.keyClick(w, Qt.Key.Key_E, ctrl)
    assert w.busy()
    shot(w, "processando")
    wait(app, w)
    assert [x.state for x in w.items[:2]] == [State.DONE, State.ERROR]
    shot(w, "erro")
    w.cfg["theme"] = "Escuro"
    w.theme()
    w.fmt.setCurrentText("MP4")
    w.start(w.items[1])
    wait(app, w)
    assert w.items[1].state == State.DONE
    shot(w, "concluido")
    w.resize(800, 600)
    QTest.qWait(80)
    shot(w, "compacto-" + os.getenv("QT_SCALE_FACTOR", "1"))
    assert w.optionsBox.y() > w.listBox.y()
    w.close()
    w = Window(tmp_path)
    assert not w.busy() and w.cfg["theme"] == "Escuro" and not any(x.checked for x in w.items)
    assert w.store.db.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 3
    w.close()


def test_cancel(app, tmp_path, sources):
    w = Window(tmp_path)
    w.dest.setText(str(tmp_path))
    w.add(sources[:2])
    wait(app, w)
    w.cfg["workers"] = 1
    w.fmt.setCurrentText("WebM")
    w.start()
    time.sleep(0.2)
    w.cancelAll()
    wait(app, w)
    assert all(x.state == State.STOP for x in w.items)
    assert not list(tmp_path.glob("*.webm"))
    w.start(w.items[0])
    time.sleep(0.15)
    w.close()
    assert not list(tmp_path.glob("*.webm"))


def test_keyboard(app, tmp_path, sources):
    w = Window(tmp_path)
    w.show()
    w.activateWindow()
    QTest.qWait(100)
    ctrl = Qt.KeyboardModifier.ControlModifier
    QTest.keyClick(w, Qt.Key.Key_L, ctrl)
    w.entry.insertPlainText(sources[0])
    QTest.keyClick(w.entry, Qt.Key.Key_Return, ctrl)
    wait(app, w)
    w.table.setFocus()
    w.table.setCurrentCell(0, 0)
    QTest.keyClick(w.table, Qt.Key.Key_Space)
    assert not w.items[0].checked
    QTest.keyClick(w.table, Qt.Key.Key_Space)
    assert w.items[0].checked
    for _ in range(20):
        if w.fmt.hasFocus():
            break
        QTest.keyClick(app.focusWidget(), Qt.Key.Key_Tab)
    assert w.fmt.hasFocus()
    for _ in range(3):
        QTest.keyClick(w.fmt, Qt.Key.Key_Down)
    assert w.fmt.currentText() == "MP3"
    QTest.keyClick(w.fmt, Qt.Key.Key_Tab)
    assert w.quality.hasFocus()
    QTest.keyClick(w.quality, Qt.Key.Key_Down)
    QTest.keyClick(w.quality, Qt.Key.Key_Tab)
    assert w.dest.hasFocus()
    QTest.keyClick(w.dest, Qt.Key.Key_A, ctrl)
    w.dest.insert(str(tmp_path))
    QTest.keyClick(w.dest, Qt.Key.Key_E, ctrl)
    wait(app, w)
    assert w.items[0].state == State.DONE and w.items[0].output.endswith(".mp3")
    w.close()


def test_saved_link_to_export(app, tmp_path):

    w = Window(tmp_path)
    w.add(["https://youtu.be/6v8iaDNgP6E"])
    wait(app, w)
    w.close()
    w = Window(tmp_path)
    w.show()
    w.dest.setText(str(tmp_path / "export"))
    assert w.export.isEnabled()
    assert w.items[0].checked and "Baixar" in w.export.text()
    assert w.table.item(0, 3).text() == "~2.40 GB"
    w.quality.setCurrentText("720p")
    assert w.table.item(0, 3).text() == "~420.0 MB"
    w.fmt.setCurrentText("MP3")
    assert w.table.item(0, 3).text() == "~20.0 MB"
    w.fmt.setCurrentText("MP4")
    link = w.table.cellWidget(0, 5)
    assert link.text() == "Pronto para baixar"
    shot(w, "referencia")
    w.close()


def test_playlist_download(app, tmp_path, sources, monkeypatch):
    import shutil

    from codefable_export.services import downloads

    def meta(ref, stop, selector=""):
        if ref.startswith("list:"):
            return {
                "entries": [
                    {"id": "abcdefghijk", "title": "Teste A"},
                    {"id": "12345678901", "title": "Teste B"},
                ]
            }
        tracks = [
            {"protocol": "https", "source": p, "filesize": Path(p).stat().st_size}
            for p in sources[1:]
        ]
        return {"requested_formats": tracks, "id": ref[2:], "title": "Saída", "duration": 4}

    def fetch(ref, fmt_selector, dest_dir, stop, progress, on_meta):
        dest = dest_dir / "media.mp4"
        shutil.copyfile(sources[0], dest)
        on_meta("Saída", 4, dest.stat().st_size)
        progress(50, 12)
        progress(100, 0)
        return dest, "Saída"

    monkeypatch.setattr(downloads, "metadata", meta)
    monkeypatch.setattr(downloads, "fetch_media", fetch)
    w = Window(tmp_path)
    w.dest.setText(str(tmp_path))
    w.add(["https://youtube.com/playlist?list=PL123456789"])
    wait(app, w)
    w.table.cellWidget(0, 5).click()
    wait(app, w)
    assert [x.title for x in w.items] == ["Teste A", "Teste B"]
    w.export.click()
    wait(app, w)
    for x in w.items:
        assert x.state == State.DONE, x.error
        info = downloads.inspect(Path(x.output), w.stop)
        assert info["video"] == "h264" and info["audio"] == "aac"
    assert not list(tmp_path.glob(".cf-*"))
    w.close()

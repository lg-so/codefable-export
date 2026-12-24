import logging
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QLockFile, QStandardPaths, QTimer, QTranslator
from PySide6.QtWidgets import QApplication, QMessageBox

from codefable_export.core.model import State
from codefable_export.ui.window import Window


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("CodeFable Export")
    app.setStyle("Fusion")
    translator = QTranslator()
    if translator.load(
        QLocale("pt_BR"),
        "qtbase",
        "_",
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        app.installTranslator(translator)
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        with tempfile.TemporaryDirectory(prefix="CodeFable-QA-") as path:
            window = Window(Path(path))
            window.dest.setText(str(Path(path) / "output"))
            window.show()

            def imported(*_):
                if not any(i.checked for i in window.items):
                    app.exit(2)
                    return
                window.start()

            def finished(uid, state, msg):
                app.exit(0 if state == State.DONE and Path(msg).stat().st_size else 3)

            window.events.imported.connect(imported)
            window.events.finished.connect(finished)
            QTimer.singleShot(0, lambda: window.add([sys.argv[2]]))
            QTimer.singleShot(60000, lambda: app.exit(4))
            code = app.exec()
            window.close()
            return code
    folder = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    )
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "session.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "CodeFable Export", "Outra janela está usando a biblioteca.")
        return 1
    logging.basicConfig(
        handlers=[RotatingFileHandler(folder / "app.log", maxBytes=256000, backupCount=2)],
        format="%(asctime)s %(message)s",
    )
    window = Window(folder)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

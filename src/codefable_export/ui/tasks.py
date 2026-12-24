import logging

from PySide6.QtCore import QObject, QRunnable, Signal

from codefable_export.core.model import State
from codefable_export.services.downloads import download, playlist_items
from codefable_export.services.media import convert, describe, load


class Events(QObject):
    details = Signal(str, str, float, object, str)
    imported = Signal(object, object)
    progress = Signal(str, int, int)
    finished = Signal(str, object, str)


class Task(QRunnable):
    def __init__(self, events, stop, uid, *args):
        super().__init__()
        self.events, self.stop, self.uid, self.args = events, stop, uid, args

    def run(self):
        if not self.uid:
            values, playlist_ref = self.args
            try:
                items = (
                    playlist_items(values[0], self.stop)
                    if isinstance(playlist_ref, str)
                    else load(values, self.stop)
                )
            except InterruptedError:
                items = []
            except Exception as e:
                from codefable_export.core.model import Item

                items = [Item("Importação", state=State.ERROR, error=describe(e), checked=False)]
            self.events.imported.emit(items, playlist_ref)
            return
        item, options, index, protected = self.args

        def report(n: int, eta: int = -1) -> None:
            self.events.progress.emit(self.uid, n, eta)

        try:
            if item.online:
                state, msg = download(
                    item,
                    options,
                    index,
                    self.stop,
                    report,
                    protected,
                    lambda *a: self.events.details.emit(self.uid, *a),
                )
            else:
                state, msg = convert(
                    item,
                    options,
                    index,
                    self.stop,
                    report,
                    protected,
                )
        except InterruptedError:
            state, msg = State.STOP, ""
        except Exception as e:
            logging.warning("Conversão falhou (%s)", type(e).__name__)
            state, msg = State.ERROR, describe(e)
        self.events.finished.emit(self.uid, state, msg)

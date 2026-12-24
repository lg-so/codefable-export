import threading
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths, Qt, QThreadPool, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPalette, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QBoxLayout,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from codefable_export.core.model import FORMATS, Item, Options, State, qualities
from codefable_export.services.library import Store, local, merge

from .tasks import Events, Task
from .theme import ASSETS, icon, style


def panel(name="", row=False, pad=16):
    w = QWidget()
    w.setObjectName(name)
    layout = QHBoxLayout(w) if row else QVBoxLayout(w)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(12)
    return w, layout


def label(text, name=""):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setObjectName(name)
    return w


def button(text, fn, name="", glyph=""):
    w = QPushButton(text)
    w.setObjectName(name)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.clicked.connect(lambda: fn())
    if glyph:
        w.setProperty("glyph", glyph)
    return w


def combo(name, values, choice):
    w = QComboBox()
    w.setAccessibleName(name)
    w.addItems(values)
    w.setCurrentText(choice)
    return w


def reveal(path):
    p = local(Path(path))
    if p.exists():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))


def format_eta(seconds: int) -> str:
    if seconds < 0:
        return ""
    if seconds < 60:
        return f"~{seconds}s"
    if seconds < 3600:
        return f"~{seconds // 60:02}:{seconds % 60:02}"
    return f"~{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}"


def format_size(size: int, approx: bool = False) -> str:
    if size <= 0:
        return "—"
    prefix = "~" if approx else ""
    if size < 1024 * 1024:
        return f"{prefix}{size / 1024:.0f} KB"
    if size < 1024**3:
        return f"{prefix}{size / 1048576:.1f} MB"
    return f"{prefix}{size / 1073741824:.2f} GB"


class Entry(QPlainTextEdit):
    def insertFromMimeData(self, data):
        if data.hasUrls():
            self.insertPlainText(
                "\n".join(u.toLocalFile() if u.isLocalFile() else u.toString() for u in data.urls())
            )
        else:
            super().insertFromMimeData(data)


class Window(QWidget):
    def __init__(self, folder: Path):
        super().__init__()
        self.store = Store(folder)
        self.items = self.store.restore()
        self.cfg: dict[str, Any] = dict(
            theme="Claro",
            workers=3,
            copies=False,
            numbered=False,
            folders=False,
            collision="Renomear",
            copy=True,
            fmt="MP4",
            quality="Original",
            last="",
            folder=str(
                Path(
                    QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation)
                )
                / "CodeFable"
            ),
        )
        self.cfg.update(self.store.get("settings", {}))
        self.events = Events()
        self.events.imported.connect(self.imported)
        self.phase: dict[str, str] = {}
        self.events.details.connect(self.detailsReceived)
        self.events.progress.connect(self.progress)
        self.events.finished.connect(self.finished)
        self.pool = QThreadPool(self)
        self.stop = threading.Event()
        self.pending: list[Item] = []
        self.active: dict[str, threading.Event] = {}
        self.batch: list[Item] = []
        self.percent: dict[str, int] = {}
        self.eta: dict[str, int] = {}
        self.loading = False
        self.setWindowTitle("CodeFable Export")
        self.setWindowIcon(QIcon(str(ASSETS / "codefable-icon.png")))
        area = self.screen().availableGeometry()
        self.setMinimumSize(min(800, area.width()), min(600, area.height() - 48))
        self.resize(min(1120, area.width()), min(760, area.height() - 48))
        self.setAcceptDrops(True)
        self.setObjectName("base")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header, h = panel("bar", True, 14)
        logo = label("")
        logo.setPixmap(QIcon(str(ASSETS / "mark.svg")).pixmap(36, 36))
        h.addWidget(logo)
        h.addWidget(label("CodeFable Export", "brand"))
        h.addWidget(label("1.0", "badge"))
        self.tag = label("Suas mídias, do seu jeito.", "sub")
        h.addWidget(self.tag)
        h.addStretch()
        h.addWidget(button(" Histórico", self.history, "", "time"))
        self.settingsBtn = button(" Configurações", self.settings, "", "settings")
        h.addWidget(self.settingsBtn)
        root.addWidget(header)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        root.addWidget(scroll, 1)
        body, b = panel("base", False, 20)
        scroll.setWidget(body)
        self.inputBox, v = panel("card")
        b.addWidget(self.inputBox)
        line = QHBoxLayout()
        self.entry = Entry()
        self.entry.setTabChangesFocus(True)
        self.entry.setFixedHeight(40)
        self.entry.setStyleSheet(
            "QPlainTextEdit{border:1px solid #94A3BA;border-radius:8px;padding:5px;} QPlainTextEdit:focus{border:2px solid #0048F7;}"
        )
        self.entry.setAccessibleName("Links ou caminhos locais")
        self.entry.setPlaceholderText(
            "Cole links do YouTube, Instagram, TikTok ou SoundCloud, um por linha"
        )
        line.addWidget(self.entry)
        line.addWidget(button("Adicionar", self.addText, "primary"))
        v.addLayout(line)
        drop, d = panel("drop", True, 12)
        self.dropIcon = label("")
        d.addWidget(self.dropIcon)
        d.addWidget(label("Arraste arquivos ou uma pasta aqui"))
        d.addStretch()
        d.addWidget(button(" Arquivos", self.files, "", "file"))
        d.addWidget(button(" Pasta", self.directory, "", "folder"))
        v.addWidget(drop)
        self.main = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.main.setSpacing(16)
        b.addLayout(self.main, 1)
        self.listBox, list_layout = panel("card")
        self.listBox.setMinimumHeight(300)
        self.main.addWidget(self.listBox, 1)
        tools = QHBoxLayout()
        tools.addWidget(label("Fila de exportação", "title"))
        self.count = label("0", "badge")
        tools.addWidget(self.count)
        tools.addStretch()
        self.all = QCheckBox("Selecionar todos")
        self.all.clicked.connect(self.toggle)
        tools.addWidget(self.all)
        self.clearBtn = button("Limpar", self.clear, "plain")
        tools.addWidget(self.clearBtn)
        list_layout.addLayout(tools)
        self.table = QTableWidget(0, 7)
        self.table.setAccessibleName("Mídias. Espaço seleciona, Enter abre ações.")
        self.table.setHorizontalHeaderLabels(
            ["", "Nome e origem", "Tipo", "Tamanho", "Duração", "Estado", "Ações"]
        )
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(60)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setTabKeyNavigation(False)
        for i, width in enumerate([32, 160, 62, 92, 74, 210, 58]):
            self.table.setColumnWidth(i, width)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self.checked)
        list_layout.addWidget(self.table, 1)
        self.empty, e = panel()
        e.addStretch()
        self.emptyIcon = label("")
        for w in [
            self.emptyIcon,
            label("Sua fila está vazia", "title"),
            label("Adicione mídias locais para começar.", "sub"),
        ]:
            w.setAlignment(Qt.AlignmentFlag.AlignCenter)
            e.addWidget(w)
        e.addStretch()
        list_layout.addWidget(self.empty, 1)
        self.optionsBox, o = panel("card", False, 20)
        self.main.addWidget(self.optionsBox)
        o.addWidget(label("Exportação", "title"))
        o.addWidget(label("Formato", "sub"))
        self.fmt = combo("Formato", FORMATS, self.cfg["fmt"])
        o.addWidget(self.fmt)
        o.addWidget(label("Qualidade", "sub"))
        self.quality = combo("Qualidade", qualities(self.fmt.currentText()), self.cfg["quality"])
        self.fmt.currentTextChanged.connect(self.formatChanged)
        self.quality.currentTextChanged.connect(self.qualityChanged)
        o.addWidget(self.quality)
        o.addWidget(label("Pasta de destino", "sub"))
        dest = QHBoxLayout()
        self.dest = QLineEdit(self.cfg["folder"])
        self.dest.textChanged.connect(self.dest.setToolTip)
        self.dest.setToolTip(self.dest.text())
        self.dest.setAccessibleName("Pasta de destino")
        self.dest.setCursorPosition(len(self.dest.text()))
        dest.addWidget(self.dest)
        choose = button("", self.choose, "", "folder")
        choose.setAccessibleName("Escolher destino")
        choose.setToolTip("Escolher destino")
        dest.addWidget(choose)
        o.addLayout(dest)
        o.addStretch()
        self.summary = label("", "sub")
        self.summary.setWordWrap(True)
        o.addWidget(self.summary)
        self.export = button(" Exportar selecionados", self.start, "primary", "export")
        self.export.setMinimumHeight(42)
        o.addWidget(self.export)
        footer, f = panel("bar", True, 12)
        self.status = label("", "sub")
        f.addWidget(self.status)
        self.bar = QProgressBar()
        self.bar.setAccessibleName("Progresso geral")
        self.bar.setTextVisible(False)
        f.addWidget(self.bar, 1)
        self.cancel = button("Cancelar", self.cancelAll)
        f.addWidget(self.cancel)
        f.addWidget(button(" Abrir pasta", self.openFolder, "", "folder"))
        root.addWidget(footer)
        for key, action in [
            ("Ctrl+O", self.files),
            ("Ctrl+L", self.entry.setFocus),
            ("Ctrl+Return", self.addText),
            ("Ctrl+E", self.start),
            ("Ctrl+H", self.history),
            ("Esc", self.cancelAll),
            ("Ctrl+Shift+O", self.directory),
        ]:
            QShortcut(key, self).activated.connect(action)
        shortcut = QShortcut("Return", self.table)
        shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        shortcut.activated.connect(lambda: self.menu(self.table.currentRow()))
        self.theme()
        self.refresh()

    def resizeEvent(self, event):
        compact = self.width() < 1020
        self.main.setDirection(
            QBoxLayout.Direction.TopToBottom if compact else QBoxLayout.Direction.LeftToRight
        )
        self.optionsBox.setFixedWidth(300) if not compact else self.optionsBox.setMaximumWidth(
            16777215
        )
        if compact:
            self.optionsBox.setMinimumWidth(0)
        self.tag.setVisible(not compact)
        super().resizeEvent(event)

    def theme(self):
        dark = self.cfg["theme"] == "Escuro"
        color = "#95B9FF" if dark else "#0048F7"

        palette = QApplication.style().standardPalette()
        if dark:
            for role in ("Window", "Button", "Base"):
                palette.setColor(getattr(QPalette.ColorRole, role), QColor("#161D29"))
            for role in ("WindowText", "Text", "ButtonText"):
                palette.setColor(getattr(QPalette.ColorRole, role), QColor("#F4F4F0"))
        QApplication.setPalette(palette)
        self.setStyleSheet(style(dark))
        for btn in self.findChildren(QPushButton):
            if btn.property("glyph"):
                btn.setIcon(icon(btn.property("glyph"), "white" if btn == self.export else color))
        self.emptyIcon.setPixmap(icon("play", color).pixmap(52, 52))
        self.dropIcon.setPixmap(icon("upload", color).pixmap(24, 24))

    def formatChanged(self, value):
        self.quality.blockSignals(True)
        self.quality.clear()
        self.quality.addItems(qualities(value))
        self.quality.blockSignals(False)
        self.refreshSizes()
        self.updateControls()

    def qualityChanged(self, _value):
        self.refreshSizes()
        self.updateControls()

    def itemSize(self, x: Item) -> tuple[int, bool]:
        if x.state == State.DONE and x.output:
            try:
                return Path(x.output).stat().st_size, False
            except OSError:
                pass
        if x.path:
            return x.size, False
        sz = x.estimated_size(self.fmt.currentText(), self.quality.currentText())
        return sz, bool(x.estimates and sz)

    def refreshSizes(self):
        t = self.table
        t.blockSignals(True)
        for r, x in enumerate(self.items):
            sz, approx = self.itemSize(x)
            cell = t.item(r, 3)
            if cell is not None:
                cell.setText(format_size(sz, approx))
        t.blockSignals(False)

    def save(self, event=None):
        self.cfg.update(
            fmt=self.fmt.currentText(), quality=self.quality.currentText(), folder=self.dest.text()
        )
        self.store.save(self.items, self.cfg, event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        data = event.mimeData()
        self.add(
            [u.toLocalFile() if u.isLocalFile() else u.toString() for u in data.urls()]
            if data.hasUrls()
            else data.text().splitlines()
        )
        event.acceptProposedAction()

    def addText(self):
        if not self.busy():
            self.add(
                [s.strip().strip('"') for s in self.entry.toPlainText().splitlines() if s.strip()]
            )
            self.entry.clear()

    def files(self):
        if self.busy():
            return
        paths, _ = QFileDialog.getOpenFileNames(self, "Importar mídia", self.cfg["last"])
        if paths:
            self.cfg["last"] = str(Path(paths[0]).parent)
            self.add(paths)

    def directory(self):
        if self.busy():
            return
        path = QFileDialog.getExistingDirectory(self, "Importar pasta", self.cfg["last"])
        if path:
            self.cfg["last"] = path
            self.add([path])

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, "Pasta de destino", self.dest.text())
        if path:
            self.dest.setText(path)

    def openFolder(self):
        try:
            folder = local(Path(self.dest.text()))
            if folder.is_dir():
                reveal(folder)
                return
        except (ValueError, OSError):
            pass
        QMessageBox.information(
            self, "Destino", "Escolha uma pasta existente ou faça uma exportação primeiro."
        )

    def busy(self):
        return self.loading or bool(self.active or self.pending)

    def add(self, values, playlist_ref=None):
        if not values or self.busy():
            return
        self.loading = True
        self.stop.clear()
        self.batch = []
        self.updateControls()
        self.pool.start(Task(self.events, self.stop, "", values, playlist_ref))

    def imported(self, items, playlist_ref):
        self.loading = False
        if self.stop.is_set():
            self.refresh()
            return
        if isinstance(playlist_ref, str):
            if items and not items[0].error:
                self.items = [x for x in self.items if x.ref != playlist_ref]
                merge(self.items, items, self.cfg["copies"])
            elif items:
                self.details(items[0].error)
        else:
            merge(self.items, items, self.cfg["copies"])
        self.save()
        self.refresh()

    def refresh(self):
        t = self.table
        t.blockSignals(True)
        t.setRowCount(0)
        t.setRowCount(len(self.items))
        t.setVisible(bool(self.items))
        self.empty.setVisible(not self.items)
        self.count.setText(str(len(self.items)))
        for r, x in enumerate(self.items):
            check = QTableWidgetItem()
            if x.selectable and x.state not in (State.RUN, State.QUEUE):
                check.setCheckState(Qt.CheckState.Checked if x.checked else Qt.CheckState.Unchecked)
            else:
                check.setFlags(Qt.ItemFlag.NoItemFlags)
            t.setItem(r, 0, check)
            if x.ref.startswith("list:"):
                check.setToolTip("Liste os vídeos para escolher quais baixar.")
            s = int(x.seconds)
            source = (
                ("YouTube · " + x.ref[2:] if x.ref else "Local") if x.path or x.ref else "Entrada"
            )
            if x.ref and not x.path:
                source = "Playlist do YouTube" if x.ref.startswith("list:") else x.platform
            name = x.title + "\n" + source
            sz, approx = self.itemSize(x)
            for c, val in enumerate(
                [
                    name,
                    Path(x.path).suffix[1:].upper() if x.path else "Link" if x.ref else "—",
                    format_size(sz, approx),
                    f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}" if x.seconds else "—",
                ],
                1,
            ):
                cell = QTableWidgetItem(val)
                cell.setToolTip(x.title + "\n" + (x.path or x.ref))
                t.setItem(r, c, cell)
            self.stateCell(r, x)
            action = button("•••", lambda row=r: self.menu(row), "plain")
            action.setAccessibleName("Ações de " + x.title)
            t.setCellWidget(r, 6, action)
        t.blockSignals(False)
        self.updateControls()

    def stateCell(self, r, x):
        if x.ref.startswith("list:"):
            link = button("Listar vídeos", lambda: self.add([x.ref], x.ref), "plain")
            link.setEnabled(not self.busy())
            self.table.setCellWidget(r, 5, link)
            return
        value = x.state.value
        if x.online:
            if x.state in (State.REF, State.WAIT, State.LINK):
                value = "Pronto para baixar"
            if x.state == State.RUN:
                value = self.phase.get(x.uid, "Consultando…")
            if x.state == State.ERROR:
                self.table.setCellWidget(
                    r, 5, button("Ver falha", lambda: self.details(x.error), "plain")
                )
                return
        if x.state == State.RUN and x.uid in self.percent:
            value += f" {self.percent[x.uid]}%"
            if x.uid in self.eta:
                value += f" · {format_eta(self.eta[x.uid])}"
        cell = label(
            value, "good" if x.state == State.DONE else "bad" if x.state == State.ERROR else "sub"
        )
        cell.setToolTip(x.error or x.output or value)
        self.table.setCellWidget(r, 5, cell)

    def checked(self, cell):
        if cell.column() == 0:
            self.items[cell.row()].checked = cell.checkState() == Qt.CheckState.Checked
            self.updateControls()

    def toggle(self):
        for x in self.items:
            x.checked = self.all.isChecked() and x.selectable
        self.refresh()

    def clear(self):
        self.items.clear()
        self.batch = []
        self.save()
        self.refresh()

    def overall(self, x):
        n = self.percent.get(x.uid, 0)
        if not x.online:
            return n
        return (50 if self.phase.get(x.uid) == "Convertendo" else 0) + n // 2

    def updateControls(self):
        busy = self.busy()
        for w in [self.inputBox, self.settingsBtn, self.optionsBox, self.all, self.clearBtn]:
            w.setEnabled(not busy)
        self.cancel.setVisible(busy)
        self.table.setEnabled(not self.loading)
        selected = [x for x in self.items if x.checked]
        self.all.setChecked(
            bool(selected) and len(selected) == sum(x.selectable for x in self.items)
        )
        sizes = [self.itemSize(x) for x in selected]
        total_size = sum(s for s, _ in sizes)
        any_approx = any(a for _, a in sizes)
        online = any(x.online for x in selected)
        if total_size > 0:
            self.summary.setText(
                f"{len(selected)} selecionado(s)  ·  {format_size(total_size, any_approx)}"
            )
        elif online:
            self.summary.setText(f"{len(selected)} selecionado(s) para baixar")
        else:
            self.summary.setText(f"{len(selected)} selecionado(s)  ·  0.0 MB")
        if any(x.online for x in self.batch) and self.busy():
            self.export.setText(" Em andamento")
        else:
            self.export.setText(" Baixar e exportar" if online else " Exportar selecionados")
        self.export.setEnabled(bool(selected) and not busy)
        self.all.setEnabled(not busy and any(x.selectable for x in self.items))
        group = self.batch or self.items
        done = sum(x.state == State.DONE for x in group)
        failed = sum(x.state == State.ERROR for x in group)
        active_etas = [self.eta[uid] for uid in self.active if uid in self.eta]
        eta_text = f"    ·    Restante {format_eta(max(active_etas))}" if active_etas else ""
        self.status.setText(
            "Analisando links e arquivos…"
            if self.loading
            else f"{done} concluído(s)    ·    {failed} falha(s){eta_text}"
        )
        unknown = self.loading or any(
            x.state == State.RUN and x.uid not in self.percent for x in group
        )
        self.bar.setRange(0, 0 if unknown else max(1, 100 * len(group)))
        self.bar.setValue(
            sum(
                self.overall(x)
                if x.state == State.RUN
                else 100
                if x.state in (State.DONE, State.ERROR, State.STOP, State.SKIP)
                else 0
                for x in group
            )
        )

    def menu(self, row):
        if row < 0 or row >= len(self.items):
            return
        x = self.items[row]
        m = QMenu(self)
        if x.error:
            m.addAction("Detalhes", lambda: self.details(x.error))
        if x.output and Path(x.output).is_file():
            m.addAction("Abrir arquivo", lambda: reveal(x.output))
        if x.ref.startswith(("v:", "list:")):
            m.addAction(
                "YouTube Studio",
                lambda: QDesktopServices.openUrl(QUrl("https://studio.youtube.com/")),
            )
            m.addAction(
                "Google Takeout",
                lambda: QDesktopServices.openUrl(QUrl("https://takeout.google.com/")),
            )
        if not self.busy():
            if x.state == State.ERROR and not x.selectable:
                m.addAction("Importar arquivo local", self.files)
            if x.ref.startswith("list:"):
                m.addAction("Listar vídeos", lambda: self.add([x.ref], x.ref))
                m.addAction("Importar CSV da playlist", self.files)
            if x.selectable:
                m.addAction(
                    "Tentar novamente"
                    if x.state in (State.ERROR, State.STOP)
                    else "Exportar este item",
                    lambda: self.start(x),
                )
            m.addAction("Remover da fila", lambda: self.remove(x))
        elif x.uid in self.active:
            m.addAction("Cancelar item", self.active[x.uid].set)
        if not m.isEmpty():
            m.exec(
                self.table.cellWidget(row, 6).mapToGlobal(
                    self.table.cellWidget(row, 6).rect().bottomLeft()
                )
            )

    def remove(self, x):
        self.items.remove(x)
        self.batch = []
        self.save()
        self.refresh()

    def details(self, error):
        msg = QMessageBox(self)
        msg.setWindowTitle("Detalhes da falha")
        msg.setTextFormat(Qt.TextFormat.PlainText)
        msg.setText(error.splitlines()[0])
        msg.setDetailedText(error)
        msg.exec()

    def start(self, only=None):
        if self.busy():
            return
        selected = [only] if only else [x for x in self.items if x.checked and x.selectable]
        if not selected:
            return
        try:
            local(Path(self.dest.text()))
        except (OSError, ValueError) as e:
            self.details(str(e))
            return
        self.save()
        self.opts = Options(**{k: self.cfg[k] for k in Options.__annotations__})
        if (
            self.opts.collision == "Substituir"
            and QMessageBox.question(
                self,
                "Substituir arquivos?",
                "Arquivos de mesmo nome serão substituídos. Continuar?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.phase.clear()
        self.percent.clear()
        self.eta.clear()
        self.batch = selected
        self.pending = selected.copy()
        self.protected = {Path(x.path) for x in self.items if x.path}
        for x in selected:
            x.state = State.QUEUE
            x.error = x.output = ""
            x.checked = False
        self.pump()

    def pump(self):
        while self.pending and len(self.active) < self.cfg["workers"]:
            x = self.pending.pop(0)
            x.state = State.RUN
            stop = self.active[x.uid] = threading.Event()
            self.pool.start(
                Task(
                    self.events, stop, x.uid, x, self.opts, self.items.index(x) + 1, self.protected
                )
            )
        self.save()
        self.refresh()

    def detailsReceived(self, uid, title, seconds, size, phase):
        if uid not in self.active:
            return
        x = next(i for i in self.items if i.uid == uid)
        x.title, x.seconds, x.size = title, seconds, size
        self.phase[uid] = phase
        self.percent.pop(uid, None)
        self.eta.pop(uid, None)
        self.refresh()

    def progress(self, uid, value, eta=-1):
        if uid not in self.active:
            return
        self.percent[uid] = value
        if eta >= 0:
            self.eta[uid] = eta
        else:
            self.eta.pop(uid, None)
        for r, x in enumerate(self.items):
            if x.uid == uid:
                self.stateCell(r, x)
                break
        self.updateControls()

    def finished(self, uid, state, msg):
        self.active.pop(uid, None)
        self.eta.pop(uid, None)
        x = next(i for i in self.items if i.uid == uid)
        x.state = state
        if state == State.ERROR:
            x.error = msg
        else:
            x.output = msg
        self.save(x)
        self.pump()

    def cancelAll(self):
        self.stop.set()
        for stop in self.active.values():
            stop.set()
        for x in self.pending:
            x.state = State.STOP
            self.save(x)
        self.pending.clear()
        self.refresh()

    def closeEvent(self, event):
        if self.busy():
            self.cancelAll()
            self.pool.waitForDone()
            QApplication.processEvents()
        self.save()
        self.store.db.close()
        event.accept()

    def settings(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Configurações")
        dlg.setMinimumWidth(420)
        f = QFormLayout(dlg)
        f.setSpacing(16)
        theme = combo("Tema", ["Claro", "Escuro"], self.cfg["theme"])
        conflict = combo(
            "Se já existir", ["Renomear", "Pular", "Substituir"], self.cfg["collision"]
        )
        workers = QSpinBox()
        workers.setRange(1, 6)
        workers.setValue(self.cfg["workers"])
        f.addRow("&Tema", theme)
        f.addRow("Se já &existir", conflict)
        f.addRow("Tarefas &simultâneas", workers)
        boxes = {}
        for key, title in [
            ("copies", "Manter cópias distintas"),
            ("numbered", "Numerar pela ordem da fila"),
            ("folders", "Criar subpastas por formato"),
            ("copy", "Cópia rápida sem reconverter quando compatível"),
        ]:
            cb = QCheckBox(title)
            cb.setChecked(self.cfg[key])
            boxes[key] = cb
            f.addRow(cb)
        f.addRow(label("Reconverter não aumenta a qualidade da fonte.", "sub"))
        ok = button("Salvar", dlg.accept, "primary")
        f.addRow(ok)
        if dlg.exec():
            self.cfg.update(
                theme=theme.currentText(),
                collision=conflict.currentText(),
                workers=workers.value(),
                **{k: w.isChecked() for k, w in boxes.items()},
            )
            self.theme()
            self.save()

    def history(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Histórico local")
        dlg.resize(740, 420)
        lay = QVBoxLayout(dlg)
        rows = self.store.db.execute(
            "SELECT * FROM history ORDER BY rowid DESC LIMIT 500"
        ).fetchall()
        grid = QTableWidget(len(rows), 4)
        grid.setHorizontalHeaderLabels(["Data", "Nome", "Estado", "Destino"])
        grid.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = QTableWidgetItem(value)
                cell.setToolTip(value)
                grid.setItem(i, j, cell)
        grid.setColumnWidth(0, 166)
        grid.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(grid)
        lay.addWidget(button("Fechar", dlg.accept))
        dlg.exec()

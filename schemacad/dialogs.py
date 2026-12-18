"""Finestre di dialogo: proprietà, testo, foglio, cartiglio, guida."""
import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QDoubleSpinBox, QFormLayout, QHBoxLayout,
                               QHeaderView, QKeySequenceEdit, QLabel, QLineEdit, QPlainTextEdit,
                               QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from . import i18n
from .i18n import tr
from .settings import APP_AUTHOR, APP_NAME, APP_VERSION


def _buttons(dlg):
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(tr("ok"))
    bb.button(QDialogButtonBox.Cancel).setText(tr("cancel"))
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    return bb


class ComponentDialog(QDialog):
    def __init__(self, comp, project, parent=None):
        super().__init__(parent)
        self.comp = comp
        sym = comp.sym
        lang = i18n.language()
        self.setWindowTitle(tr("dlg_props_title", name=sym.name(lang)))
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        head = QLabel("<b>%s</b>" % sym.name(lang))
        lay.addWidget(head)
        form = QFormLayout()
        lay.addLayout(form)

        self.name_w = None
        if sym.role != "none" or sym.id == "offpage":
            if sym.role == "slave":
                cb = QComboBox()
                cb.setEditable(True)
                cb.addItems(project.masters(sym.group))
                cb.setCurrentText(comp.name)
                self.name_w = cb
                form.addRow(tr("p_name"), cb)
                form.addRow("", QLabel("<i>%s</i>" % tr("p_name_slave_hint")))
            else:
                le = QLineEdit(comp.name)
                self.name_w = le
                form.addRow(tr("p_label") if sym.id == "offpage" else tr("p_name"), le)
                if sym.role == "master":
                    form.addRow("", QLabel("<i>%s</i>" % tr("p_name_master_hint")))

        self.desc = QLineEdit(comp.props.get("desc", ""))
        if sym.role != "none":
            form.addRow(tr("p_desc"), self.desc)

        self.widgets = {}
        for pd in sym.props:
            v = comp.props.get(pd.key, pd.default)
            if pd.kind == "choice":
                w = QComboBox()
                for val, it, en in pd.options:
                    w.addItem(it if lang == "it" else en, val)
                idx = max(0, w.findData(str(v)))
                w.setCurrentIndex(idx)
            elif pd.kind == "float":
                w = QDoubleSpinBox()
                w.setDecimals(1)
                w.setRange(pd.minimum or 0, pd.maximum or 1e6)
                w.setSuffix(" s")
                w.setValue(float(v))
            elif pd.kind == "int":
                w = QSpinBox()
                w.setRange(pd.minimum or 0, pd.maximum or 999)
                w.setValue(int(v))
            elif pd.kind == "key":
                box = QWidget()
                hl = QHBoxLayout(box)
                hl.setContentsMargins(0, 0, 0, 0)
                kse = QKeySequenceEdit(QKeySequence(v or ""))
                try:
                    kse.setMaximumSequenceLength(1)
                except AttributeError:
                    pass
                clr = QPushButton(tr("clear"))
                clr.clicked.connect(kse.clear)
                hl.addWidget(kse, 1)
                hl.addWidget(clr)
                form.addRow(tr(pd.label), box)
                self.widgets[pd.key] = kse
                continue
            else:
                w = QLineEdit(str(v))
            form.addRow(tr(pd.label), w)
            self.widgets[pd.key] = w

        terms = [t for t in sym.terms(comp.props) if t.label]
        self.table = None
        if terms:
            lay.addWidget(QLabel(tr("p_terminals")))
            tb = QTableWidget(len(terms), 2)
            tb.setHorizontalHeaderLabels([tr("p_term_default"), tr("p_term_label")])
            tb.verticalHeader().setVisible(False)
            tb.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            tb.setSelectionMode(QAbstractItemView.SingleSelection)
            for r, t in enumerate(terms):
                a = QTableWidgetItem(t.label)
                a.setFlags(Qt.ItemIsEnabled)
                a.setData(Qt.UserRole, t.id)
                tb.setItem(r, 0, a)
                tb.setItem(r, 1, QTableWidgetItem(comp.tlabels.get(t.id, t.label)))
            tb.setMaximumHeight(min(260, 30 + 26 * len(terms)))
            lay.addWidget(tb)
            self.table = tb
        lay.addWidget(_buttons(self))

    def apply(self):
        c = self.comp
        if self.name_w is not None:
            txt = self.name_w.currentText() if isinstance(self.name_w, QComboBox) else self.name_w.text()
            c.name = txt.strip()
        if c.sym.role != "none":
            c.props["desc"] = self.desc.text().strip()
        for key, w in self.widgets.items():
            if isinstance(w, QComboBox):
                c.props[key] = w.currentData()
            elif isinstance(w, QDoubleSpinBox):
                c.props[key] = round(w.value(), 1)
            elif isinstance(w, QSpinBox):
                c.props[key] = w.value()
            elif isinstance(w, QKeySequenceEdit):
                c.props[key] = w.keySequence().toString()
            else:
                c.props[key] = w.text()
        if self.table is not None:
            tl = {}
            for r in range(self.table.rowCount()):
                tid = self.table.item(r, 0).data(Qt.UserRole)
                default = self.table.item(r, 0).text()
                val = self.table.item(r, 1).text().strip()
                if val and val != default:
                    tl[tid] = val
            c.tlabels = tl
        c.geometry_changed()


class TextDialog(QDialog):
    def __init__(self, text="", size=3.0, bold=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_text_title"))
        lay = QVBoxLayout(self)
        self.edit = QPlainTextEdit(text)
        self.edit.setMinimumSize(360, 120)
        lay.addWidget(self.edit)
        form = QFormLayout()
        self.size = QDoubleSpinBox()
        self.size.setRange(1.0, 30.0)
        self.size.setSingleStep(0.5)
        self.size.setSuffix(" mm")
        self.size.setValue(size)
        self.bold = QCheckBox(tr("bold"))
        self.bold.setChecked(bold)
        form.addRow(tr("text_size"), self.size)
        form.addRow("", self.bold)
        lay.addLayout(form)
        lay.addWidget(_buttons(self))

    def values(self):
        return self.edit.toPlainText(), self.size.value(), self.bold.isChecked()


class SheetDialog(QDialog):
    def __init__(self, sheet, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_sheet_title"))
        form = QFormLayout(self)
        self.name = QLineEdit(sheet.name)
        self.fmt = QComboBox()
        self.fmt.addItems(["A4", "A3"])
        self.fmt.setCurrentText(sheet.fmt)
        self.orient = QComboBox()
        self.orient.addItem(tr("landscape"), "L")
        self.orient.addItem(tr("portrait"), "P")
        self.orient.setCurrentIndex(0 if sheet.orient == "L" else 1)
        form.addRow(tr("sheet_name"), self.name)
        form.addRow(tr("sheet_format"), self.fmt)
        form.addRow(tr("sheet_orient"), self.orient)
        form.addRow(_buttons(self))

    def values(self):
        return self.name.text().strip(), self.fmt.currentText(), self.orient.currentData()


class ProjectDialog(QDialog):
    FIELDS = [("title", "tb_title"), ("author", "tb_author"), ("school", "tb_school"),
              ("class", "tb_class"), ("date", "tb_date"), ("number", "tb_drawing")]

    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_project_title"))
        self.setMinimumWidth(420)
        form = QFormLayout(self)
        self.w = {}
        for key, lab in self.FIELDS:
            le = QLineEdit(info.get(key, ""))
            if key == "date" and not info.get("date"):
                le.setPlaceholderText(datetime.date.today().strftime("%d/%m/%Y"))
            self.w[key] = le
            form.addRow(tr(lab), le)
        today = QPushButton(tr("today"))
        today.clicked.connect(lambda: self.w["date"].setText(
            datetime.date.today().strftime("%d/%m/%Y")))
        form.addRow("", today)
        form.addRow(_buttons(self))

    def values(self):
        return {k: w.text().strip() for k, w in self.w.items()}


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("help_keys_title"))
        lay = QVBoxLayout(self)
        lab = QLabel(tr("help_keys_html"))
        lab.setTextFormat(Qt.RichText)
        lab.setWordWrap(True)
        lay.addWidget(lab)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("close"))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


class CheckDialog(QDialog):
    """Problemi trovati prima della simulazione: clic per andare al punto."""

    def __init__(self, problems, goto, parent=None, on_connect=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QListWidget
        self.connected = False
        self.setWindowTitle(tr("chk_title"))
        self.setMinimumSize(520, 300)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("chk_intro", n=len(problems))))
        lst = QListWidget()
        for text, sheet, item in problems:
            lst.addItem(text)
        lst.currentRowChanged.connect(lambda r: goto(problems[r][1], problems[r][2]) if r >= 0
                                      else None)
        lay.addWidget(lst, 1)
        bb = QDialogButtonBox()
        free = sum(1 for _, _, it in problems if getattr(it, "kind", "") == "wire")
        if free and on_connect is not None:
            # "Collega": risolve da solo i fili scollegati, poi avvia la prova
            self.btn_connect = bb.addButton(tr("btn_connect_dlg"), QDialogButtonBox.ActionRole)
            self.btn_connect.setStyleSheet("font-weight: bold;")

            def do_connect():
                on_connect()
                self.connected = True
                self.accept()
            self.btn_connect.clicked.connect(do_connect)
        run = bb.addButton(tr("chk_run"), QDialogButtonBox.AcceptRole)
        bb.addButton(tr("cancel"), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        # se si possono collegare i fili è la scelta proposta, altrimenti "Avvia comunque"
        (self.btn_connect if free and on_connect is not None else run).setDefault(True)
        lay.addWidget(bb)


class LevelDialog(QDialog):
    """Scelta del livello all'avvio: un pulsante grande per ogni livello (SPEC §5.1)."""

    ICONS = {"elementare": ("k_bulb", {}), "media": ("m_led", {}), "superiore": ("coil", {})}

    def __init__(self, available, current, parent=None, language=None):
        super().__init__(parent)
        from PySide6.QtCore import QSize
        from PySide6.QtWidgets import QButtonGroup, QToolButton
        from .icons import app_icon, symbol_icon

        self.setWindowIcon(app_icon())
        self.chosen = None
        self.language = language or i18n.language()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(16)
        # lingua del programma: si sceglie qui, poi tutto il resto è in quella lingua
        lang_row = QHBoxLayout()
        lang_row.addStretch(1)
        self.lang_label = QLabel()
        lang_row.addWidget(self.lang_label)
        self.lang_buttons = {}
        group = QButtonGroup(self)
        for code, text in (("it", "Italiano"), ("en", "English")):
            lb = QPushButton(text)
            lb.setCheckable(True)
            lb.setFocusPolicy(Qt.NoFocus)
            lb.setMinimumWidth(110)
            lb.setStyleSheet(
                "QPushButton { font-size: 11pt; padding: 6px 14px; border: 2px solid #b0bec5;"
                " border-radius: 8px; background: #fafafa; }"
                "QPushButton:checked { border-color: #1565c0; background: #1565c0; color: white;"
                " font-weight: bold; }")
            lb.setChecked(code == self.language)
            lb.clicked.connect(lambda _=False, c=code: self.set_language(c))
            group.addButton(lb)
            lang_row.addWidget(lb)
            self.lang_buttons[code] = lb
        lang_row.addStretch(1)
        lay.addLayout(lang_row)
        self.title = QLabel()
        self.title.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.title)
        row = QHBoxLayout()
        row.setSpacing(18)
        self.buttons = {}
        for lv in available:
            b = QToolButton()
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            sid, preset = self.ICONS.get(lv, ("coil", {}))
            b.setIcon(symbol_icon(sid, preset, 96))
            b.setIconSize(QSize(96, 96))
            b.setMinimumSize(280, 250)
            b.setCheckable(True)
            b.setStyleSheet(
                "QToolButton { font-size: 11pt; border: 2px solid #b0bec5; border-radius: 12px;"
                " background: #fafafa; padding: 10px; }"
                "QToolButton:hover { background: #e3f2fd; }"
                "QToolButton:checked, QToolButton:focus { border: 3px solid #1565c0;"
                " background: #e3f2fd; }")
            b.clicked.connect(lambda _=False, lv=lv: self.choose(lv))
            row.addWidget(b)
            self.buttons[lv] = b
        lay.addLayout(row)
        cur = self.buttons.get(current) or next(iter(self.buttons.values()))
        cur.setChecked(True)
        cur.setFocus()
        self._default = current if current in self.buttons else available[0]
        self.retranslate()

    def _tr(self, key):
        """Testo nella lingua scelta in questa finestra."""
        return i18n.both(key)[1 if self.language == "en" else 0]

    def retranslate(self):
        """Una sola lingua: quella del selettore (cambia subito al clic)."""
        self.setWindowTitle("%s - %s" % (APP_NAME, self._tr("dlg_level_title")))
        self.lang_label.setText(self._tr("dlg_level_language"))
        self.title.setText("<h2>%s</h2>" % self._tr("dlg_level_text"))
        for lv, b in self.buttons.items():
            b.setText("%s\n\n%s" % (self._tr("level_" + lv), self._tr("level_%s_desc" % lv)))

    def set_language(self, code):
        self.language = "en" if code == "en" else "it"
        for c, b in self.lang_buttons.items():
            b.setChecked(c == self.language)
        self.retranslate()

    def choose(self, lv):
        self.chosen = lv
        self.accept()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            for lv, b in self.buttons.items():
                if b.hasFocus():
                    self.choose(lv)
                    return
            self.choose(self._default)
            return
        super().keyPressEvent(e)


def about_text():
    return tr("about_html", app=APP_NAME, ver=APP_VERSION, author=APP_AUTHOR)

"""Finestra principale: menu, barre degli strumenti, barra a categorie, schede dei fogli."""
import json
import os

import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (QApplication, QFileDialog, QInputDialog, QLabel, QLineEdit, QMainWindow,
                               QMenu, QMessageBox, QPushButton, QTabBar, QToolBar, QToolButton,
                               QVBoxLayout,
                               QWidget, QHBoxLayout)

from . import i18n, levels, sounds
from .dialogs import (CheckDialog, ComponentDialog, HelpDialog, ProjectDialog, SheetDialog,
                      TextDialog, about_text)
from .editor import EditorView, merge_junctions
from .i18n import tr
from .icons import app_icon, symbol_icon, tool_icon
from .items import ComponentItem, ShortCloudItem, TextItem, WireItem, item_from_dict, new_uid
from .printing import export_pdf, render_sheets
from .render import RenderFlags
from .dcsim import DCSimulator
from .simulator import Simulator, check_project
from .scene import Project, SheetScene
from .settings import APP_NAME, FILE_EXT, settings
from .symbols import LIB, entry_name

MAX_HISTORY = 200


def tr_tip(key):
    """Testo del suggerimento, o stringa vuota se non c'è."""
    t = tr(key)
    return "" if t == key else t


def tip_html(title, body="", shortcut=None):
    """Suggerimento: titolo in grassetto, tasto tra parentesi, spiegazione sotto."""
    head = "<b>%s</b>" % title.replace("&", "").rstrip("…")
    if shortcut:
        head += " (%s)" % shortcut
    return "<p>%s%s</p>" % (head, "<br>" + body if body else "")
LABEL_MAX = 24        # lunghezza massima dell'etichetta (elementare)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowIcon(app_icon())
        self.resize(1300, 850)
        self.chime_on = {}       # campanelli alimentati (per din / don)
        sounds.set_enabled(settings().sound)
        self.project = Project.new()
        self.history = []
        self.hist_idx = -1
        self.saved_state = None
        self.clipboard = None
        self.paste_count = 0
        self.sim = None
        self.sim_timer = QTimer(self)
        self.sim_timer.setInterval(50)
        self.sim_timer.timeout.connect(self.sim_tick)
        self.sim_last = 0.0
        self.short_cloud = None

        self.view = EditorView(self)
        # pulsante "Collega" ben visibile sopra il disegno quando ci sono fili scollegati
        self.btn_connect = QPushButton(self.view)
        self.btn_connect.setObjectName("btn_connect")
        self.btn_connect.setCursor(Qt.PointingHandCursor)
        self.btn_connect.setStyleSheet(
            "QPushButton { background: #d32f2f; color: white; font-weight: bold; font-size: 10pt;"
            " border: 2px solid #b71c1c; border-radius: 8px; padding: 6px 14px; }"
            "QPushButton:hover { background: #e53935; }")
        self.btn_connect.clicked.connect(self.connect_free_wires)
        self.btn_connect.move(14, 14)
        self.btn_connect.hide()
        self.tabs = QTabBar()
        self.tabs.setShape(QTabBar.RoundedSouth)
        self.tabs.setMovable(True)
        self.tabs.setExpanding(False)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.tabMoved.connect(self.on_tab_moved)
        self.tabs.tabBarDoubleClicked.connect(lambda i: self.sheet_setup())
        self.tabs.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabs.customContextMenuRequested.connect(self.tab_menu)
        self.add_sheet_btn = QToolButton()
        self.add_sheet_btn.setIcon(tool_icon("sheet_add"))
        self.add_sheet_btn.setAutoRaise(True)
        self.add_sheet_btn.clicked.connect(self.add_sheet)

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.view, 1)
        bottom = QHBoxLayout()
        bottom.setContentsMargins(4, 0, 4, 0)
        bottom.addWidget(self.tabs)
        bottom.addWidget(self.add_sheet_btn)
        bottom.addStretch(1)
        lay.addLayout(bottom)
        self.setCentralWidget(central)

        self.lbl_pos = QLabel()
        self.lbl_grid = QLabel()
        self.lbl_hint = QLabel()
        self.lbl_sim = QLabel()
        self.lbl_sim.setStyleSheet("QLabel { color: white; background: #2e7d32; padding: 1px 8px;"
                                   " font-weight: bold; }")
        self.lbl_sim.hide()
        self.lbl_level = QLabel()
        self.statusBar().addWidget(self.lbl_sim)
        self.statusBar().addWidget(self.lbl_hint, 1)
        self.statusBar().addPermanentWidget(self.lbl_level)
        self.statusBar().addPermanentWidget(self.lbl_grid)
        self.statusBar().addPermanentWidget(self.lbl_pos)
        self.view.cursorMoved.connect(self.on_cursor)
        self.view.hint.connect(self.lbl_hint.setText)
        self.view.modeChanged.connect(self.on_mode_changed)

        self.toolbars = []
        self.build_ui()
        self.load_project(self.project, reset_history=True)
        self.view.set_mode("select")

    # ================================================================== interfaccia
    def act(self, key, slot, shortcut=None, icon=None, checkable=False, checked=False):
        a = QAction(tr(key), self)
        sc = None
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
            sc = QKeySequence(shortcut).toString(QKeySequence.NativeText)
        a.setToolTip(tip_html(tr(key), tr_tip("tip_" + key), sc))
        if icon:
            a.setIcon(tool_icon(icon))
        if checkable:
            a.setCheckable(True)
            a.setChecked(checked)
            a.toggled.connect(slot)
        else:
            a.triggered.connect(slot)
        self.actions_[key] = a
        return a

    def build_ui(self):
        """Costruisce (o ricostruisce, al cambio lingua) menu e barre."""
        mb = self.menuBar()
        mb.clear()
        for tb in self.toolbars:
            self.removeToolBar(tb)
            tb.deleteLater()
        self.toolbars = []
        self.actions_ = {}
        st = settings()
        A = self.act

        A("act_new", self.file_new, "Ctrl+N", "new")
        A("act_open", self.file_open, "Ctrl+O", "open")
        A("act_save", self.file_save, "Ctrl+S", "save")
        A("act_save_as", self.file_save_as, "Ctrl+Shift+S")
        A("act_project", self.project_props, None, "props")
        A("act_print", self.file_print, "Ctrl+P", "print")
        A("act_pdf", self.file_pdf, None, "pdf")
        A("act_export_dxf", lambda: self.file_export("dxf"))
        A("act_export_svg", lambda: self.file_export("svg"))
        A("act_export_kicad", lambda: self.file_export("kicad"))
        A("act_exit", self.close, "Alt+F4")
        A("act_undo", self.undo, "Ctrl+Z", "undo")
        A("act_redo", self.redo, "Ctrl+Y", "redo")
        A("act_cut", self.cut, "Ctrl+X")
        A("act_copy", self.copy, "Ctrl+C")
        A("act_paste", self.paste, "Ctrl+V")
        A("act_delete", lambda: self.view.delete_selection(), "Del", "delete")
        A("act_select_all", self.select_all, "Ctrl+A")
        A("act_rotate", lambda: self.view.rotate_selection(), "R", "rotate")
        A("act_mirror", lambda: self.view.mirror_selection(), "M", "mirror")
        A("act_properties", self.edit_selected, "F2", "props")
        A("act_zoom_in", lambda: self.view.zoom(1.25), "Ctrl++", "zoom_in")
        A("act_zoom_out", lambda: self.view.zoom(0.8), "Ctrl+-", "zoom_out")
        A("act_zoom_fit", lambda: self.view.zoom_fit(), "Ctrl+0", "zoom_fit")
        A("act_grid", self.toggle_grid, "F7", "grid", True, st.show_grid)
        A("act_snap", self.toggle_snap, "F9", "snap", True, st.snap)
        A("mode_select", lambda: self.view.set_mode("select"), "S", "select")
        A("mode_wire", lambda: self.view.set_mode("wire"), "W", "wire")
        A("mode_junction", lambda: self.view.set_mode("place", "@junction"), "J", "junction")
        A("mode_text", lambda: self.view.set_mode("text"), "T", "text")
        A("mode_line", lambda: self.view.set_mode("line"), "L", "line")
        A("mode_rect", lambda: self.view.set_mode("rect"), None, "rect")
        A("mode_ellipse", lambda: self.view.set_mode("ellipse"), None, "ellipse")
        A("act_sheet_add", self.add_sheet, None, "sheet_add")
        A("act_sheet_setup", self.sheet_setup)
        A("act_sheet_delete", self.delete_sheet)
        A("act_sheet_left", lambda: self.move_sheet(-1))
        A("act_sheet_right", lambda: self.move_sheet(1))
        A("sim_start", self.start_sim, "F5", "sim_start")
        A("sim_pause", self.pause_sim, "F6", "sim_pause", True, False)
        A("sim_stop", self.stop_sim, "Shift+F5", "sim_stop")
        A("act_help_keys", lambda: HelpDialog(self).exec(), "F1")
        A("act_about", self.about)
        A("act_sound", self.toggle_sound, None, "sound", True, st.sound)

        modes = QActionGroup(self)
        for k in ("mode_select", "mode_wire", "mode_junction", "mode_text", "mode_line",
                  "mode_rect", "mode_ellipse"):
            self.actions_[k].setCheckable(True)
            modes.addAction(self.actions_[k])
        self.actions_["mode_select"].setChecked(True)

        a = self.actions_
        kids = levels.is_kids()
        cats = levels.categories()
        m = mb.addMenu(tr("menu_file"))
        for k in ("act_new", "act_open"):
            m.addAction(a[k])
        self.recent_menu = m.addMenu(tr("menu_recent"))
        self.recent_menu.aboutToShow.connect(self.fill_recent)
        m.addSeparator()
        for k in ("act_save", "act_save_as"):
            m.addAction(a[k])
        m.addSeparator()
        if not kids:   # elementare: niente cartiglio
            m.addAction(a["act_project"])
            m.addSeparator()
        m.addAction(a["act_print"])
        m.addAction(a["act_pdf"])
        if levels.level() == levels.SUPERIORE:   # formati aperti, solo per il superiore
            em = m.addMenu(tr("menu_export"))
            em.setToolTipsVisible(True)
            for k in ("act_export_dxf", "act_export_svg", "act_export_kicad"):
                em.addAction(a[k])
        m.addSeparator()
        m.addAction(a["act_exit"])

        m = mb.addMenu(tr("menu_edit"))
        edit_keys = ["act_undo", "act_redo", None, "act_cut", "act_copy", "act_paste", "act_delete",
                     None, "act_select_all", None, "act_rotate", "act_mirror"]
        edit_keys.append("act_properties")   # elementare: "Cambia etichetta…"
        for k in edit_keys:
            m.addSeparator() if k is None else m.addAction(a[k])

        m = mb.addMenu(tr("menu_view"))
        for k in ("act_zoom_in", "act_zoom_out", "act_zoom_fit", None, "act_grid", "act_snap"):
            m.addSeparator() if k is None else m.addAction(a[k])
        gm = m.addMenu(tr("menu_grid_step"))
        gg = QActionGroup(self)
        for g in (2.5, 5.0):
            ga = QAction(("%g mm" % g).replace(".", "," if i18n.language() == "it" else "."), self)
            ga.setCheckable(True)
            ga.setChecked(abs(st.grid - g) < 1e-6)
            ga.triggered.connect(lambda _=False, g=g: self.set_grid(g))
            gg.addAction(ga)
            gm.addAction(ga)

        m = mb.addMenu(tr("menu_draw"))
        self.draw_menu = m
        draw_keys = ("mode_select", "mode_wire") if kids else (
            "mode_select", "mode_wire", "mode_junction", None, "mode_text", "mode_line",
            "mode_rect", "mode_ellipse")
        for k in draw_keys:
            m.addSeparator() if k is None else m.addAction(a[k])
        m.addSeparator()
        sm = m.addMenu(tr("menu_symbols"))
        for cat, icon_entry, entries in cats:
            sub = sm.addMenu(symbol_icon(*icon_entry), tr(cat))
            self._fill_symbol_menu(sub, entries)

        if not kids:   # elementare: un solo foglio
            m = mb.addMenu(tr("menu_sheet"))
            for k in ("act_sheet_add", "act_sheet_setup", "act_sheet_delete", None,
                      "act_sheet_left", "act_sheet_right"):
                m.addSeparator() if k is None else m.addAction(a[k])

        m = mb.addMenu(tr("menu_sim"))
        for k in (("sim_start", "sim_stop") if kids else ("sim_start", "sim_pause", "sim_stop")):
            m.addAction(a[k])
        if levels.has_cloud():   # elementare e media: suoni (esplosione, cicalino)
            m.addSeparator()
            m.addAction(a["act_sound"])

        m = mb.addMenu(tr("menu_level"))
        self.level_menu = m
        lvg = QActionGroup(self)
        for lv in levels.AVAILABLE:
            la = QAction(levels.name(lv), self)
            la.setCheckable(True)
            la.setChecked(levels.level() == lv)
            la.triggered.connect(lambda _=False, lv=lv: self.choose_level(lv))
            lvg.addAction(la)
            m.addAction(la)

        m = mb.addMenu(tr("menu_lang"))
        lg = QActionGroup(self)
        for code, label in (("it", "Italiano"), ("en", "English")):
            la = QAction(label, self)
            la.setCheckable(True)
            la.setChecked(i18n.language() == code)
            la.triggered.connect(lambda _=False, c=code: self.set_language(c))
            lg.addAction(la)
            m.addAction(la)

        m = mb.addMenu(tr("menu_help"))
        m.addAction(a["act_help_keys"])
        m.addAction(a["act_about"])

        # barra principale
        tb = QToolBar(tr("tb_main"))
        tb.setObjectName("tb_main")
        tb.setMovable(False)
        if kids:
            tb_keys = ("act_new", "act_open", "act_save", None, "act_print", None,
                       "act_undo", "act_redo", None, "mode_select", "mode_wire", None,
                       "act_rotate", "act_delete", None, "act_zoom_in", "act_zoom_out",
                       "act_zoom_fit", None, "sim_start", "sim_stop")
            tb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        else:
            tb_keys = ("act_new", "act_open", "act_save", None, "act_print", "act_pdf", None,
                       "act_undo", "act_redo", None, "mode_select", "mode_wire", "mode_junction",
                       "mode_text", "mode_line", "mode_rect", "mode_ellipse", None, "act_rotate",
                       "act_mirror", "act_delete", "act_properties", None, "act_zoom_in",
                       "act_zoom_out", "act_zoom_fit", None, "act_grid", "act_snap", None,
                       "sim_start", "sim_pause", "sim_stop")
        if levels.has_cloud():
            # suoni ben visibili: un clic li spegne o li riaccende (SPEC §5)
            tb_keys = tb_keys + (None, "act_sound")
        for k in tb_keys:
            tb.addSeparator() if k is None else tb.addAction(a[k])
        self.addToolBar(Qt.TopToolBarArea, tb)
        self.toolbars.append(tb)
        self.addToolBarBreak()

        # barra a categorie (come l'originale: un pulsante per categoria)
        cb = QToolBar(tr("tb_categories"))
        cb.setObjectName("tb_categories")
        cb.setMovable(False)
        cb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        cb.setIconSize(cb.iconSize() * (2.0 if kids else 1.4))
        for cat, icon_entry, entries in cats:
            btn = QToolButton()
            btn.setText(tr(cat + "_short"))
            btn.setToolTip(tip_html(tr(cat), tr("tip_category")))
            btn.setIcon(symbol_icon(*icon_entry))
            btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            btn.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(btn)
            self._fill_symbol_menu(menu, entries)
            btn.setMenu(menu)
            cb.addWidget(btn)
        self.addToolBar(Qt.TopToolBarArea, cb)
        self.toolbars.append(cb)
        self.cat_toolbar = cb
        # elementare: un solo foglio, quindi niente schede
        self.tabs.setVisible(not kids)
        self.add_sheet_btn.setVisible(not kids)
        self.update_undo_actions()
        self.update_status()
        self.update_sim_ui()

    def _fill_symbol_menu(self, menu, entries):
        lang = i18n.language()
        menu.setStyleSheet("QMenu { icon-size: %dpx; }" % (48 if levels.is_kids() else 30))
        menu.setToolTipsVisible(True)
        for e in entries:
            if e is None:
                menu.addSeparator()
                continue
            sid, preset = e[0], e[1]
            if sid == "@junction":
                ac = menu.addAction(tool_icon("junction"), entry_name(e, lang))
                ac.setToolTip(tip_html(entry_name(e, lang), tr("tip_mode_junction")))
                ac.triggered.connect(lambda _=False: self.view.set_mode("place", "@junction"))
                continue
            ac = menu.addAction(symbol_icon(sid, preset), entry_name(e, lang))
            sym = LIB[sid]
            named = sym.prefix and sym.role != "none" and sym.show_name
            ac.setToolTip(tip_html(entry_name(e, lang), tr_tip("tip_sym_" + sid) or (
                tr("tip_symbol", prefix=sym.prefix) if named else tr("tip_place"))))
            ac.triggered.connect(lambda _=False, s=sid, p=dict(preset): self.start_place(s, p))

    def start_place(self, sid, preset):
        self.view.set_mode("place", (sid, preset))
        self.view.setFocus()

    def on_mode_changed(self, mode):
        key = {"select": "mode_select", "wire": "mode_wire", "text": "mode_text",
               "line": "mode_line", "rect": "mode_rect", "ellipse": "mode_ellipse"}.get(mode)
        if mode == "place" and self.view.place == "@junction":
            key = "mode_junction"
        for k in ("mode_select", "mode_wire", "mode_junction", "mode_text", "mode_line",
                  "mode_rect", "mode_ellipse"):
            a = self.actions_.get(k)
            if a:
                a.setChecked(k == key)

    def set_language(self, code):
        i18n.set_language(code)
        settings().language = code
        self.build_ui()
        if self.sim is not None:
            self.actions_["sim_pause"].setChecked(self.sim.paused)
        self.refresh_tabs()
        for s in self.project.sheets:
            s.update()
        self.view.hint.emit(tr("hint_" + self.view.mode))
        self.update_title()
        self.update_sim_ui()

    # ================================================================== livelli
    def choose_level(self, lv):
        """Cambio di livello dal menu: si passa a un progetto nuovo del nuovo livello."""
        if lv == levels.level() or self.sim is not None:
            self.build_ui()   # ripristina la spunta sul livello attivo
            return
        if not self.maybe_save():
            self.build_ui()
            return
        self.apply_level(lv)
        self.load_project(Project.new(lv))

    def apply_level(self, lv):
        self.stop_sim()
        levels.set_level(lv)
        settings().level = levels.level()
        self.view.set_mode("select")
        self.build_ui()
        self.refresh_tabs()
        for s in self.project.sheets:
            s.update()

    def update_status(self):
        st = settings()
        self.lbl_level.setText("  %s: %s  " % (tr("st_level"), levels.name()))
        self.lbl_level.setToolTip(tr("tip_level"))
        self.add_sheet_btn.setToolTip(tip_html(tr("act_sheet_add"), tr("tip_sheet_add")))
        g = ("%g" % st.grid).replace(".", "," if i18n.language() == "it" else ".")
        self.lbl_grid.setText("  %s: %s mm   %s: %s   " % (
            tr("st_grid"), g, tr("st_snap"), tr("on") if st.snap else tr("off")))

    def on_cursor(self, p):
        self.lbl_pos.setText("  X %.1f   Y %.1f mm  " % (p.x(), p.y()))

    def toggle_grid(self, on):
        settings().show_grid = on
        self.view.scene().update() if self.view.scene() else None

    def toggle_snap(self, on):
        settings().snap = on
        self.update_status()

    def set_grid(self, g):
        settings().grid = g
        self.update_status()
        if self.view.scene():
            self.view.scene().update()

    # ================================================================== fogli
    def current_sheet(self):
        return self.view.scene()

    def refresh_tabs(self):
        self.tabs.blockSignals(True)
        cur = self.tabs.currentIndex()
        while self.tabs.count():
            self.tabs.removeTab(0)
        for s in self.project.sheets:
            self.tabs.addTab(s.name)
        self.tabs.setCurrentIndex(max(0, min(cur, len(self.project.sheets) - 1)))
        self.tabs.blockSignals(False)

    def show_sheet(self, idx):
        idx = max(0, min(idx, len(self.project.sheets) - 1))
        sc = self.project.sheets[idx]
        if self.view.scene() is not sc:
            self.view.cancel_op()
            self.view.setScene(sc)
        self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(idx)
        self.tabs.blockSignals(False)
        self.update_free_wires()

    # ================================================================== fili scollegati
    def update_free_wires(self):
        """Mostra il pulsante Collega se nel foglio ci sono estremi di filo liberi."""
        from .editor import free_ends
        sc = self.view.scene()
        n = len(free_ends(sc)) if sc is not None and self.sim is None else 0
        if n:
            self.btn_connect.setText(tr("btn_connect", n=n))
            self.btn_connect.setToolTip(tip_html(tr("btn_connect_title"), tr("tip_btn_connect")))
            self.btn_connect.adjustSize()
            self.btn_connect.show()
            self.btn_connect.raise_()
        else:
            self.btn_connect.hide()

    def connect_free_wires(self, sheets=None):
        """Collega gli estremi liberi all'oggetto più vicino; ritorna quanti ne restano."""
        from .editor import connect_all
        sheets = sheets or [self.view.scene()]
        done = left = 0
        for sc in sheets:
            d, l = connect_all(sc)
            done, left = done + d, left + l
        if done:
            self.commit()
        self.view.viewport().update()
        if left:
            self.statusBar().showMessage(tr("msg_connect_left", n=done, left=left), 8000)
        else:
            self.statusBar().showMessage(tr("msg_connect_ok", n=done), 5000)
        self.update_free_wires()
        return left

    def on_tab_changed(self, idx):
        if 0 <= idx < len(self.project.sheets):
            self.show_sheet(idx)

    def on_tab_moved(self, a, b):
        sh = self.project.sheets.pop(a)
        self.project.sheets.insert(b, sh)
        for s in self.project.sheets:
            s.update()
        self.commit()

    def tab_menu(self, pos):
        idx = self.tabs.tabAt(pos)
        if idx >= 0:
            self.show_sheet(idx)
        m = QMenu(self)
        for k in ("act_sheet_add", "act_sheet_setup", "act_sheet_delete", "act_sheet_left",
                  "act_sheet_right"):
            m.addAction(self.actions_[k])
        m.exec(self.tabs.mapToGlobal(pos))

    def add_sheet(self):
        n = len(self.project.sheets) + 1
        cur = self.current_sheet()
        sc = SheetScene(self.project, tr("sheet_default", n=n), cur.fmt if cur else "A4",
                        cur.orient if cur else "L")
        self.project.sheets.append(sc)
        for s in self.project.sheets:
            s.update()
        self.refresh_tabs()
        self.show_sheet(len(self.project.sheets) - 1)
        self.view.zoom_fit()
        self.commit()

    def sheet_setup(self):
        sc = self.current_sheet()
        dlg = SheetDialog(sc, self)
        if dlg.exec():
            name, fmt, orient = dlg.values()
            sc.name = name or sc.name
            sc.fmt, sc.orient = fmt, orient
            sc.apply_format()
            self.refresh_tabs()
            self.commit()

    def delete_sheet(self):
        if len(self.project.sheets) <= 1:
            QMessageBox.information(self, APP_NAME, tr("msg_last_sheet"))
            return
        sc = self.current_sheet()
        if sc.by_uid and QMessageBox.question(self, APP_NAME, tr("msg_delete_sheet", name=sc.name)) \
                != QMessageBox.Yes:
            return
        idx = self.project.sheets.index(sc)
        self.project.sheets.remove(sc)
        for s in self.project.sheets:
            s.update()
        self.refresh_tabs()
        self.show_sheet(min(idx, len(self.project.sheets) - 1))
        self.commit()

    def move_sheet(self, d):
        sc = self.current_sheet()
        sh = self.project.sheets
        i = sh.index(sc)
        j = i + d
        if 0 <= j < len(sh):
            sh[i], sh[j] = sh[j], sh[i]
            for s in sh:
                s.update()
            self.refresh_tabs()
            self.show_sheet(j)
            self.commit()

    # ================================================================== storia (annulla/ripeti)
    def snapshot(self):
        return json.dumps(self.project.to_dict(), sort_keys=True, ensure_ascii=False)

    def commit(self):
        s = self.snapshot()
        if self.hist_idx >= 0 and self.history[self.hist_idx] == s:
            self.update_title()
            return
        self.history = self.history[:self.hist_idx + 1]
        self.history.append(s)
        if len(self.history) > MAX_HISTORY:
            self.history.pop(0)
        self.hist_idx = len(self.history) - 1
        self.update_undo_actions()
        self.update_title()
        for s in self.project.sheets:
            s.invalidate_conn()
        if self.view.scene():
            self.view.scene().update()
        self.update_free_wires()

    def restore(self, state):
        cur_idx = self.project.sheets.index(self.current_sheet()) if self.current_sheet() in \
            self.project.sheets else 0
        path = self.project.path
        last = self.project.last_master
        tf = self.view.transform()
        center = self.view.mapToScene(self.view.viewport().rect().center())
        pr = Project.from_dict(json.loads(state))
        pr.path = path
        pr.last_master = last
        self.project = pr
        self.view.setScene(None)
        self.refresh_tabs()
        self.show_sheet(min(cur_idx, len(pr.sheets) - 1))
        self.view.setTransform(tf)
        self.view.centerOn(center)
        self.update_undo_actions()
        self.update_title()

    def undo(self):
        if self.view.wire_pts:
            self.view.cancel_op()
            return
        if self.hist_idx > 0:
            self.hist_idx -= 1
            self.restore(self.history[self.hist_idx])

    def redo(self):
        if self.hist_idx < len(self.history) - 1:
            self.hist_idx += 1
            self.restore(self.history[self.hist_idx])

    def update_undo_actions(self):
        a = getattr(self, "actions_", {})
        if "act_undo" in a:
            a["act_undo"].setEnabled(self.hist_idx > 0)
            a["act_redo"].setEnabled(self.hist_idx < len(self.history) - 1)

    def is_modified(self):
        return self.hist_idx >= 0 and self.history[self.hist_idx] != self.saved_state

    def update_title(self):
        name = os.path.basename(self.project.path) if self.project.path else tr("untitled")
        self.setWindowTitle("%s%s - %s" % (name, "*" if self.is_modified() else "", APP_NAME))

    # ================================================================== file
    def load_project(self, pr, reset_history=True):
        self.project = pr
        self.view.setScene(None)
        self.refresh_tabs()
        self.show_sheet(0)
        if reset_history:
            s = self.snapshot()
            self.history = [s]
            self.hist_idx = 0
            self.saved_state = s
        self.update_undo_actions()
        self.update_title()
        self.view.zoom_fit()

    def maybe_save(self):
        if not self.is_modified():
            return True
        r = QMessageBox.question(self, APP_NAME, tr("msg_save_changes"),
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.file_save()
        return r == QMessageBox.Discard

    def file_new(self):
        if self.maybe_save():
            self.load_project(Project.new())

    def file_open(self, path=None):
        if not self.maybe_save():
            return
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, tr("act_open"), self._dir(),
                                                  tr("file_filter"))
        if path:
            self.open_path(path)

    def open_path(self, path, ask_level=True):
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if d.get("format") != Project.FORMAT:
                raise ValueError("format")
            lv = Project.file_level(d)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
            QMessageBox.warning(self, APP_NAME, tr("msg_open_error", path=path, err=str(ex)))
            settings().remove_recent(path)
            return False
        if lv != levels.level():
            # progetto di un altro livello: si apre solo passando a quel livello (SPEC §5.1)
            if ask_level and QMessageBox.question(
                    self, APP_NAME, tr("msg_level_file", lvl=levels.name(lv))) != QMessageBox.Yes:
                return False
            self.apply_level(lv)
        try:
            pr = Project.from_dict(d)
        except (ValueError, KeyError, TypeError) as ex:
            QMessageBox.warning(self, APP_NAME, tr("msg_open_error", path=path, err=str(ex)))
            return False
        pr.path = path
        self.load_project(pr)
        settings().add_recent(path)
        return True

    def _dir(self):
        if self.project.path:
            return os.path.dirname(self.project.path)
        r = settings().recent
        return os.path.dirname(r[0]) if r else os.path.expanduser("~/Documents")

    def file_save(self):
        if not self.project.path:
            return self.file_save_as()
        return self.write_file(self.project.path)

    def file_save_as(self):
        start = self.project.path or os.path.join(self._dir(), tr("untitled") + FILE_EXT)
        path, _ = QFileDialog.getSaveFileName(self, tr("act_save_as"), start, tr("file_filter"))
        if not path:
            return False
        if not path.lower().endswith(FILE_EXT):
            path += FILE_EXT
        return self.write_file(path)

    def write_file(self, path):
        try:
            data = self.project.to_dict()
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, path)
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, tr("msg_save_error", path=path, err=str(ex)))
            return False
        self.project.path = path
        self.saved_state = self.history[self.hist_idx] if self.hist_idx >= 0 else None
        settings().add_recent(path)
        self.update_title()
        self.statusBar().showMessage(tr("msg_saved", path=path), 4000)
        return True

    def fill_recent(self):
        m = self.recent_menu
        m.clear()
        rec = settings().recent
        if not rec:
            a = m.addAction(tr("none"))
            a.setEnabled(False)
            return
        for p in rec:
            m.addAction(p, lambda p=p: self.file_open(p))

    def project_props(self):
        dlg = ProjectDialog(self.project.info, self)
        if dlg.exec():
            self.project.info.update(dlg.values())
            for s in self.project.sheets:
                s.update()
            self.commit()

    def file_pdf(self):
        base = os.path.splitext(self.project.path)[0] if self.project.path else \
            os.path.join(self._dir(), tr("untitled"))
        path, _ = QFileDialog.getSaveFileName(self, tr("act_pdf"), base + ".pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        if export_pdf(self.project.sheets, path, self.project.info.get("title", "")):
            self.statusBar().showMessage(tr("msg_pdf_ok", path=path), 5000)
        else:
            QMessageBox.warning(self, APP_NAME, tr("msg_pdf_error", path=path))

    EXPORTS = {"dxf": (".dxf", "DXF (*.dxf)", "export_dxf"),
               "svg": (".svg", "SVG (*.svg)", "export_svg"),
               "kicad": (".kicad_sch", "KiCad (*.kicad_sch)", "export_kicad")}

    def file_export(self, fmt):
        """Esporta tutti i fogli in DXF, SVG o schema KiCad (un file per foglio)."""
        from . import export
        ext, flt, fn = self.EXPORTS[fmt]
        base = os.path.splitext(self.project.path)[0] if self.project.path else \
            os.path.join(self._dir(), tr("untitled"))
        path, _ = QFileDialog.getSaveFileName(self, tr("act_export_" + fmt), base + ext, flt)
        if not path:
            return []
        if not path.lower().endswith(ext):
            path += ext
        try:
            files = getattr(export, fn)(self.project.sheets, path)
        except Exception as e:      # disco pieno, cartella protetta…
            QMessageBox.warning(self, APP_NAME, tr("msg_export_error", path=path, err=str(e)))
            return []
        self.statusBar().showMessage(tr("msg_export_ok", n=len(files),
                                        path=os.path.dirname(files[0])), 8000)
        return files

    def file_print(self):
        pr = QPrinter(QPrinter.HighResolution)
        dlg = QPrintDialog(pr, self)
        dlg.setOption(QPrintDialog.PrintPageRange, False)
        if dlg.exec() != QPrintDialog.Accepted:
            return
        if not render_sheets(pr, self.project.sheets, exact=False):
            QMessageBox.warning(self, APP_NAME, tr("msg_print_error"))

    def closeEvent(self, e):
        self.stop_sim()
        if self.maybe_save():
            e.accept()
        else:
            e.ignore()

    # ================================================================== modifica
    def edit_selected(self):
        sel = self.current_sheet().selectedItems()
        if len(sel) == 1:
            if isinstance(sel[0], ComponentItem):
                self.edit_component(sel[0])
            elif isinstance(sel[0], TextItem):
                self.edit_text(sel[0])

    def edit_component(self, comp):
        if levels.is_kids():   # elementare: solo l'etichetta, niente finestra delle proprietà
            self.edit_label(comp)
            return
        dlg = ComponentDialog(comp, self.project, self)
        if dlg.exec():
            dlg.apply()
            self.project.note_master(comp)
            sc = comp.scene()
            sc.refresh_wires_for([comp.uid])
            sc.invalidate_conn()
            merge_junctions(sc)
            self.commit()

    def edit_label(self, comp):
        """Elementare: etichetta libera mostrata vicino al disegno (vuota = nome automatico)."""
        dlg = QInputDialog(self)
        dlg.setWindowTitle(tr("dlg_label_title"))
        dlg.setLabelText(tr("dlg_label_prompt", name=comp.name))
        dlg.setTextValue(comp.props.get("label", ""))
        f = dlg.font()
        f.setPointSizeF(f.pointSizeF() * 1.4)
        dlg.setFont(f)
        dlg.resize(420, dlg.sizeHint().height())
        le = dlg.findChild(QLineEdit)
        if le is not None:
            le.setMaxLength(LABEL_MAX)
        if not dlg.exec():
            return
        self.set_label(comp, dlg.textValue())

    def set_label(self, comp, text):
        text = " ".join(text.split())[:LABEL_MAX]
        if text == comp.props.get("label", ""):
            return
        if text:
            comp.props["label"] = text
        else:
            comp.props.pop("label", None)
        comp.geometry_changed()
        self.commit()

    def toggle_sound(self, on):
        settings().sound = bool(on)
        sounds.set_enabled(on)

    def update_sounds(self):
        """Elementare: cicalino acceso finché un cicalino è alimentato (e non c'è cortocircuito)."""
        sim = self.sim
        on = (sim is not None and levels.has_cloud() and not sim.short and any(
            sim.loads_on.get(c.uid, {}).get("on") for c in sim.comps
            if c.sym.id in ("k_buzzer", "m_buzzer")))
        sounds.set_buzzer(on)
        # campanello: "din" quando arriva la corrente, "don" quando manca
        if sim is None or sim.short:
            return
        for c in sim.comps:
            if c.sym.id != "m_chime":
                continue
            now = bool(sim.loads_on.get(c.uid, {}).get("on"))
            if now != self.chime_on.get(c.uid, False):
                sounds.chime("din" if now else "don")
                self.chime_on[c.uid] = now

    def insert_text(self, pos):
        dlg = TextDialog(parent=self)
        if dlg.exec():
            text, size, bold = dlg.values()
            if text.strip():
                it = TextItem(text, size, bold=bold)
                it.setPos(pos)
                self.current_sheet().add(it)
                self.commit()
        self.view.set_mode("select")

    def edit_text(self, it):
        dlg = TextDialog(it.text, it.size, it.bold, self)
        if dlg.exec():
            text, size, bold = dlg.values()
            if text.strip():
                it.set_text(text, size, bold)
                self.commit()

    def select_all(self):
        self.view.set_mode("select")
        for it in self.current_sheet().by_uid.values():
            it.setSelected(True)

    def copy(self):
        sc = self.current_sheet()
        sel = sc.selectedItems()
        if not sel:
            return
        uids = {i.uid for i in sel}
        data = []
        for it in sel:
            d = it.to_dict()
            if d["type"] == "wire":
                for k in ("a", "b"):
                    if d[k] and d[k][1] not in uids:
                        d[k] = None
            data.append(d)
        self.clipboard = data
        self.paste_count = 0

    def cut(self):
        self.copy()
        self.view.delete_selection()

    def paste(self):
        if not self.clipboard:
            return
        sc = self.current_sheet()
        self.view.set_mode("select")
        self.paste_count += 1
        off = 10.0 * self.paste_count
        mapping = {d["uid"]: new_uid() for d in self.clipboard}
        order = {"comp": 0, "junc": 1, "wire": 2, "text": 3, "shape": 4}
        sc.clearSelection()
        new_items = []
        for d in sorted(self.clipboard, key=lambda d: order[d["type"]]):
            d = json.loads(json.dumps(d))
            d["uid"] = mapping[d["uid"]]
            if "pos" in d:
                d["pos"] = [d["pos"][0] + off, d["pos"][1] + off]
            if d["type"] == "wire":
                d["pts"] = [[x + off, y + off] for x, y in d["pts"]]
                for k in ("a", "b"):
                    if d[k]:
                        d[k][1] = mapping[d[k][1]]
            it = item_from_dict(d)
            if isinstance(it, ComponentItem) and it.sym.role in ("standalone", "master"):
                it.name = self.project.next_name(it.sym.prefix) if it.sym.prefix else it.name
            sc.add(it)
            new_items.append(it)
        for it in new_items:
            if isinstance(it, WireItem):
                sc.refresh_wire(it)
            it.setSelected(True)
        sc.invalidate_conn()
        self.commit()

    # ================================================================== simulazione
    EDIT_OK_IN_SIM = {"act_zoom_in", "act_zoom_out", "act_zoom_fit", "act_help_keys",
                      "act_about", "act_exit", "sim_start", "sim_pause", "sim_stop", "act_grid",
                      "act_sound"}

    def update_sim_ui(self):
        on = self.sim is not None
        self.update_free_wires()
        for k, a in self.actions_.items():
            if k not in self.EDIT_OK_IN_SIM:
                a.setEnabled(not on)
        self.actions_["sim_start"].setEnabled(not on)
        self.actions_["sim_pause"].setEnabled(on)
        self.actions_["sim_stop"].setEnabled(on)
        if not on:
            self.actions_["sim_pause"].blockSignals(True)
            self.actions_["sim_pause"].setChecked(False)
            self.actions_["sim_pause"].blockSignals(False)
            self.update_undo_actions()
        self.cat_toolbar.setEnabled(not on)
        self.draw_menu.menuAction().setEnabled(not on)
        self.level_menu.menuAction().setEnabled(not on)
        self.tabs.setMovable(not on)
        self.add_sheet_btn.setEnabled(not on)
        if on:
            paused = self.sim.paused
            if self.short_cloud is not None:
                text, bg = getattr(self.sim, "short_label", None) or tr("sim_short_label"), \
                    "#c62828"
            else:
                text, bg = (tr("sim_paused"), "#f5a623") if paused else (tr("sim_running"),
                                                                         "#2e7d32")
            self.lbl_sim.setText(text)
            self.lbl_sim.setStyleSheet(
                "QLabel { color: white; padding: 1px 8px; font-weight: bold; background: %s; }"
                % bg)
            self.lbl_sim.show()
        else:
            self.lbl_sim.hide()

    def goto_item(self, sheet, item):
        if sheet in self.project.sheets:
            self.show_sheet(self.project.sheets.index(sheet))
            sheet.clearSelection()
            item.setSelected(True)
            self.view.centerOn(item.sceneBoundingRect().center())

    def start_sim(self):
        if self.sim is not None:
            return
        self.view.set_mode("select")
        probs = check_project(self.project, tr)
        if probs:
            dlg = CheckDialog(probs, self.goto_item, self,
                              on_connect=lambda: self.connect_free_wires(self.project.sheets))
            ok = dlg.exec()
            if ok and dlg.connected:
                # fili collegati: se non resta nessun problema si parte, altrimenti si mostra
                probs = check_project(self.project, tr)
                if probs:
                    ok = CheckDialog(probs, self.goto_item, self).exec()
            for s in self.project.sheets:
                s.clearSelection()
            if not ok:
                return
        RenderFlags.simulating = True
        if levels.has_cloud():
            sounds.preload()
        self.chime_on = {}
        self.sim = (DCSimulator if levels.is_media(self.project.level) else Simulator)(self.project)
        self.sim.start()
        self.view.set_mode("sim")
        self.update_sim_ui()
        self.sim_last = time.monotonic()
        self.sim_timer.start()
        for s in self.project.sheets:
            s.update()
        self.check_short()

    def stop_sim(self):
        if self.sim is None:
            return
        self.sim_timer.stop()
        self.sim.stop()
        self.sim = None
        sounds.stop_all()
        self.chime_on = {}
        if self.short_cloud is not None:
            if self.short_cloud.scene() is not None:
                self.short_cloud.scene().removeItem(self.short_cloud)
            self.short_cloud = None
        RenderFlags.simulating = False
        RenderFlags.anim_t = 0.0
        self.view.sim_keys.clear()
        self.view.set_mode("select")
        self.update_sim_ui()
        for s in self.project.sheets:
            s.update()

    def pause_sim(self, on):
        if self.sim is None:
            return
        self.sim.paused = bool(on)
        self.sim_last = time.monotonic()
        self.update_sim_ui()

    def sim_tick(self):
        if self.sim is None:
            return
        now = time.monotonic()
        dt, self.sim_last = now - self.sim_last, now
        self.sim.tick(dt)
        self.check_short()

    def sim_press(self, comp, local):
        if self.sim is not None and self.sim.press(comp, local):
            self.check_short()

    def sim_release(self):
        if self.sim is not None:
            self.sim.release()
            self.check_short()

    def sim_key(self, key, down):
        if self.sim is None:
            return False
        if down:
            r = self.sim.key_press(key)
        else:
            self.sim.key_release(key)
            r = True
        self.check_short()
        return r

    def check_short(self):
        self.update_sounds()
        sim = self.sim
        if sim is None or not sim.short or self.short_cloud is not None:
            return
        self.sim_timer.stop()
        # mostra il foglio con il percorso del cortocircuito
        for i, s in enumerate(self.project.sheets):
            if any(w.uid in sim.short_wires for w in s.wires()):
                self.show_sheet(i)
                break
        for s in self.project.sheets:
            s.update()
        if levels.has_cloud():
            # elementare: botto e nuvoletta sopra la batteria; la prova resta ferma fino a Stop
            sounds.explosion()
            self.show_short_cloud(sim)
            return
        QApplication.processEvents()
        QMessageBox.critical(self, APP_NAME, tr("sim_short", pots=sim.short))
        self.stop_sim()

    def show_short_cloud(self, sim):
        comp = None
        for ref in sim.short_refs:
            comp = sim.by_uid.get(ref[1])
            if comp is not None:
                break
        sc = comp.scene() if comp is not None else self.current_sheet()
        if comp is not None:
            r = comp.body_rect_scene()
            anchor = QPointF(r.center().x(), r.top() - 3)
        else:
            anchor = sc.paper_rect().center()
        cloud = ShortCloudItem(getattr(sim, "cloud_text", None) or tr("short_cloud"))
        # resta dentro il foglio
        paper = sc.paper_rect()
        x = min(max(anchor.x(), paper.left() + 34), paper.right() - 34)
        y = max(anchor.y(), paper.top() + 36)
        cloud.setPos(QPointF(x, y))
        sc.addItem(cloud)
        self.short_cloud = cloud
        if sc in self.project.sheets:
            self.show_sheet(self.project.sheets.index(sc))
        self.view.ensureVisible(cloud.sceneBoundingRect(), 20, 20)
        self.view.hint.emit(getattr(sim, "short_hint", None) or tr("hint_short"))
        self.update_sim_ui()

    # ================================================================== guida
    def about(self):
        QMessageBox.about(self, APP_NAME, about_text())

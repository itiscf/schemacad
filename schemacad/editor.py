"""Vista di disegno: strumenti, griglia, snap a oggetto, fili, spostamenti."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QKeySequence, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QGraphicsView, QMenu

from . import levels
from .i18n import tr
from .items import ComponentItem, JunctionItem, ShapeItem, TextItem, WireItem, paint_symbol
from .render import GHOST, SEL, RenderFlags
from .settings import settings
from .symbols import LIB

EPS = 1e-6
SNAP_PX = 11  # raggio di aggancio in pixel


class Snap:
    __slots__ = ("pt", "kind", "ref", "wire", "end", "seg", "item")

    def __init__(self, pt, kind, ref=None, wire=None, end=None, seg=None, item=None):
        self.pt = QPointF(pt)
        self.kind = kind      # grid, free, term, junc, wend, wseg
        self.ref = ref
        self.wire = wire
        self.end = end
        self.seg = seg
        self.item = item

    @property
    def is_object(self):
        return self.kind in ("term", "junc", "wend", "wseg")


def same(a, b):
    return abs(a.x() - b.x()) < 1e-4 and abs(a.y() - b.y()) < 1e-4


def simplify(pts):
    """Toglie punti duplicati e punti intermedi allineati."""
    out = []
    for q in pts:
        if out and same(out[-1], q):
            continue
        out.append(QPointF(q))
    i = 1
    while i < len(out) - 1:
        a, b, c = out[i - 1], out[i], out[i + 1]
        if (abs(a.x() - b.x()) < 1e-4 and abs(b.x() - c.x()) < 1e-4) or \
                (abs(a.y() - b.y()) < 1e-4 and abs(b.y() - c.y()) < 1e-4):
            out.pop(i)
        else:
            i += 1
    return out


def seg_project(p, a, b):
    """Proiezione di p sul segmento ab: (punto, distanza)."""
    dx, dy = b.x() - a.x(), b.y() - a.y()
    L2 = dx * dx + dy * dy
    if L2 < EPS:
        return QPointF(a), math.hypot(p.x() - a.x(), p.y() - a.y())
    t = ((p.x() - a.x()) * dx + (p.y() - a.y()) * dy) / L2
    t = max(0.0, min(1.0, t))
    q = QPointF(a.x() + t * dx, a.y() + t * dy)
    return q, math.hypot(p.x() - q.x(), p.y() - q.y())


class EditorView(QGraphicsView):
    cursorMoved = Signal(QPointF)
    modeChanged = Signal(str)
    hint = Signal(str)

    def __init__(self, main):
        super().__init__()
        self.main = main
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing |
                            QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setMouseTracking(True)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setRubberBandSelectionMode(Qt.IntersectsItemShape)
        self.setFocusPolicy(Qt.StrongFocus)
        self.mode = "select"
        self.place = None          # (sym_id, preset) o "@junction"
        self.g_rot = 0
        self.g_mirror = False
        self.cursor_pt = QPointF()
        self.hover = None          # Snap corrente
        self.wire_pts = None
        self.wire_start = None
        self.shape_start = None
        self.drag = None
        self.pan = None
        self.sim_keys = {}
        self.scale(3.2, 3.2)

    # ------------------------------------------------------------------ utilità
    @property
    def sheet(self):
        return self.scene()

    def px(self, n):
        return n / max(self.transform().m11(), 1e-3)

    def grid_snap(self, p, force=False):
        st = settings()
        alt = QApplication.keyboardModifiers() & Qt.AltModifier
        if (st.snap and not alt) or force:
            g = st.grid
            return QPointF(round(p.x() / g) * g, round(p.y() / g) * g)
        return QPointF(p)

    def find_snap(self, p, objects=True, exclude=None, grid=True):
        """Cerca l'oggetto più vicino a cui agganciarsi (snap a oggetto)."""
        sc = self.sheet
        if objects and sc is not None:
            r = self.px(SNAP_PX)
            area = QRectF(p.x() - r, p.y() - r, 2 * r, 2 * r)
            best = None

            def cand(prio, d, s):
                nonlocal best
                if d <= r and (best is None or (prio, d) < (best[0], best[1])):
                    best = (prio, d, s)

            for it in sc.items(area, Qt.IntersectsItemBoundingRect):
                if exclude is not None and it in exclude:
                    continue
                if isinstance(it, ComponentItem):
                    for t, tp in it.terminals():
                        d = math.hypot(tp.x() - p.x(), tp.y() - p.y())
                        cand(0, d, Snap(tp, "term", ("c", it.uid, t.id), item=it))
                elif isinstance(it, JunctionItem):
                    jp = it.pos()
                    cand(1, math.hypot(jp.x() - p.x(), jp.y() - p.y()),
                         Snap(jp, "junc", ("j", it.uid), item=it))
                elif isinstance(it, WireItem):
                    for end, ref in ((0, it.a), (1, it.b)):
                        q = it.pts[0] if end == 0 else it.pts[-1]
                        if ref is None:
                            cand(2, math.hypot(q.x() - p.x(), q.y() - p.y()),
                                 Snap(q, "wend", wire=it, end=end))
                    for i, (a, b) in enumerate(it.segments()):
                        q, d = seg_project(p, a, b)
                        if d > r:
                            continue
                        q = self._grid_on_segment(q, a, b)
                        cand(3, d, Snap(q, "wseg", wire=it, seg=i))
            if best:
                return best[2]
        if not grid:
            return Snap(p, "free")
        g = self.grid_snap(p)
        return Snap(g, "grid" if not same(g, p) or settings().snap else "free")

    def _grid_on_segment(self, q, a, b):
        g = self.grid_snap(q)
        if abs(a.y() - b.y()) < 1e-4:
            x = min(max(g.x(), min(a.x(), b.x())), max(a.x(), b.x()))
            return QPointF(x, a.y())
        if abs(a.x() - b.x()) < 1e-4:
            y = min(max(g.y(), min(a.y(), b.y())), max(a.y(), b.y()))
            return QPointF(a.x(), y)
        return q

    def snap_orient(self, s):
        if s is None:
            return None
        if s.kind == "term" and s.item is not None:
            c = s.item.body_rect_scene().center()
            d = s.pt - c
            return "v" if abs(d.y()) >= abs(d.x()) else "h"
        if s.kind == "wseg" and s.wire is not None:
            a, b = s.wire.pts[s.seg], s.wire.pts[s.seg + 1]
            return "v" if abs(a.y() - b.y()) < 1e-4 else "h"
        return None

    def route(self, a, b, start_orient, end_orient=None):
        if abs(a.x() - b.x()) < 1e-4 or abs(a.y() - b.y()) < 1e-4:
            return [QPointF(a), QPointF(b)]
        so = start_orient or "v"
        if end_orient == so:
            g = settings().grid
            if so == "v":
                my = round(((a.y() + b.y()) / 2) / g) * g
                if abs(my - a.y()) < 1e-4 or abs(my - b.y()) < 1e-4:
                    return [QPointF(a), QPointF(a.x(), b.y()), QPointF(b)]
                return [QPointF(a), QPointF(a.x(), my), QPointF(b.x(), my), QPointF(b)]
            mx = round(((a.x() + b.x()) / 2) / g) * g
            if abs(mx - a.x()) < 1e-4 or abs(mx - b.x()) < 1e-4:
                return [QPointF(a), QPointF(b.x(), a.y()), QPointF(b)]
            return [QPointF(a), QPointF(mx, a.y()), QPointF(mx, b.y()), QPointF(b)]
        if so == "v":
            return [QPointF(a), QPointF(a.x(), b.y()), QPointF(b)]
        return [QPointF(a), QPointF(b.x(), a.y()), QPointF(b)]

    def _current_orient(self):
        pts = self.wire_pts
        if len(pts) >= 2:
            a, b = pts[-2], pts[-1]
            return "h" if abs(a.x() - b.x()) < 1e-4 else "v"
        return self.snap_orient(self.wire_start)

    def preview_route(self):
        if not self.wire_pts or self.hover is None:
            return []
        last = self.wire_pts[-1]
        end_or = self.snap_orient(self.hover) if self.hover.is_object else None
        return self.wire_pts[:-1] + self.route(last, self.hover.pt, self._current_orient(), end_or)

    # ------------------------------------------------------------------ modalità
    def set_mode(self, mode, place=None):
        self.cancel_op()
        self.mode = mode
        self.place = place
        if mode != "place":
            self.g_rot, self.g_mirror = 0, False
        cur = {"select": Qt.ArrowCursor, "wire": Qt.CrossCursor}.get(mode, Qt.CrossCursor)
        self.viewport().setCursor(cur)
        self.modeChanged.emit(mode)
        self.hint.emit(tr("hint_" + mode))
        self.viewport().update()

    def cancel_op(self):
        self.wire_pts = None
        self.wire_start = None
        self.shape_start = None
        self.drag = None
        self.viewport().update()

    # ------------------------------------------------------------------ eventi
    def wheelEvent(self, e):
        d = e.angleDelta().y()
        if not d:
            return
        f = 1.15 ** (d / 120.0)
        s = self.transform().m11() * f
        if 0.4 < s < 60:
            self.scale(f, f)
        self.viewport().update()

    def zoom(self, f):
        s = self.transform().m11() * f
        if 0.4 < s < 60:
            self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
            self.scale(f, f)
            self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

    def zoom_fit(self):
        if self.sheet is not None:
            self.fitInView(self.sheet.paper_rect().adjusted(-8, -8, 8, 8), Qt.KeepAspectRatio)

    def _scene_pt(self, e):
        return self.mapToScene(e.position().toPoint())

    def mousePressEvent(self, e):
        self.setFocus()
        sp = self._scene_pt(e)
        if e.button() == Qt.MiddleButton:
            self.pan = e.position()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        if self.sheet is None:
            return
        if self.mode == "sim":
            if e.button() == Qt.LeftButton:
                self.sim_press(e, sp)
            return
        if e.button() == Qt.RightButton:
            if self.mode == "wire" and self.wire_pts:
                if len(self.wire_pts) >= 2:
                    self.finish_wire(None)
                else:
                    self.cancel_op()
                return
            if self.mode != "select":
                self.set_mode("select")
                return
            return super().mousePressEvent(e)
        if e.button() != Qt.LeftButton:
            return
        m = self.mode
        if m == "select":
            self.press_select(e, sp)
        elif m == "wire":
            self.press_wire(sp)
        elif m == "place":
            self.press_place(sp)
        elif m == "text":
            self.main.insert_text(self.grid_snap(sp))
        elif m in ("line", "rect", "ellipse"):
            self.shape_start = self.find_snap(sp).pt

    def mouseMoveEvent(self, e):
        sp = self._scene_pt(e)
        self.cursor_pt = sp
        self.cursorMoved.emit(sp)
        if self.pan is not None:
            d = e.position() - self.pan
            self.pan = e.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(d.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(d.y()))
            return
        if self.sheet is None:
            return
        m = self.mode
        if m == "sim":
            it = self.item_at(e)
            sim = self.main.sim
            hand = isinstance(it, ComponentItem) and sim is not None and sim.is_operable(it)
            self.viewport().setCursor(Qt.PointingHandCursor if hand else Qt.ArrowCursor)
            return
        if m == "select":
            if self.drag:
                self.move_drag(sp)
                return
            super().mouseMoveEvent(e)
            return
        if m == "wire":
            excl = None
            self.hover = self.find_snap(sp, exclude=excl)
        elif m == "place" and self.place == "@junction":
            self.hover = self.find_snap(sp)
        elif m in ("line", "rect", "ellipse", "text"):
            self.hover = self.find_snap(sp)
        else:
            self.hover = Snap(self.grid_snap(sp), "grid")
        self.viewport().update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MiddleButton:
            self.pan = None
            self.set_cursor_for_mode()
            return
        if self.sheet is None:
            return
        if self.mode == "sim":
            if e.button() == Qt.LeftButton and self.main.sim is not None:
                self.main.sim_release()
            return
        if self.mode == "select":
            if self.drag and e.button() == Qt.LeftButton:
                self.end_drag()
                return
            super().mouseReleaseEvent(e)
            self.setDragMode(QGraphicsView.NoDrag)
            return
        if self.mode in ("line", "rect", "ellipse") and self.shape_start is not None:
            end = self.find_snap(self._scene_pt(e)).pt
            if self.mode == "line" and QApplication.keyboardModifiers() & Qt.ShiftModifier:
                end = self._ortho(self.shape_start, end)
            if not same(end, self.shape_start):
                it = ShapeItem(self.mode, end - self.shape_start)
                it.setPos(self.shape_start)
                self.sheet.add(it)
                self.main.commit()
            self.shape_start = None
            self.viewport().update()

    def mouseDoubleClickEvent(self, e):
        if self.mode == "sim":
            if e.button() == Qt.LeftButton:
                self.sim_press(e, self._scene_pt(e))
            return
        if self.mode == "wire":
            if self.wire_pts and len(self.wire_pts) >= 2:
                self.finish_wire(None)
            return
        if self.mode != "select" or e.button() != Qt.LeftButton:
            return
        it = self.item_at(e)
        if isinstance(it, ComponentItem):
            self.main.edit_component(it)
        elif isinstance(it, TextItem):
            self.main.edit_text(it)
        elif isinstance(it, WireItem):
            self.straighten_wire(it)

    def set_cursor_for_mode(self):
        self.viewport().setCursor(Qt.ArrowCursor if self.mode == "select" else Qt.CrossCursor)

    def keyPressEvent(self, e):
        k = e.key()
        if self.mode == "sim":
            if not e.isAutoRepeat() and k not in (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt,
                                                  Qt.Key_Meta):
                ks = QKeySequence(e.keyCombination()).toString()
                if self.main.sim_key(ks, True):
                    self.sim_keys[k] = ks
            e.accept()
            return
        if k == Qt.Key_Escape:
            if self.mode == "wire" and self.wire_pts:
                self.cancel_op()
            elif self.drag:
                self.cancel_op()
            elif self.mode != "select":
                self.set_mode("select")
            else:
                self.sheet.clearSelection()
            return
        if k == Qt.Key_Alt:
            e.accept()
            return
        if k in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down) and self.mode == "select":
            g = settings().grid
            d = {Qt.Key_Left: QPointF(-g, 0), Qt.Key_Right: QPointF(g, 0),
                 Qt.Key_Up: QPointF(0, -g), Qt.Key_Down: QPointF(0, g)}[k]
            if self.sheet.selectedItems():
                self.apply_move(d)
                self.main.commit()
            return
        if k in (Qt.Key_Return, Qt.Key_Enter) and self.mode == "wire" and self.wire_pts:
            if len(self.wire_pts) >= 2:
                self.finish_wire(None)
            return
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if self.mode == "sim":
            if not e.isAutoRepeat() and e.key() in self.sim_keys:
                self.main.sim_key(self.sim_keys.pop(e.key()), False)
            e.accept()
            return
        if e.key() == Qt.Key_Alt:
            e.accept()
            return
        super().keyReleaseEvent(e)

    def sim_press(self, e, sp):
        it = self.item_at(e)
        sim = self.main.sim
        if not isinstance(it, ComponentItem) or sim is None or not sim.is_operable(it):
            return
        local = it.T().inverted()[0].map(it.mapFromScene(sp))
        self.main.sim_press(it, local)

    def contextMenuEvent(self, e):
        if self.mode != "select" or self.sheet is None:
            return
        it = self.item_at(e)
        menu = QMenu(self)
        if it is not None:
            if not it.isSelected():
                self.sheet.clearSelection()
                it.setSelected(True)
            if isinstance(it, ComponentItem):   # elementare: "Cambia etichetta…"
                menu.addAction(tr("act_properties"), lambda: self.main.edit_component(it))
            if isinstance(it, TextItem):
                menu.addAction(tr("act_edit_text"), lambda: self.main.edit_text(it))
            if isinstance(it, WireItem):
                menu.addAction(tr("act_straighten"), lambda: self.straighten_wire(it))
            menu.addSeparator()
            menu.addAction(tr("act_rotate"), self.rotate_selection)
            menu.addAction(tr("act_mirror"), self.mirror_selection)
            menu.addSeparator()
            menu.addAction(tr("act_copy"), self.main.copy)
            menu.addAction(tr("act_cut"), self.main.cut)
            menu.addAction(tr("act_delete"), self.delete_selection)
        else:
            menu.addAction(tr("act_paste"), self.main.paste)
            menu.addAction(tr("act_select_all"), self.main.select_all)
            menu.addSeparator()
            menu.addAction(tr("act_zoom_fit"), self.zoom_fit)
        menu.exec(e.globalPos())

    def item_at(self, e):
        pos = e.pos() if hasattr(e, "pos") and not hasattr(e, "position") else e.position().toPoint()
        for it in self.items(pos):
            if it.flags() & it.GraphicsItemFlag.ItemIsSelectable:
                return it
        return None

    # ------------------------------------------------------------------ selezione / spostamento
    def press_select(self, e, sp):
        it = self.item_at(e)
        ctrl = e.modifiers() & Qt.ControlModifier
        if it is None:
            if not ctrl:
                self.sheet.clearSelection()
            self.setDragMode(QGraphicsView.RubberBandDrag)
            super().mousePressEvent(e)
            return
        if ctrl:
            it.setSelected(not it.isSelected())
            return
        if not it.isSelected():
            self.sheet.clearSelection()
            it.setSelected(True)
        origin = self.grid_snap(sp)
        self.drag = {"origin": origin, "last": QPointF(0, 0), "moved": False, "kind": "move"}
        sel = self.sheet.selectedItems()
        if isinstance(it, WireItem) and len(sel) == 1:
            self._start_segment_drag(it, sp)

    def _start_segment_drag(self, w, sp):
        best, idx = None, 0
        for i, (a, b) in enumerate(w.segments()):
            _, d = seg_project(sp, a, b)
            if best is None or d < best:
                best, idx = d, i
        pts = [QPointF(q) for q in w.pts]
        if idx == 0 and w.a is not None:
            pts.insert(0, QPointF(pts[0]))
            idx += 1
        if idx == len(pts) - 2 and w.b is not None:
            pts.append(QPointF(pts[-1]))
        self.drag.update(kind="seg", wire=w, seg=idx, orig=pts)

    def move_drag(self, sp):
        cur = self.grid_snap(sp)
        delta = cur - self.drag["origin"]
        if self.drag["kind"] == "seg":
            w, i, orig = self.drag["wire"], self.drag["seg"], self.drag["orig"]
            pts = [QPointF(q) for q in orig]
            a, b = orig[i], orig[i + 1]
            if abs(a.y() - b.y()) < 1e-4:
                pts[i] = QPointF(a.x(), a.y() + delta.y())
                pts[i + 1] = QPointF(b.x(), b.y() + delta.y())
            elif abs(a.x() - b.x()) < 1e-4:
                pts[i] = QPointF(a.x() + delta.x(), a.y())
                pts[i + 1] = QPointF(b.x() + delta.x(), b.y())
            else:
                pts[i] = a + delta
                pts[i + 1] = b + delta
            w.set_points(pts)
            self.drag["moved"] = not same(delta, QPointF())
            return
        step = delta - self.drag["last"]
        if same(step, QPointF()):
            return
        self.drag["last"] = delta
        self.drag["moved"] = True
        self.apply_move(step)

    def apply_move(self, step):
        sc = self.sheet
        sel = sc.selectedItems()
        moved = set()
        wires = []
        for it in sel:
            if isinstance(it, WireItem):
                wires.append(it)
            else:
                it.setPos(it.pos() + step)
                moved.add(it.uid)
        for w in wires:
            w.set_points([q + step for q in w.pts])
            sc.refresh_wire(w)
        for w in sc.wires_on(moved):
            if w not in wires:
                sc.refresh_wire(w)
        sc.invalidate_conn()

    def end_drag(self):
        d = self.drag
        self.drag = None
        if d and d["moved"]:
            if d["kind"] == "seg":
                w = d["wire"]
                w.set_points(simplify(w.pts))
            self.main.commit()

    def straighten_wire(self, w):
        """Ricostruisce il percorso ortogonale di un filo tra i suoi estremi."""
        a, b = w.pts[0], w.pts[-1]
        sa = self._snap_for_ref(w.a, a)
        sb = self._snap_for_ref(w.b, b)
        pts = self.route(a, b, self.snap_orient(sa), self.snap_orient(sb))
        w.set_points(simplify(pts))
        self.main.commit()

    def _snap_for_ref(self, ref, p):
        if ref and ref[0] == "c":
            it = self.sheet.by_uid.get(ref[1])
            return Snap(p, "term", ref, item=it)
        return None

    def selected_components(self):
        return [i for i in self.sheet.selectedItems() if isinstance(i, ComponentItem)]

    def rotate_selection(self):
        if self.mode == "place":
            self.g_rot = (self.g_rot + 1) % 4
            self.viewport().update()
            return
        comps = self.selected_components()
        for c in comps:
            c.rot = (c.rot + 1) % 4
            c.geometry_changed()
        if comps:
            self.sheet.refresh_wires_for([c.uid for c in comps])
            self.main.commit()

    def mirror_selection(self):
        if self.mode == "place":
            self.g_mirror = not self.g_mirror
            self.viewport().update()
            return
        comps = self.selected_components()
        for c in comps:
            c.mirror = not c.mirror
            c.geometry_changed()
        if comps:
            self.sheet.refresh_wires_for([c.uid for c in comps])
            self.main.commit()

    def delete_selection(self):
        sc = self.sheet
        sel = sc.selectedItems()
        if not sel:
            return
        uids = [i.uid for i in sel]
        for it in sel:
            sc.remove(it)
        for w in sc.wires_on(uids):
            sc.refresh_wire(w)
        merge_junctions(sc)
        self.main.commit()

    # ------------------------------------------------------------------ fili
    def press_wire(self, sp):
        s = self.find_snap(sp)
        self.hover = s
        if self.wire_pts is None:
            self.wire_start = s
            self.wire_pts = [QPointF(s.pt)]
            self.hint.emit(tr("hint_wire_drawing"))
            return
        if s.is_object and not same(s.pt, self.wire_pts[0]) or \
                (s.is_object and len(self.wire_pts) > 1):
            self.finish_wire(s)
            return
        if same(s.pt, self.wire_pts[-1]):
            return
        r = self.route(self.wire_pts[-1], s.pt, self._current_orient())
        self.wire_pts = simplify(self.wire_pts + r[1:])
        self.viewport().update()

    def finish_wire(self, end):
        sc = self.sheet
        pts = list(self.wire_pts)
        if end is not None:
            end_or = self.snap_orient(end)
            pts = pts[:-1] + self.route(pts[-1], end.pt, self._current_orient(), end_or)
        pts = simplify(pts)
        start = self.wire_start
        self.wire_pts = None
        self.wire_start = None
        if len(pts) < 2:
            self.viewport().update()
            return
        a = self.resolve(start)
        b = None
        if end is not None:
            # dopo un'eventuale divisione del filo di partenza ricalcola l'aggancio finale
            end2 = self.find_snap(end.pt, grid=False)
            if end2.is_object and same(end2.pt, end.pt):
                b = self.resolve(end2)
        if a is not None and b is not None and a == b:
            self.viewport().update()
            return
        sc.add(WireItem(pts, a, b))
        sc.invalidate_conn()
        merge_junctions(sc)
        self.main.commit()
        self.hint.emit(tr("hint_wire"))
        self.viewport().update()

    def resolve(self, s):
        """Trasforma un aggancio in riferimento di collegamento (creando nodi se serve)."""
        if s is None or not s.is_object:
            return None
        sc = self.sheet
        if s.kind in ("term", "junc"):
            return s.ref
        if s.kind == "wend":
            w = s.wire
            j = JunctionItem()
            j.setPos(s.pt)
            sc.add(j)
            w.set_ref(s.end, ("j", j.uid))
            sc.invalidate_conn()
            return ("j", j.uid)
        if s.kind == "wseg":
            return split_wire(sc, s.wire, s.seg, s.pt)
        return None

    # ------------------------------------------------------------------ posizionamento
    def press_place(self, sp):
        sc = self.sheet
        if self.place == "@junction":
            s = self.find_snap(sp)
            if s.kind == "wseg":
                ref = split_wire(sc, s.wire, s.seg, s.pt)
                j = sc.by_uid.get(ref[1]) if ref and ref[0] == "j" else None
                if j is not None:
                    j.manual = True
            elif s.kind == "wend":
                ref = self.resolve(s)
                j = sc.by_uid.get(ref[1])
                j.manual = True
            elif s.kind in ("term", "junc"):
                return
            else:
                j = JunctionItem(manual=True)
                j.setPos(s.pt)
                sc.add(j)
            sc.invalidate_conn()
            self.main.commit()
            return
        sid, preset = self.place
        sym = LIB[sid]
        c = ComponentItem(sid, preset, "", rot=self.g_rot, mirror=self.g_mirror)
        c.name = self.main.project.default_name(sym)
        c.setPos(self.grid_snap(sp, force=True) if settings().snap else sp)
        sc.add(c)
        self.main.project.note_master(c)
        sc.clearSelection()
        self.main.commit()

    # ------------------------------------------------------------------ primo piano
    def _ortho(self, a, b):
        d = b - a
        return QPointF(b.x(), a.y()) if abs(d.x()) >= abs(d.y()) else QPointF(a.x(), b.y())

    def drawForeground(self, p, rect):
        m = self.mode
        if m == "place" and self.hover is not None and self.place != "@junction":
            sid, preset = self.place
            sym = LIB[sid]
            p.save()
            p.translate(self.hover.pt)
            props = sym.default_props()
            props.update(preset)
            paint_symbol(p, sym, props, "", self.g_rot, self.g_mirror, None, GHOST,
                         show_labels=False)
            p.restore()
        if m == "wire" and self.wire_pts:
            pts = self.preview_route()
            if len(pts) >= 2:
                pen = QPen(SEL, self.px(1.6))
                pen.setStyle(Qt.DashLine)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                path = QPainterPath(pts[0])
                for q in pts[1:]:
                    path.lineTo(q)
                p.drawPath(path)
        if m in ("line", "rect", "ellipse") and self.shape_start is not None and self.hover:
            end = self.hover.pt
            if m == "line" and QApplication.keyboardModifiers() & Qt.ShiftModifier:
                end = self._ortho(self.shape_start, end)
            pen = QPen(SEL, self.px(1.4), Qt.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            r = QRectF(self.shape_start, end).normalized()
            if m == "line":
                p.drawLine(self.shape_start, end)
            elif m == "rect":
                p.drawRect(r)
            else:
                p.drawEllipse(r)
        if m in ("wire", "line", "rect", "ellipse", "text") or \
                (m == "place" and self.place == "@junction"):
            self._draw_snap_marker(p)
        if m != "sim" and self.sheet is not None and not RenderFlags.printing:
            self._draw_free_markers(p)

    def _draw_free_markers(self, p):
        """Marker rosso con "!" sugli estremi di filo non collegati."""
        ends = free_ends(self.sheet)
        if self.mode == "wire" and self.wire_pts:
            return   # filo in costruzione: il marker comparirebbe sul punto di partenza
        for w, end, q in ends:
            r = self.px(9)
            p.setPen(QPen(QColor(255, 255, 255), self.px(1.5)))
            p.setBrush(QBrush(QColor(211, 47, 47, 225)))
            p.drawEllipse(q, r, r)
            p.setPen(QPen(QColor(255, 255, 255), self.px(2.6), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(q.x(), q.y() - r * 0.55), QPointF(q.x(), q.y() + r * 0.1))
            p.drawPoint(QPointF(q.x(), q.y() + r * 0.5))

    def _draw_snap_marker(self, p):
        s = self.hover
        if s is None:
            return
        k = self.px(6)
        c = s.pt
        if s.kind == "term":
            p.setPen(QPen(QColor(0, 160, 60), self.px(2)))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(c.x() - k, c.y() - k, 2 * k, 2 * k))
        elif s.kind in ("junc", "wend"):
            p.setPen(QPen(QColor(0, 160, 60), self.px(2)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(c, k, k)
        elif s.kind == "wseg":
            p.setPen(QPen(QColor(230, 120, 0), self.px(2)))
            p.setBrush(Qt.NoBrush)
            p.drawPolygon([QPointF(c.x(), c.y() - k), QPointF(c.x() + k, c.y() + k * 0.8),
                           QPointF(c.x() - k, c.y() + k * 0.8)])
        else:
            p.setPen(QPen(QColor(90, 90, 90), self.px(1)))
            p.drawLine(QPointF(c.x() - k, c.y()), QPointF(c.x() + k, c.y()))
            p.drawLine(QPointF(c.x(), c.y() - k), QPointF(c.x(), c.y() + k))


# ---------------------------------------------------------------------------
# Operazioni sui fili
# ---------------------------------------------------------------------------

AUTO_RADIUS = 15.0    # mm: distanza massima per il collegamento automatico


def free_ends(sc):
    """Estremi di filo non collegati: lista di (filo, estremo 0/1, punto)."""
    out = []
    for w in sc.wires():
        for end, ref in ((0, w.a), (1, w.b)):
            if ref is None and w.pts:
                out.append((w, end, QPointF(w.pts[0] if end == 0 else w.pts[-1])))
    return out


def _target_for(sc, w, end, p):
    """Oggetto più vicino a cui collegare l'estremo libero (morsetti liberi per primi)."""
    best = None

    def cand(prio, d, kind, q, **kw):
        nonlocal best
        if d <= AUTO_RADIUS and (best is None or (prio, d) < (best[0], best[1])):
            best = (prio, d, kind, QPointF(q), kw)

    other = w.b if end == 0 else w.a
    for c in sc.components():
        free = sc.free_terminals(c)
        for t, tp in c.terminals():
            if other == ("c", c.uid, t.id):
                continue          # non richiudere il filo sullo stesso morsetto
            d = math.hypot(tp.x() - p.x(), tp.y() - p.y())
            cand(0 if t.id in free else 2, d, "term", tp, ref=("c", c.uid, t.id))
    for j in sc.junctions():
        if other == ("j", j.uid):
            continue
        jp = j.pos()
        cand(1, math.hypot(jp.x() - p.x(), jp.y() - p.y()), "junc", jp, ref=("j", j.uid))
    for o in sc.wires():
        if o is w:
            continue
        for e2, ref in ((0, o.a), (1, o.b)):
            q = o.pts[0] if e2 == 0 else o.pts[-1]
            if ref is None:
                cand(1, math.hypot(q.x() - p.x(), q.y() - p.y()), "wend", q, wire=o, end=e2)
        for i, (a, b) in enumerate(o.segments()):
            q, d = seg_project(p, a, b)
            cand(3, d, "wseg", q, wire=o, seg=i)
    return best


def auto_connect(sc, w, end):
    """Collega l'estremo libero `end` del filo w all'oggetto più vicino, allungando il filo
    con tratti orizzontali e verticali. True se collegato."""
    p = QPointF(w.pts[0] if end == 0 else w.pts[-1])
    best = _target_for(sc, w, end, p)
    if best is None:
        return False
    _, _, kind, q, kw = best
    if kind == "term" or kind == "junc":
        ref = kw["ref"]
    elif kind == "wend":
        j = JunctionItem()
        j.setPos(q)
        sc.add(j)
        kw["wire"].set_ref(kw["end"], ("j", j.uid))
        ref = ("j", j.uid)
    else:
        ref = split_wire(sc, kw["wire"], kw["seg"], q)
    q = sc.anchor_pos(ref) or q
    # tratto di collegamento: dritto se allineato, altrimenti a L
    if same(p, q):
        ext = []
    elif abs(p.x() - q.x()) < 1e-4 or abs(p.y() - q.y()) < 1e-4:
        ext = [q]
    else:
        prev = w.pts[1] if end == 0 else w.pts[-2]
        horizontal = abs(prev.y() - p.y()) < 1e-4 if len(w.pts) > 1 else True
        corner = QPointF(q.x(), p.y()) if horizontal else QPointF(p.x(), q.y())
        ext = [corner, q]
    pts = list(w.pts)
    if end == 0:
        pts = list(reversed(ext)) + pts
    else:
        pts = pts + ext
    w.set_points(simplify(pts))
    w.set_ref(end, ref)
    sc.invalidate_conn()
    return True


def connect_all(sc):
    """Collega tutti gli estremi liberi del foglio; ritorna (collegati, rimasti)."""
    done = 0
    for w, end, p in free_ends(sc):
        if w.scene() is sc and w.ref(end) is None and auto_connect(sc, w, end):
            done += 1
    merge_junctions(sc)
    sc.invalidate_conn()
    return done, len(free_ends(sc))


def split_wire(sc, w, i, p):
    """Divide il filo w nel punto p del segmento i e restituisce il riferimento del nodo."""
    pts = w.pts
    # punto coincidente con un estremo
    if same(p, pts[0]) or same(p, pts[-1]):
        end = 0 if same(p, pts[0]) else 1
        ref = w.ref(end)
        if ref is not None:
            return ref
        j = JunctionItem()
        j.setPos(p)
        sc.add(j)
        w.set_ref(end, ("j", j.uid))
        sc.invalidate_conn()
        return ("j", j.uid)
    # punto coincidente con un vertice interno
    k = None
    for idx in range(1, len(pts) - 1):
        if same(p, pts[idx]):
            k = idx
    if k is not None:
        first, second = pts[:k + 1], pts[k:]
    else:
        first = pts[:i + 1] + [QPointF(p)]
        second = [QPointF(p)] + pts[i + 1:]
    j = JunctionItem()
    j.setPos(p)
    sc.add(j)
    old_b = w.b
    w.set_points(simplify(first))
    w.b = ("j", j.uid)
    w2 = WireItem(simplify(second), ("j", j.uid), old_b)
    sc.add(w2)
    sc.invalidate_conn()
    return ("j", j.uid)


def merge_junctions(sc):
    """Pulisce i nodi automatici: 0 fili → eliminato; 1 filo → estremo libero;
    2 fili → i due fili vengono uniti in uno solo."""
    changed = True
    while changed:
        changed = False
        sc.invalidate_conn()
        for j in list(sc.junctions()):
            if j.manual:
                continue
            ws = [(w, e) for w in sc.wires() for e, r in ((0, w.a), (1, w.b))
                  if r and r[0] == "j" and r[1] == j.uid]
            if len(ws) == 0:
                sc.remove(j)
                changed = True
            elif len(ws) == 1:
                w, e = ws[0]
                w.set_ref(e, None)
                sc.remove(j)
                changed = True
            elif len(ws) == 2 and ws[0][0] is not ws[1][0]:
                (w1, e1), (w2, e2) = ws
                p1 = list(w1.pts) if e1 == 1 else list(reversed(w1.pts))
                r1 = w1.a if e1 == 1 else w1.b
                p2 = list(w2.pts) if e2 == 0 else list(reversed(w2.pts))
                r2 = w2.b if e2 == 0 else w2.a
                w1.set_points(simplify(p1 + p2[1:]))
                w1.a, w1.b = r1, r2
                sc.remove(w2)
                sc.remove(j)
                changed = True
            if changed:
                break
    sc.invalidate_conn()
    for w in sc.wires():
        w.update()
    for j in sc.junctions():
        j.update()

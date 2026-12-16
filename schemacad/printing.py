"""Stampa ed esportazione PDF in scala 1:1."""
from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QPageLayout, QPageSize, QPainter
from PySide6.QtPrintSupport import QPrinter

from .render import RenderFlags

SIZES = {"A4": QPageSize.A4, "A3": QPageSize.A3}


def page_layout(sheet):
    orient = QPageLayout.Landscape if sheet.orient == "L" else QPageLayout.Portrait
    return QPageLayout(QPageSize(SIZES.get(sheet.fmt, QPageSize.A4)), orient,
                       QMarginsF(0, 0, 0, 0), QPageLayout.Millimeter)


def render_sheets(printer, sheets, exact=True):
    """Disegna i fogli sulla stampante. Restituisce False se la stampa non si avvia."""
    if not sheets:
        return False
    printer.setFullPage(True)
    printer.setPageLayout(page_layout(sheets[0]))
    painter = QPainter()
    if not painter.begin(printer):
        return False
    RenderFlags.printing = True
    selected = []
    try:
        for i, sh in enumerate(sheets):
            if i:
                printer.setPageLayout(page_layout(sh))
                printer.newPage()
            for it in sh.selectedItems():
                selected.append(it)
            # area: pagina intera (PDF, scala 1:1) o area stampabile (stampante)
            if exact:
                target = QRectF(painter.viewport())
            else:
                target = QRectF(printer.pageLayout().paintRectPixels(printer.resolution()))
                target.moveTo(0, 0)
            sh.render(painter, target, sh.paper_rect(), Qt.KeepAspectRatio)
    finally:
        RenderFlags.printing = False
        painter.end()
    return True


def export_pdf(sheets, path, title=""):
    pr = QPrinter(QPrinter.HighResolution)
    pr.setOutputFormat(QPrinter.PdfFormat)
    pr.setOutputFileName(path)
    pr.setDocName(title or "SchemaCAD")
    pr.setCreator("SchemaCAD e Simulazione")
    pr.setResolution(600)
    return render_sheets(pr, sheets, exact=True)

"""Splash screen con i crediti all'avvio e con il saluto alla chiusura del programma."""
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap)
from PySide6.QtWidgets import QApplication, QSplashScreen

from .i18n import tr
from .settings import APP_AUTHOR, APP_NAME, APP_VERSION

W, H = 680, 400
SPLASH_SECONDS = 3.0
GOODBYE_SECONDS = 2.5
# simboli in fila sulla striscia bianca: uno per livello e qualcuno in più
STRIP = [("k_battery", {}), ("k_bulb", {}), ("m_led", {}), ("m_dev", {}), ("m_chime", {}),
         ("coil", {}), ("motor3", {})]


def splash_pixmap(goodbye=False):
    from .icons import app_icon, symbol_icon
    pix = QPixmap(W, H)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    # sfondo arrotondato con sfumatura blu
    bg = QLinearGradient(0, 0, W, H)
    bg.setColorAt(0.0, QColor("#0d47a1"))
    bg.setColorAt(1.0, QColor("#1e88e5"))
    path = QPainterPath()
    path.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 18, 18)
    p.fillPath(path, bg)
    # icona e titolo
    p.drawPixmap(32, 30, app_icon().pixmap(96, 96))
    f = QFont("Segoe UI", 24, QFont.Bold)
    p.setFont(f)
    p.setPen(Qt.white)
    p.drawText(QRectF(148, 34, W - 170, 44), Qt.AlignLeft | Qt.AlignVCenter, APP_NAME)
    f = QFont("Segoe UI", 12)
    p.setFont(f)
    p.setPen(QColor("#bbdefb"))
    p.drawText(QRectF(150, 80, W - 170, 26), Qt.AlignLeft | Qt.AlignVCenter,
               tr("splash_version", version=APP_VERSION))
    p.drawText(QRectF(150, 104, W - 170, 26), Qt.AlignLeft | Qt.AlignVCenter,
               tr("splash_subtitle"))
    # striscia con i simboli
    strip = QRectF(32, 148, W - 64, 92)
    sp = QPainterPath()
    sp.addRoundedRect(strip, 12, 12)
    p.fillPath(sp, QColor(255, 255, 255, 235))
    n = len(STRIP)
    step = strip.width() / n
    for i, (sid, preset) in enumerate(STRIP):
        ic = symbol_icon(sid, preset, 72).pixmap(72, 72)
        p.drawPixmap(int(strip.left() + i * step + (step - 72) / 2), int(strip.top() + 10), ic)
    p.setPen(Qt.white)
    y = 258
    if goodbye:
        # saluto e ringraziamento
        f = QFont("Segoe UI", 17, QFont.Bold)
        p.setFont(f)
        p.drawText(QRectF(36, y - 4, W - 72, 34), Qt.AlignHCenter | Qt.AlignVCenter,
                   tr("goodbye_title"))
        f = QFont("Segoe UI", 12)
        p.setFont(f)
        p.drawText(QRectF(36, y + 32, W - 72, 26), Qt.AlignHCenter | Qt.AlignVCenter,
                   tr("goodbye_text"))
        y += 62
    else:
        # crediti
        f = QFont("Segoe UI", 12)
        for i, line in enumerate((tr("splash_author", author=APP_AUTHOR),
                                  tr("splash_generated"))):
            f.setBold(i == 0)
            p.setFont(f)
            p.drawText(QRectF(36, y, W - 72, 26), Qt.AlignLeft | Qt.AlignVCenter, line)
            y += 28
    f = QFont("Segoe UI", 9)
    p.setFont(f)
    p.setPen(QColor("#bbdefb"))
    if goodbye:
        p.drawText(QRectF(36, H - 34, W - 72, 20), Qt.AlignLeft | Qt.AlignVCenter,
                   "%s  ·  %s" % (APP_NAME, tr("splash_author", author=APP_AUTHOR)))
    p.drawText(QRectF(36, H - 34, W - 72, 20), Qt.AlignRight | Qt.AlignVCenter,
               tr("goodbye_click" if goodbye else "splash_click"))
    p.setPen(QPen(QColor(255, 255, 255, 90), 1))
    p.drawLine(QPointF(36, y + 6), QPointF(W - 36, y + 6))
    p.end()
    return pix


def show_goodbye(app=None, seconds=GOODBYE_SECONDS):
    """Saluto alla chiusura del programma (un clic lo chiude prima)."""
    return show_splash(app, seconds, goodbye=True)


def show_splash(app=None, seconds=SPLASH_SECONDS, goodbye=False):
    """Mostra lo splash per `seconds` secondi (un clic lo chiude prima)."""
    app = app or QApplication.instance()
    sp = QSplashScreen(splash_pixmap(goodbye), Qt.WindowStaysOnTopHint)
    sp.setAttribute(Qt.WA_TranslucentBackground)
    sp.show()
    end = time.monotonic() + seconds
    while time.monotonic() < end and sp.isVisible():
        app.processEvents()
        time.sleep(0.02)
    sp.close()
    return sp

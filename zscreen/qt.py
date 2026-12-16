"""Couche Qt unique : PyQt6 si présent, sinon PyQt5 (Debian, Raspberry Pi OS, Ubuntu)."""
try:
    from PyQt6.QtCore import (QObject, QThread, QTimer, QUrl, Qt, pyqtProperty as Property,
                              pyqtSignal as Signal, pyqtSlot as Slot)
    from PyQt6.QtGui import QFontDatabase, QGuiApplication, QImage
    from PyQt6.QtQuick import QQuickView
    QT = 6
except ImportError:
    from PyQt5.QtCore import (QObject, QThread, QTimer, QUrl, Qt, pyqtProperty as Property,
                              pyqtSignal as Signal, pyqtSlot as Slot)
    from PyQt5.QtGui import QFontDatabase, QGuiApplication, QImage
    from PyQt5.QtQuick import QQuickView
    QT = 5

if QT == 6:
    ALPHA8 = QImage.Format.Format_Alpha8
    ARGB32 = QImage.Format.Format_ARGB32
    BLANK_CURSOR = Qt.CursorShape.BlankCursor
    SIZE_ROOT = QQuickView.ResizeMode.SizeRootObjectToView
    VIEW_ERROR = QQuickView.Status.Error
else:
    ALPHA8 = QImage.Format_Alpha8
    ARGB32 = QImage.Format_ARGB32
    BLANK_CURSOR = Qt.BlankCursor
    SIZE_ROOT = QQuickView.SizeRootObjectToView
    VIEW_ERROR = QQuickView.Error

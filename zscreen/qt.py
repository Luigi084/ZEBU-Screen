"""Couche Qt unique : PyQt6 si présent, sinon PyQt5 (Debian, Raspberry Pi OS, Ubuntu)."""
try:
    from PyQt6.QtCore import (QBuffer, QByteArray, QIODevice, QObject, QPointF, QRectF, QSize, QThread, QTimer, QUrl, Qt,
                              pyqtProperty as Property,
                              pyqtSignal as Signal, pyqtSlot as Slot)
    from PyQt6.QtGui import (QColor, QFontDatabase, QGuiApplication, QImage, QImageReader, QPainter, QPainterPath,
                             QPen, QTransform)
    from PyQt6.QtQml import qmlRegisterType as qml_register
    from PyQt6.QtQuick import QQuickPaintedItem, QQuickView
    QT = 6
except ImportError:
    from PyQt5.QtCore import (QBuffer, QByteArray, QIODevice, QObject, QPointF, QRectF, QSize, QThread, QTimer, QUrl, Qt,
                              pyqtProperty as Property,
                              pyqtSignal as Signal, pyqtSlot as Slot)
    from PyQt5.QtGui import (QColor, QFontDatabase, QGuiApplication, QImage, QImageReader, QPainter, QPainterPath,
                             QPen, QTransform)
    from PyQt5.QtQml import qmlRegisterType as qml_register
    from PyQt5.QtQuick import QQuickPaintedItem, QQuickView
    QT = 5

if QT == 6:
    READ_ONLY = QIODevice.OpenModeFlag.ReadOnly
    SMOOTH = QPainter.RenderHint.SmoothPixmapTransform
    ANTIALIAS = QPainter.RenderHint.Antialiasing
    NO_PEN = Qt.PenStyle.NoPen
    NO_BRUSH = Qt.BrushStyle.NoBrush
    ROUND_CAP = Qt.PenCapStyle.RoundCap
    STRETCH = Qt.AspectRatioMode.IgnoreAspectRatio
    SMOOTH_SCALE = Qt.TransformationMode.SmoothTransformation
    ALPHA8 = QImage.Format.Format_Alpha8
    ARGB32 = QImage.Format.Format_ARGB32
    BLANK_CURSOR = Qt.CursorShape.BlankCursor
    SIZE_ROOT = QQuickView.ResizeMode.SizeRootObjectToView
    VIEW_ERROR = QQuickView.Status.Error
else:
    READ_ONLY = QIODevice.ReadOnly
    SMOOTH = QPainter.SmoothPixmapTransform
    ANTIALIAS = QPainter.Antialiasing
    NO_PEN = Qt.NoPen
    NO_BRUSH = Qt.NoBrush
    ROUND_CAP = Qt.RoundCap
    STRETCH = Qt.IgnoreAspectRatio
    SMOOTH_SCALE = Qt.SmoothTransformation
    ALPHA8 = QImage.Format_Alpha8
    ARGB32 = QImage.Format_ARGB32
    BLANK_CURSOR = Qt.BlankCursor
    SIZE_ROOT = QQuickView.SizeRootObjectToView
    VIEW_ERROR = QQuickView.Error

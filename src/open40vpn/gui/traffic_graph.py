# SPDX-License-Identifier: GPL-3.0-or-later
"""Small read-only bandwidth chart without additional Qt dependencies."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from open40vpn.vpn.traffic_history import WINDOW_SECONDS, format_bytes


class TrafficGraph(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("connectionTrafficGraph")
        self.setAccessibleName("Last 60 seconds of received and transmitted tunnel traffic")
        self.setMinimumHeight(145)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._samples: tuple[tuple[float, float, float], ...] = ()
        self._now = 0.0

    def set_samples(self, samples, now: float) -> None:
        self._samples = tuple(samples)
        self._now = now
        self.update()

    def paintEvent(self, event):  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        plot = QRectF(10, 24, max(1, self.width() - 20), max(1, self.height() - 52))
        painter.setPen(self.palette().mid().color())
        painter.drawRect(plot)
        for index in (1, 2, 3):
            y = plot.top() + plot.height() * index / 4
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        maximum = max((max(row[1:]) for row in self._samples), default=0.0)
        scale = max(1024.0, maximum * 1.1)
        painter.setPen(self.palette().text().color())
        painter.drawText(10, 17, f"Peak scale: {format_bytes(scale)}/s")
        painter.drawText(
            QRectF(10, plot.bottom() + 3, plot.width(), 22),
            Qt.AlignmentFlag.AlignLeft,
            "−60 s",
        )
        painter.drawText(
            QRectF(10, plot.bottom() + 3, plot.width(), 22),
            Qt.AlignmentFlag.AlignRight,
            "Now",
        )
        if not self._samples:
            painter.drawText(plot, Qt.AlignmentFlag.AlignCenter, "Waiting for traffic samples")
        colors = (QColor("#169e94"), QColor("#df8529"))
        for channel, color in enumerate(colors, start=1):
            painter.setPen(QPen(color, 2))
            previous = None
            previous_time = None
            for sample in self._samples:
                x = plot.right() - (self._now - sample[0]) * plot.width() / WINDOW_SECONDS
                y = plot.bottom() - sample[channel] * plot.height() / scale
                point = QPointF(x, y)
                if previous is not None and sample[0] - previous_time <= 7:
                    painter.drawLine(previous, point)
                else:
                    painter.drawPoint(point)
                previous, previous_time = point, sample[0]
        painter.end()

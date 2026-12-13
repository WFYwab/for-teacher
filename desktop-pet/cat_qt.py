# -*- coding: utf-8 -*-
"""
桌面小猫 · PyQt5 真悬浮窗
- 无边框 + 分层透明 + 置顶，猫真正浮在 Windows 桌面所有窗口之上
- 鼠标可拖拽、双击摸摸
"""
import sys
import random
from PyQt5.QtWidgets import QApplication, QWidget, QLabel
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QPropertyAnimation
from PyQt5.QtGui import QPainter, QColor, QPixmap, QBrush, QPen


CAT_W, CAT_H = 140, 140


def draw_cat(breed: str) -> QPixmap:
    """用 QPainter 画一只猫，返回带透明背景的 QPixmap"""
    pm = QPixmap(CAT_W, CAT_H)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # 身体配色
    body = {"tuxedo": QColor(42, 42, 42),
            "siamese": QColor(232, 224, 208),
            "orange": QColor(245, 166, 35),
            "british": QColor(138, 155, 176)}[breed]
    dark = QColor(58, 48, 40)

    # ===== 尾巴 =====
    p.setBrush(QBrush(dark if breed == "siamese" else body))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRect(108, 55, 10, 34), 5, 5)

    # ===== 身体 =====
    p.setBrush(QBrush(body))
    p.drawRoundedRect(QRect(35, 70, 70, 55), 30, 25)
    # 奶牛猫白肚皮
    if breed == "tuxedo":
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawRoundedRect(QRect(48, 95, 44, 30), 15, 15)

    # ===== 腿 =====
    p.setBrush(QBrush(dark if breed == "siamese" else body))
    for lx in (40, 58, 78, 96):
        p.drawRoundedRect(QRect(lx, 112, 11, 18), 5, 5)

    # ===== 头 =====
    p.setBrush(QBrush(body))
    p.drawEllipse(QRect(47, 18, 46, 42))
    # 暹罗猫重点色脸
    if breed == "siamese":
        p.setBrush(QBrush(dark))
        p.drawEllipse(QRect(56, 30, 30, 22))

    # ===== 耳朵 =====
    p.setBrush(QBrush(dark if breed == "siamese" else body))
    from PyQt5.QtGui import QPolygon
    p.drawPolygon(QPolygon([QPoint(50, 24), QPoint(46, 8), QPoint(62, 18)]))
    p.drawPolygon(QPolygon([QPoint(90, 24), QPoint(94, 8), QPoint(78, 18)]))

    # ===== 眼睛 =====
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.drawEllipse(QRect(56, 34, 9, 9))
    p.drawEllipse(QRect(78, 34, 9, 9))
    p.setBrush(QBrush(QColor(30, 30, 30)))
    p.drawEllipse(QRect(59, 37, 5, 5))
    p.drawEllipse(QRect(81, 37, 5, 5))

    # ===== 鼻子 =====
    p.setBrush(QBrush(QColor(255, 153, 153)))
    p.drawEllipse(QRect(66, 47, 6, 4))

    p.end()
    return pm


class CatWindow(QWidget):
    def __init__(self, breed, x, y):
        super().__init__()
        self.breed = breed
        # 无边框 + 置顶 + 工具窗 + 分层透明
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.pm_normal = draw_cat(breed)
        self.pm_face_left = self.pm_normal.transformed(
            __import__("PyQt5.QtGui", fromlist=["QTransform"]).QTransform().scale(-1, 1)
        )

        self.label = QLabel(self)
        self.label.setPixmap(self.pm_normal)
        self.setFixedSize(CAT_W, CAT_H)
        self.move(x, y)

        self.facing = 1
        self.vx = 0.0
        self.state = "idle"
        self.drag_pos = None

        # 状态机定时器
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(30)  # ~33fps

    def tick(self):
        # 随机换状态
        if random.random() < 0.005:
            self.state = random.choice(["idle", "walk", "walk", "sleep", "idle"])
            if self.state == "walk":
                self.facing = random.choice([-1, 1])
                self.vx = self.facing * random.uniform(1, 2.5)
                self.label.setPixmap(
                    self.pm_normal if self.facing == 1 else self.pm_face_left)
        if self.state == "walk":
            nx = self.x() + self.vx
            screen = QApplication.primaryScreen().geometry()
            if nx < 0 or nx > screen.width() - CAT_W:
                self.facing *= -1
                self.vx *= -1
                nx = self.x() + self.vx
                self.label.setPixmap(
                    self.pm_normal if self.facing == 1 else self.pm_face_left)
            self.move(int(nx), self.y())

    # ===== 拖拽 =====
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_pos = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag_pos is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPos() - self.drag_pos)

    def mouseReleaseEvent(self, e):
        self.drag_pos = None

    def mouseDoubleClickEvent(self, e):
        # 双击摸摸：上下跳一下
        self.state = "play"
        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(400)
        oy = self.y()
        self.anim.setKeyValueAt(0.0, QPoint(self.x(), oy))
        self.anim.setKeyValueAt(0.5, QPoint(self.x(), oy - 30))
        self.anim.setKeyValueAt(1.0, QPoint(self.x(), oy))
        self.anim.start()


def main():
    app = QApplication(sys.argv)
    screen = QApplication.primaryScreen().geometry()
    cats = []
    # 两只猫，分布在屏幕底部
    cats.append(CatWindow("tuxedo", screen.width() // 2 - 200, screen.height() - 220))
    cats.append(CatWindow("siamese", screen.width() // 2 + 100, screen.height() - 260))
    for c in cats:
        c.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

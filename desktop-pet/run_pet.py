# -*- coding: utf-8 -*-
"""
桌面小猫启动器
把桌宠网页包成一个全屏、透明、无边框、置顶的原生窗口，
让猫咪真正浮现在你 Windows 桌面上方。
"""
import os
import webview

HERE = os.path.dirname(os.path.abspath(__file__))
PET_HTML = os.path.join(HERE, "pet.html")


def main():
    # 全屏透明无边框置顶窗口
    window = webview.create_window(
        "桌面小猫",
        PET_HTML,
        frameless=True,        # 无边框
        transparent=True,      # 背景透明（关键）
        on_top=True,            # 置顶，浮在所有窗口之上
        fullscreen=True,        # 铺满整个屏幕
        easy_drag=False,
        background_color="rgba(0,0,0,0)",
    )
    webview.start(debug=False)


if __name__ == "__main__":
    main()

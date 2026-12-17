# -*- coding: utf-8 -*-
"""
桌面小猫 —— 蹲在键盘后面的桌面宠物

- 左键按住：拖动，拖到哪就停在哪
- 打字 / 点鼠标：小猫跟着敲键盘，并显示按下的按键
- 右键小猫：显示/隐藏桌宠、按猫（换宠物）、设置、切换暂停/恢复、
             切换隐私模式、切换完全穿透、重置桌宠位置、退出
- 托盘图标（屏幕右下角）：隐藏或穿透后也能找回小猫
- 快捷键 Ctrl+Alt+H：显示 / 隐藏桌宠
"""
import ctypes
import collections
import json
import math
import os
import queue
import random
import sys
import time
import traceback
import tkinter as tk
from ctypes import wintypes
from tkinter import font as tkfont
from tkinter import messagebox, ttk

APP_TITLE = "桌面小猫"
KEY = "#FF00FF"                      # 这个颜色在窗口里是全透明的
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FRAME_DIR = os.path.join(APP_DIR, "assets", "frames")
ICON_PATH = os.path.join(APP_DIR, "assets", "cat.ico")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
ERROR_LOG = os.path.join(APP_DIR, "error.log")
MUTEX_NAME = "DesktopPetCat_Doubao_2026"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

TICK_MS = 50                         # 动画刷新间隔（20 帧/秒，保证按键提示飘动顺滑）
BUBBLE_H = 32                        # 窗口顶部留给“气泡文字”的高度（按 100% 缩放计）
FLOAT_LIFE = 0.95                    # 按键提示从出现到消失的时间（秒）
FLOAT_RISE = 44                      # 按键提示上浮的距离（按 100% 缩放计）
FLOAT_TICK_MS = 16                   # 按键提示的刷新间隔（约每秒 60 帧，飘动才顺滑）
FLOAT_FADE_START = 0.5               # 上浮进度超过这个点后开始变淡，到结束时完全消失
SCALE_TAGS = ("s100", "s125", "s150", "s175", "s200", "s250", "s300")   # 对应 100%~300% 屏幕缩放
POSES = ("idle", "walk1", "walk2", "sit")
TYPING_POSES = ("idle", "walk1", "idle", "walk2")
SIZE_LABELS = (("small", "小"), ("medium", "中"), ("large", "大"))
BREEDS = (
    ("cow", "奶牛猫"), ("black", "黑猫"), ("siamese", "暹罗猫"), ("orange", "黄橘子"),
    ("dog", "旺财"), ("ragdoll", "布偶猫"), ("bengal", "豹猫"), ("tabby", "狸花猫"),
)
BREED_NAMES = dict(BREEDS)
HOTKEY = (0x11, 0x12, 0x48)          # Ctrl + Alt + H
HOTKEY_TEXT = "Ctrl+Alt+H"
MOUSE_FRAMES = {1: 1, 2: 2, 4: 3}     # 鼠标左键 / 右键 / 中键 对应的动作图编号
MODIFIERS = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0x5D, 0x91, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}   # Shift / Ctrl / Alt / Win / 大小写锁定
PAW_X = {"L": (-0.30, -0.23), "R": (0.00, 0.02)}   # 抬起、放下时，爪尖在动作图里的横向位置（占图片宽度的比例，0 是图片中心）
PAW_UP = 0.09                        # 爪子至少抬起这么长时间（秒），按得很快也能看清
PAW_LAND = 0.22                      # 按下后爪子在这个键上停这么长时间（秒），然后小猫滑回中间
FIGHT_ENTER, FIGHT_CLASH, FIGHT_LEAVE = 0.6, 0.8, 0.8   # 换猫时：新猫走进来 / 温柔碰头 / 旧猫退场，各用多少秒

KEY_NAMES = {
    1: "左键", 2: "右键", 4: "中键", 5: "侧键", 6: "侧键", 8: "退格", 9: "Tab", 12: "小键盘5",
    13: "回车", 16: "Shift", 17: "Ctrl", 18: "Alt", 19: "Pause", 20: "大写锁定", 27: "Esc",
    32: "空格", 33: "上翻", 34: "下翻", 35: "End", 36: "Home", 37: "←", 38: "↑", 39: "→", 40: "↓",
    44: "截屏", 45: "插入", 46: "删除", 91: "Win", 92: "Win", 93: "菜单", 106: "小键盘*",
    107: "小键盘+", 109: "小键盘-", 110: "小键盘.", 111: "小键盘/", 144: "数字锁定",
    160: "左Shift", 161: "右Shift", 162: "左Ctrl", 163: "右Ctrl", 164: "左Alt", 165: "右Alt",
    186: ";", 187: "=", 188: ",", 189: "-", 190: ".", 191: "/", 192: "`", 219: "[",
    220: "\\", 221: "]", 222: "'",
}
DEFAULTS = {
    "x": None, "y": None,
    "breed": "cow",
    "size": "medium",
    "locked": False,
    "paused": False,
    "privacy": False,
    "penetrate": False,
    "show_label": True,
    "show_desk": True,
    "walk": False,                  # 默认不走动：拖到哪就停在哪
    "top": True,
    "opacity": 1.0,
    "autostart": False,
}


# ---------- 配置的读写 ----------
def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    if cfg["size"] not in dict(SIZE_LABELS):
        cfg["size"] = "medium"
    if cfg.get("breed") not in BREED_NAMES:
        cfg["breed"] = "cow"
    cfg["autostart"] = autostart_enabled()
    try:
        cfg["opacity"] = min(1.0, max(0.3, float(cfg["opacity"])))
    except Exception:
        cfg["opacity"] = 1.0
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def work_area():
    """桌面可用区域（去掉底部任务栏）：left, top, right, bottom"""

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    rect = RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


def key_is_down(vk):
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def pressed_vk():
    """此刻按下的第一个按键的按键码；没有按键时返回 None"""
    for vk in range(1, 255):
        if key_is_down(vk):
            return vk
    return None


def pressed_key_name():
    """此刻按下的第一个按键的名字；没有按键时返回 None"""
    vk = pressed_vk()
    return key_name(vk) if vk is not None else None


def key_name(vk):
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return "小键盘" + str(vk - 0x60)
    if 0x70 <= vk <= 0x7B:
        return "F" + str(vk - 0x6F)
    return KEY_NAMES.get(vk, "按键" + str(vk))


def enable_dpi_awareness():
    """让程序按屏幕的真实像素显示，避免小猫图片被系统拉伸发糊"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def zoom_for(root):
    """当前屏幕的缩放比例（1.5 表示 150%），以及最接近的一组清晰图片"""
    try:
        dpi = root.winfo_fpixels("1i")
    except Exception:
        dpi = 96.0
    zoom = dpi / 96.0
    tag = min(SCALE_TAGS, key=lambda t: abs(int(t[1:]) / 100.0 - zoom))
    return zoom, tag


def pythonw_path():
    exe = sys.executable
    cand = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return cand if os.path.exists(cand) else exe


def set_autostart(enable):
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
    try:
        if enable:
            cmd = '"{}" "{}"'.format(pythonw_path(), os.path.abspath(__file__))
            winreg.SetValueEx(key, APP_TITLE, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_TITLE)
            except FileNotFoundError:
                pass
    finally:
        key.Close()


def autostart_enabled():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY)
        try:
            winreg.QueryValueEx(key, APP_TITLE)
            return True
        finally:
            key.Close()
    except OSError:
        return False


# ---------- 按键监听 ----------
class InputMonitor:
    """让系统在每次按键、点鼠标时通知程序（只用来让小猫跟着敲键盘，不记录、不保存按键内容）"""

    WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
    WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
    MOUSE_DOWN = {0x0201: 1, 0x0204: 2, 0x0207: 4}        # 左键 / 右键 / 中键按下
    MOUSE_UP = {0x0202: 1, 0x0205: 2, 0x0208: 4}
    HC_ACTION = 0
    LINGER = 0.45                                          # 松开后提示再多显示一会儿（秒）

    def __init__(self):
        self.u = ctypes.windll.user32
        self.held = collections.OrderedDict()               # 正按着的键：按键码 -> 次数
        self.last_vk = None
        self.last_time = 0.0
        self.taps = 0                                      # 一共按了多少次
        self.press_log = []                               # 还没处理的新按键，依次排队
        self.hooks = []
        LRESULT = ctypes.c_ssize_t
        proc_type = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        self._kb_proc = proc_type(self._on_keyboard)
        self._mouse_proc = proc_type(self._on_mouse)
        try:
            u = self.u
            u.SetWindowsHookExW.restype = wintypes.HANDLE
            u.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p,
                                           wintypes.HINSTANCE, wintypes.DWORD]
            u.CallNextHookEx.restype = LRESULT
            u.CallNextHookEx.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                         wintypes.WPARAM, wintypes.LPARAM]
            u.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
            k = ctypes.windll.kernel32
            k.GetModuleHandleW.restype = wintypes.HMODULE
            k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            hinst = k.GetModuleHandleW(None)
            for kind, proc in ((self.WH_KEYBOARD_LL, self._kb_proc),
                               (self.WH_MOUSE_LL, self._mouse_proc)):
                hook = u.SetWindowsHookExW(kind, ctypes.cast(proc, ctypes.c_void_p), hinst, 0)
                if hook:
                    self.hooks.append(hook)
        except Exception:
            self.hooks = []

    @property
    def active(self):
        return len(self.hooks) == 2

    def _press(self, vk):
        self.held[vk] = self.held.get(vk, 0) + 1
        self.last_vk = vk
        self.last_time = time.time()
        self.taps += 1
        if len(self.press_log) < 30:
            self.press_log.append(vk)

    def take_presses(self):
        """取走并清空还没处理的按键"""
        out = self.press_log
        self.press_log = []
        return out

    def _release(self, vk):
        if self.held.get(vk):
            self.held[vk] -= 1
            if not self.held[vk]:
                del self.held[vk]
        else:
            self.held.pop(vk, None)

    def _on_keyboard(self, ncode, wparam, lparam):
        try:
            if ncode == self.HC_ACTION:
                vk = ctypes.cast(lparam, ctypes.POINTER(wintypes.DWORD))[0]
                # DEBUG 钩子回调
                try:
                    with open(os.path.join(APP_DIR, "debug_paw.log"), "a", encoding="utf-8") as f:
                        f.write(f"HOOK vk=0x{vk:X} wparam=0x{wparam:X}\n")
                except Exception:
                    pass
                if wparam in (self.WM_KEYDOWN, self.WM_SYSKEYDOWN):
                    self._press(vk)
                elif wparam in (self.WM_KEYUP, self.WM_SYSKEYUP):
                    self._release(vk)
        except Exception:
            pass
        return self.u.CallNextHookEx(None, ncode, wparam, lparam)

    def _on_mouse(self, ncode, wparam, lparam):
        try:
            if ncode == self.HC_ACTION:
                if wparam in self.MOUSE_DOWN:
                    self._press(self.MOUSE_DOWN[wparam])
                elif wparam in self.MOUSE_UP:
                    self._release(self.MOUSE_UP[wparam])
        except Exception:
            pass
        return self.u.CallNextHookEx(None, ncode, wparam, lparam)

    def current_vk(self):
        """此刻应该显示的按键码：优先显示正按着的键，其次是刚松开的键；都没有返回 None"""
        # 去掉已经松开、但程序没收到“松开”通知的键
        for vk in [v for v in self.held if not key_is_down(v)]:
            self._release(vk)
        if self.held:
            return next(iter(self.held))
        if self.last_vk is not None and time.time() - self.last_time < self.LINGER:
            return self.last_vk
        return None

    def current_key(self):
        vk = self.current_vk()
        return key_name(vk) if vk is not None else None

    def close(self):
        for hook in self.hooks:
            try:
                self.u.UnhookWindowsHookEx(hook)
            except Exception:
                pass
        self.hooks = []


# ---------- 托盘图标 ----------
class TrayIcon:
    """屏幕右下角通知区域里的小猫图标，右键可以打开菜单"""

    WM_APP = 0x8000
    WM_TRAY = WM_APP + 1
    WM_DESTROY = 0x0002
    WM_LBUTTONDBLCLK = 0x0203
    WM_RBUTTONUP = 0x0205
    WM_NULL = 0x0000
    NIM_ADD, NIM_DELETE = 0, 2
    NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
    MF_STRING = 0
    TPM_RIGHTBUTTON, TPM_RETURNCMD = 0x0002, 0x0100
    ITEMS = (
        (1, "显示 / 隐藏桌宠"),
        (2, "切换完全穿透"),
        (3, "重置桌宠位置"),
        (4, "设置..."),
        (5, "退出"),
    )

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [
            ("style", wintypes.UINT), ("lpfnWndProc", ctypes.c_void_p),
            ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
            ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
            ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR),
        ]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
            ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT),
            ("hIcon", wintypes.HICON), ("szTip", wintypes.WCHAR * 128),
            ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
            ("szInfo", wintypes.WCHAR * 256), ("uTimeoutOrVersion", wintypes.UINT),
            ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
            ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON),
        ]

    def __init__(self, icon_path, actions):
        """actions：队列，菜单里选中的功能编号会放进去"""
        self.actions = actions
        self.hwnd = None
        self.u = ctypes.windll.user32
        u, k, s = self.u, ctypes.windll.kernel32, ctypes.windll.shell32
        LRESULT = ctypes.c_ssize_t
        u.DefWindowProcW.restype = LRESULT
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.CreateWindowExW.restype = wintypes.HWND
        u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                     wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, wintypes.HWND, wintypes.HMENU,
                                     wintypes.HINSTANCE, wintypes.LPVOID]
        u.LoadImageW.restype = wintypes.HANDLE
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
        s.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(self.NOTIFYICONDATAW)]
        s.Shell_NotifyIconW.restype = wintypes.BOOL

        self._proc = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                                        wintypes.WPARAM, wintypes.LPARAM)(self._wnd_proc)
        hinst = k.GetModuleHandleW(None)
        cls = self.WNDCLASSW()
        cls.lpfnWndProc = ctypes.cast(self._proc, ctypes.c_void_p)
        cls.hInstance = hinst
        cls.lpszClassName = "DesktopCatTrayWnd"
        if not u.RegisterClassW(ctypes.byref(cls)):
            raise OSError("RegisterClassW 失败")
        self.hwnd = u.CreateWindowExW(0, "DesktopCatTrayWnd", APP_TITLE, 0, 0, 0, 0, 0,
                                      None, None, hinst, None)
        if not self.hwnd:
            raise OSError("CreateWindowExW 失败")

        hicon = u.LoadImageW(None, icon_path, 1, 0, 0, 0x10)      # 1=图标，0x10=从文件读取
        if not hicon:
            hicon = u.LoadIconW(None, ctypes.c_void_p(32512))      # 读不到时用系统默认图标
        self.nid = self.NOTIFYICONDATAW()
        self.nid.cbSize = ctypes.sizeof(self.NOTIFYICONDATAW)
        self.nid.hWnd = self.hwnd
        self.nid.uID = 1
        self.nid.uFlags = self.NIF_MESSAGE | self.NIF_ICON | self.NIF_TIP
        self.nid.uCallbackMessage = self.WM_TRAY
        self.nid.hIcon = hicon
        self.nid.szTip = APP_TITLE
        if not s.Shell_NotifyIconW(self.NIM_ADD, ctypes.byref(self.nid)):
            raise OSError("Shell_NotifyIconW 失败")

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == self.WM_TRAY:
                if lparam == self.WM_RBUTTONUP:
                    self._popup_menu()
                elif lparam == self.WM_LBUTTONDBLCLK:
                    self.actions.put(1)
                return 0
            if msg == self.WM_DESTROY:
                ctypes.windll.shell32.Shell_NotifyIconW(self.NIM_DELETE, ctypes.byref(self.nid))
        except Exception:
            pass
        return self.u.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _popup_menu(self):
        u = self.u
        u.SetForegroundWindow(self.hwnd)
        menu = u.CreatePopupMenu()
        if not menu:
            return
        for ident, text in self.ITEMS:
            u.AppendMenuW(menu, self.MF_STRING, ident, text)
        pos = wintypes.POINT()
        u.GetCursorPos(ctypes.byref(pos))
        cmd = u.TrackPopupMenu(menu, self.TPM_RIGHTBUTTON | self.TPM_RETURNCMD,
                               pos.x, pos.y, 0, self.hwnd, None)
        u.DestroyMenu(menu)
        u.PostMessageW(self.hwnd, self.WM_NULL, 0, 0)
        if cmd:
            self.actions.put(cmd)

    def close(self):
        try:
            if self.hwnd:
                self.u.DestroyWindow(self.hwnd)
                self.hwnd = None
        except Exception:
            pass


# ---------- 主程序 ----------
class DesktopCat:
    def __init__(self, root, cfg):
        self.root = root
        self.cfg = cfg

        self.left, self.top, self.right, self.bottom = work_area()
        self.zoom, self.scale_tag = zoom_for(root)
        self.scale = 1.0
        self.images = {}
        self.load_size(cfg["size"], cfg["breed"])

        root.title(APP_TITLE)
        root.overrideredirect(True)                     # 无边框
        root.attributes("-transparentcolor", KEY)        # 洋红色 = 透明
        root.attributes("-topmost", bool(cfg["top"]))
        root.attributes("-alpha", float(cfg["opacity"]))

        self.canvas = tk.Canvas(root, width=self.win_w, height=self.win_h,
                                bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.img_item = self.canvas.create_image(
            self.cat_cx, self.bubble_h + self.frame_h // 2, anchor="center")
        # 独立的爪子图层：用真实的猫爪精灵图，敲键盘时伸到按键正中心
        self.paw_r = max(5, int(round(self.frame_h * 0.10)))
        # 加载对应尺寸的猫爪图
        def _load_paw(side):
            sz = self.cfg["size"]
            p = os.path.join(APP_DIR, "assets", "cats", f"paw_{side}_{sz}_{self.scale_tag}.png")
            if not os.path.exists(p):
                p = os.path.join(APP_DIR, "assets", "cats", f"paw_{side}.png")
            return tk.PhotoImage(file=p) if os.path.exists(p) else None
        self.paw_photo = _load_paw("left")
        self.paw_photo_right = _load_paw("right")
        self.paw_overlay = self.canvas.create_image(-100, -100, image=self.paw_photo, state="hidden")
        self.draw_desk()

        # 状态
        self.x = self.y = 0
        self.dir = "right"
        self.mode = "idle"                              # walk / idle / sit / drag
        self.timer = 0.0                                 # 当前状态剩余秒数
        self.step = 0                                    # 换帧计数
        self.dragging = False
        self.grab = (0, 0)
        self.bubble_until = 0.0
        self.current_key = None
        self.visible = True
        self.floats = []                                  # 正在往上飘的按键提示
        self.float_id = 0                                  # 给每个提示分配编号
        self.polled_vk = None                              # 没有按键监听时，上一次查到的按键
        self.tap_index = 0
        self.cat_dx = 0.0                                # 小猫此刻横向滑开的距离
        self.cat_dx_target = 0.0                         # 小猫要滑到哪
        self.paw_cell = None                             # 小猫要去敲的键（第几行，第几份）
        self.paw_target = "key"                          # 爪子目标："key" 键盘 / "mouse" 鼠标
        self.paw_until = 0.0                             # 到这个时间为止爪子抬着
        self.paw_land_until = 0.0                        # 到这个时间为止爪子停在那个键上
        self.paw_side = "L"
        self.paw_cur = None                              # 爪子当前渲染坐标 (x, y)，用于平滑滑动
        self.fight = None                                # 正在进行的换猫争斗（没有时是 None）
        self.margin_clear = False                        # 鼠标是否正停在透明空白上（停在空白上时鼠标能点穿）
        self.petting_until = 0.0
        self.hotkey_was_down = False
        self.win = None                                  # 设置窗口
        self.tray = None

        self.build_menu()
        self.restore_position()

        # 鼠标
        for w in (root, self.canvas):
            w.bind("<ButtonPress-1>", self.on_press)
            w.bind("<B1-Motion>", self.on_motion)
            w.bind("<ButtonRelease-1>", self.on_release)
            w.bind("<ButtonPress-3>", self.on_right_click)
            w.bind("<Double-Button-1>", self.on_double_click)
        root.protocol("WM_DELETE_WINDOW", self.quit)

        self.tray_actions = queue.Queue()
        try:
            self.tray = TrayIcon(ICON_PATH, self.tray_actions)
        except Exception as e:
            self.tray = None
            self.log_error(e)

        self.apply_penetrate()
        self.monitor = InputMonitor()
        root.after(150, lambda: root.attributes("-topmost", bool(self.cfg["top"])))
        root.after(TICK_MS, self.tick)
        root.after(FLOAT_TICK_MS, self.float_tick)

    # ----- 图片与布局 -----
    def load_size(self, size, breed):
        self.images = {}
        folder = os.path.join(FRAME_DIR, breed)
        for pose in POSES:
            for d in ("left", "right"):
                path = os.path.join(folder, "cat_{}_{}_{}_{}.png".format(pose, d, size, self.scale_tag))
                self.images[(pose, d)] = tk.PhotoImage(file=path)
        self.frame_h = self.images[("idle", "right")].height()
        self.frame_w = self.images[("idle", "right")].width()
        self.scale = self.frame_h / 90.0

        # 正面敲键盘的动作图：0 双爪放下，1 抬左爪，2 抬右爪，3 双爪抬起
        self.has_typing = True
        try:
            for i in range(4):
                path = os.path.join(folder, "type_{}_{}_{}.png".format(i, size, self.scale_tag))
                self.images[("type", i)] = tk.PhotoImage(file=path)
        except Exception:
            self.has_typing = False
        if self.has_typing:
            self.frame_h = self.images[("type", 0)].height()
            self.frame_w = self.images[("type", 0)].width()
            self.scale = self.frame_h / 90.0

        # 键盘 + 鼠标的布局
        z = self.zoom
        self.kb_h = max(14, int(round(self.frame_h * 0.34)))
        self.kb_w = int(round(self.frame_w * (1.3 if self.has_typing else 1.16)))
        self.mouse_w = max(16, int(round(self.frame_w * 0.34)))
        self.mouse_h = max(18, int(round(self.kb_h * 1.25)))
        self.gap = max(3, int(round(self.frame_w * 0.05)))
        self.zone_w = max(self.mouse_w, int(round(46 * z)))
        # 键盘左右各留一段透明空白：小猫要滑到最左 / 最右的按键上去敲，不能被窗口边缘切掉
        self.kb_left = int(round(self.frame_w * 0.42))
        self.max_shift = min(self.kb_left + self.kb_w // 2 - self.frame_w // 2,
                             self.kb_left + self.kb_w + self.gap + self.zone_w
                             - (self.kb_left + self.kb_w // 2) - self.frame_w // 2)
        self.win_w = self.kb_left * 2 + self.kb_w + self.gap + self.zone_w
        self.bubble_h = int(round(BUBBLE_H * z))
        # 正面的小猫蹲在键盘后面：爪尖落在键盘上方约三分之一处，抬爪时能明显露出
        self.overlap = int(round(self.kb_h * 0.65)) if self.has_typing else 0
        self.win_h = self.frame_h + self.bubble_h + self.overlap
        self.cat_cx = self.kb_left + self.kb_w // 2          # 小猫在键盘正后方

    def round_rect(self, x0, y0, x1, y1, r, color, tags):
        c = self.canvas
        c.create_rectangle(x0 + r, y0, x1 - r, y1, fill=color, outline=color, tags=tags)
        c.create_rectangle(x0, y0 + r, x1, y1 - r, fill=color, outline=color, tags=tags)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline=color, tags=tags)

    def draw_desk(self):
        """在窗口底部画出小键盘和鼠标"""
        c = self.canvas
        c.delete("desk")
        c.delete("keyhl")
        self.key_rows = []                               # 每个键的位置：一行一个列表，元素是 (起始份数, 左, 上, 右, 下)
        self.key_hl = None
        if not self.cfg.get("show_desk", True):
            return
        body, edge = "#C8C9CC", "#8A8B90"
        key_fill, key_dark, accent = "#FFFFFF", "#D8D9DD", "#F5D56B"
        kb_top = self.win_h - self.kb_h
        pad = max(1, int(round(2 * self.zoom)))
        kl = self.kb_left

        # 银色铝机身底
        self.round_rect(kl, kb_top, kl + self.kb_w, self.win_h, 4, edge, "desk")
        self.round_rect(kl + 1, kb_top + 1, kl + self.kb_w - 1, self.win_h - 1, 3, body, "desk")

        # 按键：键盘越矮每行键数越少、行数越少，保证每个键都看得清。
        # 每个数字是一个键占的宽度份数，例如 (1,) * 10 表示一行 10 个等宽的键，2 表示两倍宽的键；
        # 每行最右边的宽键相当于回车 / 右 Shift，最下面一行中间是长条空格键
        if self.kb_h < 26:
            rows = ((1,) * 10, (1,) * 10, (2, 6, 2))
        elif self.kb_h < 38:
            rows = ((1,) * 14, (1,) * 12 + (2,), (1,) * 12 + (2,), (3, 8, 3))
        else:
            rows = ((1,) * 16, (1,) * 14 + (2,), (1,) * 14 + (2,), (1,) * 14 + (2,), (3, 10, 3))
        inner_w = self.kb_w - 2 - 2 * pad
        inner_h = self.kb_h - 2 - 2 * pad
        g = max(1, int(round(1.2 * self.zoom)))
        key_h = (inner_h - g * (len(rows) - 1)) / len(rows)
        for r, units in enumerate(rows):
            n = sum(units)
            unit_w = (inner_w - g * (n - 1)) / n
            y0 = kb_top + 1 + pad + r * (key_h + g)
            x = kl + 1 + pad
            rects = []
            u_start = 0
            for u in units:
                w = u * unit_w + (u - 1) * g
                rect = (int(round(x)), int(round(y0)),
                        int(round(x + w)) - 1, int(round(y0 + key_h)) - 1)
                c.create_rectangle(*rect, fill=key_fill, outline=key_dark, tags="desk")
                rects.append((u_start, u, rect))
                u_start += u
                x += w + g
            self.key_rows.append(rects)

        # 被小猫敲到的那个键：盖一块黄色，平时藏起来
        self.key_hl = c.create_rectangle(0, 0, 0, 0, fill=accent, outline=key_dark,
                                         width=max(1, int(round(self.zoom))), tags="keyhl",
                                         state="hidden")

        # 鼠标：白色妙控鼠标，光滑椭圆无分割线
        mw = self.mouse_w
        mx0 = self.kb_left + self.kb_w + self.gap + (self.zone_w - mw) // 2
        my1 = self.win_h
        my0 = my1 - self.mouse_h
        c.create_oval(mx0, my0, mx0 + mw, my1, fill=edge, outline=edge, tags="desk")
        c.create_oval(mx0 + 1, my0 + 1, mx0 + mw - 1, my1 - 1,
                      fill="#FFFFFF", outline="#E4E5E8", width=1, tags="desk")
        # 小滚轮点
        mx = mx0 + mw / 2
        c.create_oval(mx - 1, my0 + self.mouse_h * 0.18, mx + 1, my0 + self.mouse_h * 0.30,
                      fill="#C8C9CC", outline="#C8C9CC", tags="desk")

    def ground_y(self):
        return self.bottom - self.win_h

    def place(self):
        self.root.geometry("{}x{}+{}+{}".format(self.win_w, self.win_h, int(self.x), int(self.y)))

    def default_position(self):
        self.x = self.right - self.win_w - 160 * self.zoom
        self.y = self.ground_y()
        self.place()

    def restore_position(self):
        g = self.ground_y()
        x, y = self.cfg.get("x"), self.cfg.get("y")
        if x is None or y is None:
            self.default_position()
            return
        x = int(x * self.zoom)
        if self.cfg.get("layout") != 2:
            # 旧版窗口左边没有空白；加上空白后往左挪，键盘和小猫还停在原来的位置
            x -= self.kb_left
            self.cfg["layout"] = 2
        self.x = min(max(x, self.left), self.right - self.win_w)
        self.y = min(max(int(y * self.zoom), self.top), g)
        self.place()

    def _hwnd(self):
        """小猫窗口的系统句柄（带透明样式的那一层）"""
        u = ctypes.windll.user32
        u.GetParent.restype = wintypes.HWND
        u.GetParent.argtypes = [wintypes.HWND]
        h = u.GetParent(self.root.winfo_id())
        for _ in range(4):
            if not h:
                break
            if u.GetWindowLongW(h, -20) & 0x80000:       # WS_EX_LAYERED
                return h
            p = u.GetParent(h)
            if p == h:
                break
            h = p
        return h

    def apply_penetrate(self, force=None):
        """完全穿透：鼠标点不到小猫，直接点穿到后面的窗口；
        force=False 时只是临时让开：鼠标停在窗口两边的透明空白上，不该挡住后面的东西"""
        if self._hwnd():
            u = ctypes.windll.user32
            u.GetWindowLongW.restype = ctypes.c_long
            u.SetWindowLongPtrW.restype = ctypes.c_long
            u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
            u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, wintypes.UINT]
            h = self._hwnd()
            style = u.GetWindowLongW(h, -20)
            want = bool(self.cfg["penetrate"]) or (force is False)
            if want:
                style |= 0x20                               # WS_EX_TRANSPARENT
            else:
                style &= ~0x20
            u.SetWindowLongPtrW(h, -20, style)
            u.SetWindowPos(h, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020)

    def update_margin_hit(self):
        """鼠标停在小猫、键盘、鼠标图案上时才能拖动；停在旁边的透明空白上时，点击穿过去"""
        if self.dragging or self.cfg["penetrate"] or not self.visible:
            want = False
        else:
            u = ctypes.windll.user32
            pt = wintypes.POINT()
            u.GetCursorPos(ctypes.byref(pt))
            u.ScreenToClient(self._hwnd(), ctypes.byref(pt))
            x, y = pt.x, pt.y
            on_cat = (abs(x - (self.cat_cx + self.cat_dx)) <= self.frame_w / 2
                      and self.bubble_h <= y <= self.bubble_h + self.frame_h)
            on_kb = (self.cfg.get("show_desk", True) and self.key_rows
                     and self.kb_left <= x <= self.kb_left + self.kb_w
                     and y >= self.win_h - self.kb_h)
            mx0 = self.kb_left + self.kb_w + self.gap + (self.zone_w - self.mouse_w) // 2
            on_mouse = (self.cfg.get("show_desk", True)
                        and mx0 <= x <= mx0 + self.mouse_w and y >= self.win_h - self.mouse_h)
            want = not (on_cat or on_kb or on_mouse)
        if want != self.margin_clear:
            self.margin_clear = want
            self.apply_penetrate(force=False if want else None)

    # ----- 菜单（与录屏里的软件一致） -----
    def build_menu(self):
        font = ("Microsoft YaHei UI", 9)
        self.v_size = tk.StringVar(value=self.cfg["size"])
        self.v_breed = tk.StringVar(value=self.cfg["breed"])

        m = tk.Menu(self.root, tearoff=0, font=font)
        m.add_command(label="显示 / 隐藏桌宠", command=self.toggle_visible)
        breed_menu = tk.Menu(m, tearoff=0, font=font)
        for key, label in BREEDS:
            breed_menu.add_radiobutton(label=label, variable=self.v_breed, value=key,
                                       command=self.on_change_breed)
        m.add_cascade(label="按猫", menu=breed_menu)
        m.add_command(label="设置...", command=self.open_settings)
        m.add_command(label="切换暂停 / 恢复", command=self.toggle_paused)
        m.add_command(label="切换隐私模式", command=self.toggle_privacy)
        m.add_command(label="切换完全穿透", command=self.toggle_penetrate)
        m.add_command(label="重置桌宠位置", command=self.reset_position)
        m.add_separator()
        m.add_checkbutton(label="锁定位置（不能拖动）", variable=self._var("locked"),
                          command=lambda: self.set_flag("locked", bubble=True))
        m.add_command(label="退出", command=self.quit)
        self.menu = m

    def _var(self, name):
        if not hasattr(self, "_vars"):
            self._vars = {}
        if name not in self._vars:
            self._vars[name] = tk.BooleanVar(value=bool(self.cfg[name]))
        return self._vars[name]

    def set_flag(self, name, bubble=False, value=None):
        if value is None:
            value = bool(self._var(name).get())
        else:
            self._var(name).set(value)
        self.cfg[name] = value
        if name == "locked" and value:
            self.dragging = False
            self.set_mode("idle", 1e9)
        if bubble:
            self.show_bubble("已锁定" if value else "已解锁")
        self.persist()

    def do_tray_action(self, ident):
        {1: self.toggle_visible, 2: self.toggle_penetrate, 3: self.reset_position,
         4: self.open_settings, 5: self.quit}.get(ident, lambda: None)()

    def toggle_visible(self):
        if self.visible:
            self.visible = False
            self.dragging = False
            self.root.withdraw()
        else:
            self.visible = True
            self.root.deiconify()
            self.root.attributes("-topmost", bool(self.cfg["top"]))
            self.show_bubble("已显示", 1.2)

    def toggle_paused(self):
        self.cfg["paused"] = not self.cfg["paused"]
        self.show_bubble("已暂停" if self.cfg["paused"] else "已恢复")
        self.persist()

    def toggle_privacy(self):
        self.cfg["privacy"] = not self.cfg["privacy"]
        self.show_bubble("隐私模式：开" if self.cfg["privacy"] else "隐私模式：关")
        self.persist()

    def toggle_penetrate(self):
        self.cfg["penetrate"] = not self.cfg["penetrate"]
        self.dragging = False
        self.apply_penetrate()
        if self.cfg["penetrate"]:
            self.show_bubble("已开启穿透", 2.5)
        else:
            self.show_bubble("已关闭穿透")
        self.persist()

    def reset_position(self):
        self.default_position()
        self.show_bubble("已重置位置")
        self.persist()

    def on_change_breed(self):
        breed = self.v_breed.get()
        if breed not in BREED_NAMES or breed == self.cfg["breed"]:
            return
        old = self.cfg["breed"]
        self.cfg["breed"] = breed
        self.relayout()
        self.start_fight(old)
        self.show_bubble("换成了" + BREED_NAMES[breed])
        self.persist()

    def on_change_size(self):
        if self.v_size.get() == self.cfg["size"]:
            return
        self.cfg["size"] = self.v_size.get()
        self.relayout()
        self.persist()

    def relayout(self):
        old_w, old_h = self.win_w, self.win_h
        self.end_fight()
        self.load_size(self.cfg["size"], self.cfg["breed"])
        self.canvas.config(width=self.win_w, height=self.win_h)
        self.canvas.coords(self.img_item, self.cat_cx, self.bubble_h + self.frame_h // 2)
        self.clear_floats()
        self.draw_desk()
        self.current_key = None
        self.cat_dx = self.cat_dx_target = 0.0
        self.paw_cell = None
        self.paw_until = self.paw_land_until = 0.0
        # 小猫底部位置保持不变
        self.x = min(max(self.x - (self.win_w - old_w) // 2, self.left), self.right - self.win_w)
        self.y = min(max(self.y + old_h - self.win_h, self.top), self.ground_y())
        self.place()

    def open_settings(self):
        if self.win is not None and self.win.winfo_exists():
            self.win.lift()
            return
        win = self.win = tk.Toplevel(self.root)
        win.title("桌面小猫 设置")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        pad = {"padx": 12, "pady": 5}
        frm = ttk.Frame(win, padding=14)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="宠物大小：").grid(row=0, column=0, sticky="w", **pad)
        size_box = ttk.Frame(frm)
        size_box.grid(row=0, column=1, sticky="w", **pad)
        for key, label in SIZE_LABELS:
            ttk.Radiobutton(size_box, text=label, value=key, variable=self.v_size,
                            command=self.on_change_size).pack(side="left", padx=4)

        ttk.Label(frm, text="透明度：").grid(row=1, column=0, sticky="w", **pad)
        self.v_opacity = tk.IntVar(value=int(round(float(self.cfg["opacity"]) * 100)))
        scale = ttk.Scale(frm, from_=30, to=100, variable=self.v_opacity,
                          command=lambda v: self.on_change_opacity(v))
        scale.grid(row=1, column=1, sticky="we", **pad)
        self.lbl_opacity = ttk.Label(frm, text=str(self.v_opacity.get()) + "%", width=6)
        self.lbl_opacity.grid(row=1, column=2, **pad)

        checks = (
            ("窗口置顶", "top", self.on_toggle_top),
            ("显示键盘和鼠标", "show_desk", self.on_toggle_desk),
            ("打字时显示按键提示", "show_label", self.on_toggle_label),
            ("开机自动启动", "autostart", self.on_toggle_autostart),
        )
        for i, (text, name, cmd) in enumerate(checks):
            ttk.Checkbutton(frm, text=text, variable=self._var(name),
                            command=cmd).grid(row=2 + i, column=0, columnspan=3,
                                              sticky="w", **pad)

        ttk.Label(frm, foreground="#666666",
                  text="拖动：左键按住小猫    摸摸它：双击小猫\n"
                       "隐藏 / 显示：" + HOTKEY_TEXT + "    右键小猫或托盘图标：菜单"
                  ).grid(row=6, column=0, columnspan=3, sticky="w", pady=(10, 4))
        ttk.Button(frm, text="关闭", command=win.destroy).grid(row=7, column=0, columnspan=3,
                                                               pady=(4, 0))

    def on_change_opacity(self, value):
        try:
            v = min(1.0, max(0.3, int(float(value)) / 100.0))
        except Exception:
            return
        self.cfg["opacity"] = v
        self.root.attributes("-alpha", v)
        if hasattr(self, "lbl_opacity"):
            self.lbl_opacity.config(text=str(int(round(v * 100))) + "%")
        self.persist()

    def on_toggle_top(self):
        self.cfg["top"] = bool(self._var("top").get())
        self.root.attributes("-topmost", self.cfg["top"])
        self.persist()

    def on_toggle_desk(self):
        self.cfg["show_desk"] = bool(self._var("show_desk").get())
        self.draw_desk()
        self.persist()

    def on_toggle_label(self):
        self.cfg["show_label"] = bool(self._var("show_label").get())
        self.persist()

    def on_toggle_autostart(self):
        try:
            set_autostart(bool(self._var("autostart").get()))
            self.cfg["autostart"] = bool(self._var("autostart").get())
        except Exception as e:
            self._var("autostart").set(not self._var("autostart").get())
            self.show_bubble("设置失败")
            self.log_error(e)
        self.persist()

    # ----- 鼠标 -----
    def on_press(self, event):
        if self.cfg["locked"]:
            self.show_bubble("已锁定，右键可解锁")
            return
        self.dragging = True
        self.grab = (event.x_root - self.x, event.y_root - self.y)
        self.mode = "drag"

    def on_motion(self, event):
        if self.dragging:
            self.x = event.x_root - self.grab[0]
            self.y = event.y_root - self.grab[1]
            self.place()

    def on_release(self, event):
        if not self.dragging:
            return
        self.dragging = False
        # 拖到哪就停在哪：位置保持在松开鼠标的地方
        self.x = min(max(self.x, self.left), self.right - self.win_w)
        self.y = min(max(self.y, self.top), self.ground_y())
        self.place()
        self.set_mode("sit", random.uniform(1.5, 3.5))
        self.persist()

    def on_right_click(self, event):
        self.dragging = False
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def on_double_click(self, event):
        self.petting_until = time.time() + 1.2
        self.show_bubble(random.choice(("喵~", "喵呜~", "呼噜呼噜", "喵！")), 1.4)

    # ----- 动画 -----
    def set_mode(self, mode, seconds):
        self.mode = mode
        self.timer = seconds

    def show_bubble(self, text, seconds=1.5):
        c = self.canvas
        c.delete("bubble")
        z = self.zoom
        size = 10
        f = tkfont.Font(family="Microsoft YaHei UI", size=size, weight="bold")
        pad, r = int(12 * z), int(10 * z)
        # 文字比窗口宽时自动缩小字号，保证气泡完整显示
        while f.measure(text) + pad * 2 + 2 * r > self.win_w and size > 6:
            size -= 1
            f = tkfont.Font(family="Microsoft YaHei UI", size=size, weight="bold")
        tw = f.measure(text)
        need = tw + pad * 2 + 2 * r
        x0 = self.cat_cx - need / 2                      # 气泡对着小猫，不对着整个窗口
        x1 = x0 + need
        y0, y1 = int(2 * z), int(2 * z) + int(22 * z)
        white, ink = "#FFFFFF", "#333333"
        c.create_rectangle(x0 + r, y0, x1 - r, y1, fill=white, outline=white, tags="bubble")
        c.create_oval(x0, y0, x0 + 2 * r, y1, fill=white, outline=white, tags="bubble")
        c.create_oval(x1 - 2 * r, y0, x1, y1, fill=white, outline=white, tags="bubble")
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=text, font=f,
                      fill=ink, tags="bubble")
        self.bubble_until = time.time() + seconds

    def clear_floats(self):
        self.canvas.delete("keylabel")
        self.floats = []

    def spawn_float(self, text):
        """按下一个键，就在小猫头顶冒出一个柔和的云状气泡，往上飘"""
        c = self.canvas
        z = self.zoom
        f = tkfont.Font(family="Microsoft YaHei UI", size=9, weight="normal")
        size = 9
        lw = f.measure(text) + int(22 * z)
        while lw > self.win_w - int(4 * z) and size > 6:      # 文字太长时缩小字号
            size -= 1
            f = tkfont.Font(family="Microsoft YaHei UI", size=size, weight="normal")
            lw = f.measure(text) + int(22 * z)
        lh = int(22 * z)
        # 从猫头顶冒出来（不挡脸），连着打字时左右错开
        self.float_id += 1
        tag = "kf%d" % self.float_id
        tags = (tag, "keylabel")                        # 两个名字：kf编号 用于单独操作，keylabel 用于整体清除
        x0 = self.cat_cx - lw / 2 + (self.float_id % 3 - 1) * int(6 * z)
        x0 = min(max(x0, int(2 * z)), self.win_w - lw - int(2 * z))
        # 猫头顶往上一点
        y0 = self.bubble_h - lh - int(2 * z)
        rise = min(int(FLOAT_RISE * z), max(int(20 * z), y0 - int(2 * z)))
        # 柔和云状气泡：极浅粉底 + 全圆角胶囊形 + 淡粉字
        self.round_rect(x0, y0, x0 + lw, y0 + lh, lh / 2, "#FFF6F9", tags)
        c.create_text(x0 + lw / 2, y0 + lh / 2, text=text, font=f, fill="#C98BA0", tags=tags)
        self.floats.append({"tag": tag, "x0": x0, "y0": y0, "rise": rise, "h": lh,
                           "cx": x0, "cy": y0, "t0": time.time(), "push": 0.0,
                           "ph": random.uniform(0, 6.28), "lvl": -1, "ink": None})

    def fade_stipple(self, level):
        """按 0~64 的密度生成一张网点图案（64 完全实心，0 完全没有），用网点越来越疏来模拟逐渐变淡"""
        cache = self.__dict__.setdefault("_stipples", {})
        if level in cache:
            return cache[level]
        pat = None
        if level > 0:
            try:
                # 有序抖动矩阵：让网点均匀散开，看起来像慢慢变淡而不是出斑块
                bayer = [[0, 2], [3, 1]]
                while len(bayer) < 8:
                    n = len(bayer)
                    bayer = [[4 * bayer[i % n][j % n] + ((0 if i < n else 3) if j < n else (2 if i < n else 1))
                              for j in range(2 * n)] for i in range(2 * n)]
                rows = []
                for r in range(8):
                    v = 0
                    for k in range(8):
                        if bayer[r][k] < level:
                            v |= 1 << k
                    rows.append("0x%02X" % v)
                data = ("#define f_width 8\n#define f_height 8\n"
                        "static char f_bits[] = { " + ", ".join(rows) + " };")
                pat = self.root.tk.call("image", "create", "bitmap", "-data", data)
            except Exception as e:
                self.log_error(e)
                pat = "gray50"
        cache[level] = pat
        return pat

    def anim_floats(self, now):
        """按键提示像水泡一样往上飘：先快后慢地上升，左右轻轻摆动，最后逐渐变淡消失；
        连续打字时，新按的键把前面的提示平滑地往上顶，排成一串"""
        c = self.canvas
        z = self.zoom
        dt = min(0.1, max(0.0, now - getattr(self, "float_last", now)))
        self.float_last = now
        k = 1 - math.exp(-dt / 0.035)                    # 每一帧移动多少，让“被顶上去”是滑过去的
        dead = []
        below = None                                     # 下一个（更新的）提示的上边缘位置
        # 从最新的到最旧的依次处理
        for f in sorted(self.floats, key=lambda d: d["t0"], reverse=True):
            p = (now - f["t0"]) / FLOAT_LIFE
            if p >= 1.0:
                dead.append(f)
                continue
            # 上升：开头快、后面慢
            up = 1 - (1 - p) ** 3
            y = f["y0"] - f["rise"] * up
            if below is not None and y > below - f["h"] - int(3 * z):
                # 被新的提示顶上去：算出该到的高度，分几帧平滑地滑过去
                want = below - f["h"] - int(3 * z) - y
                f["push"] += (min(0.0, want + f["push"]) - f["push"]) * k
            else:
                f["push"] *= 1 - k
            y += f["push"]
            below = y
            if y < -f["h"]:                               # 被顶出窗口顶部：直接消失
                dead.append(f)
                continue
            x = f["x0"] + 4 * z * math.sin(p * math.pi * 2.5 + f["ph"])   # 左右摆动
            mx, my = x - f["cx"], y - f["cy"]
            if mx or my:
                for item in c.find_withtag(f["tag"]):
                    c.move(item, mx, my)
                f["cx"], f["cy"] = x, y
            # 变淡：圆框的网点越来越疏，文字越来越暗，每一帧只变一点点
            alpha = 1.0 if p < FLOAT_FADE_START else max(0.0, 1 - (p - FLOAT_FADE_START) / (1 - FLOAT_FADE_START))
            lvl = int(round(alpha * 64))
            v = int(255 - (255 - 84) * (1 - alpha))       # 从白色 #FFFFFF 渐变到深灰 #545454
            ink = "#%02X%02X%02X" % (v, v, v)
            if lvl != f["lvl"] or ink != f["ink"]:
                new_lvl = lvl != f["lvl"]
                f["lvl"], f["ink"] = lvl, ink
                for item in c.find_withtag(f["tag"]):
                    try:
                        if c.type(item) == "text":
                            c.itemconfigure(item, fill=ink)
                        elif new_lvl:
                            c.itemconfigure(item, stipple=self.fade_stipple(lvl))
                    except Exception:
                        pass
        for f in dead:
            c.delete(f["tag"])
        if dead:
            self.floats = [f for f in self.floats if f not in dead]

    def float_tick(self):
        """每 16 毫秒处理一次按键提示：刚按下的键立刻冒出来，并让它们顺滑地飘动"""
        try:
            now = time.time()
            self.process_presses(now)
            self.anim_floats(now)
        except Exception as e:
            self.log_error(e)
        self.root.after(FLOAT_TICK_MS, self.float_tick)

    def process_presses(self, now):
        """每按下一个新键，就飘出一个按键提示，并让小猫去敲这个键"""
        # DEBUG 心跳
        try:
            if not hasattr(self, "_last_heartbeat") or now - self._last_heartbeat > 2.0:
                self._last_heartbeat = now
                with open(os.path.join(APP_DIR, "debug_paw.log"), "a", encoding="utf-8") as f:
                    f.write(f"HEARTBEAT visible={self.visible} paused={self.cfg['paused']} monitor_active={self.monitor.active} key_rows={len(self.key_rows)} paw_cell={self.paw_cell}\n")
        except Exception:
            pass
        if self.visible and not self.cfg["paused"] and not self.dragging:
            if self.monitor.active:
                new_vks = self.monitor.take_presses()
            else:
                vk = pressed_vk()
                new_vks = [vk] if (vk is not None and vk != self.polled_vk) else []
                self.polled_vk = vk
            show = self.cfg["show_label"] and not self.cfg["privacy"]
            for v in new_vks:
                if v in MOUSE_FRAMES:
                    # 点鼠标时：爪子伸到鼠标上（视频里猫爪直接搭在鼠标上）
                    self.paw_cell = None
                    self.paw_target = "mouse"
                    self.paw_until = now + PAW_UP
                    self.paw_land_until = now + PAW_LAND
                    cell = None
                else:
                    cell = self.key_cell(v) if not self.cfg["privacy"] else None
                    self.paw_target = "key"
                # DEBUG
                try:
                    with open(os.path.join(APP_DIR, "debug_paw.log"), "a", encoding="utf-8") as f:
                        f.write(f"vk=0x{v:X} key={key_name(v)} cell={cell} key_rows_len={len(self.key_rows)}\n")
                except Exception:
                    pass
                if cell is not None:
                    # 爪子抬起，小猫滑到这个键的上方；落下后在这个键上停一会儿
                    self.paw_cell = cell
                    self.paw_until = now + PAW_UP
                    self.paw_land_until = now + PAW_LAND
                if show:
                    self.spawn_float(key_name(v))
        else:
            if self.monitor.active:
                self.monitor.take_presses()
            self.polled_vk = None
            if not (self.cfg["show_label"] and not self.cfg["privacy"]):
                self.clear_floats()

    def tick(self):
        try:
            self.update()
            while self.tray is not None:
                try:
                    self.do_tray_action(self.tray_actions.get_nowait())
                except queue.Empty:
                    break
        except Exception as e:
            self.log_error(e)
        self.root.after(TICK_MS, self.tick)

    def update(self):
        dt = TICK_MS / 1000.0
        pose = "idle"

        if self.bubble_until and time.time() > self.bubble_until:
            self.canvas.delete("bubble")
            self.bubble_until = 0.0

        # 快捷键：显示 / 隐藏
        hot = all(key_is_down(v) for v in HOTKEY)
        if hot and not self.hotkey_was_down:
            self.toggle_visible()
        self.hotkey_was_down = hot

        # 正在按下的按键
        vk = None
        if self.visible and not self.cfg["paused"] and not self.dragging:
            vk = self.monitor.current_vk() if self.monitor.active else pressed_vk()
        # 每按下一个新键的处理（按键提示、小猫去敲键）在更快的刷新里做，见 float_tick
        now = time.time()
        if self.fight is not None:
            # 换猫争斗期间只播争斗画面
            self.update_fight(now)
            self.update_margin_hit()
            return

        # 小猫横向滑动：抬起的那只爪子对准被按下的键；松开后爪子落在这个键上，再滑回中间
        slide = 0.0
        paw_raised = False
        paw_active = (self.paw_cell is not None or self.paw_target == "mouse") and not self.dragging
        if paw_active:
            if self.monitor.active:
                held_key = any(v not in MODIFIERS for v in self.monitor.held)
            else:
                held_key = vk is not None and vk not in MODIFIERS
            if now >= self.paw_land_until and not held_key:
                self.paw_cell = None
                self.paw_target = "key"
            else:
                # 确定爪子目标位置：按键中心 或 鼠标中心
                if self.paw_cell is not None:
                    rect = self.key_rect(self.paw_cell[0], self.paw_cell[1])
                    if rect is None:
                        self.paw_cell = None
                        self.paw_target = "key"
                        paw_active = False
                    else:
                        cx_key = (rect[0] + rect[2]) / 2
                        cy_key = (rect[1] + rect[3]) / 2
                        paw_raised = held_key or now < self.paw_until
                        self.paw_side = "L" if cx_key < self.cat_cx else "R"
                        if self.key_hl is not None:
                            self.canvas.coords(self.key_hl, *rect)
                            self.canvas.itemconfigure(self.key_hl, state="normal")
                elif self.paw_target == "mouse":
                    # 鼠标中心（视频里猫爪直接搭在鼠标上）
                    mw = self.mouse_w
                    mx0 = self.kb_left + self.kb_w + self.gap + (self.zone_w - mw) // 2
                    my0 = self.win_h - self.mouse_h
                    cx_key = mx0 + mw / 2
                    cy_key = my0 + self.mouse_h * 0.4
                    paw_raised = now < self.paw_until
                    self.paw_side = "R"                     # 鼠标在右边，用右爪
                    if self.key_hl is not None:
                        self.canvas.itemconfigure(self.key_hl, state="hidden")

                if paw_active:
                    # 猫身前的起点（键盘上方、猫身前）
                    home_x = self.cat_cx
                    home_y = self.bubble_h + self.frame_h * 0.55
                    if self.paw_cur is None:
                        self.paw_cur = (home_x, home_y)
                    # 插值靠近目标
                    k = 1 - math.exp(-dt / 0.06)
                    px = self.paw_cur[0] + (cx_key - self.paw_cur[0]) * k
                    py = self.paw_cur[1] + (cy_key - self.paw_cur[1]) * k
                    # 敲下时爪子略下压
                    if paw_raised:
                        py += self.paw_r * 0.3
                    self.paw_cur = (px, py)
                    # 切换左右爪图
                    paw_img = self.paw_photo if self.paw_side == "L" else (self.paw_photo_right or self.paw_photo)
                    self.canvas.itemconfigure(self.paw_overlay, image=paw_img)
                    self.canvas.coords(self.paw_overlay, px, py)
                    self.canvas.itemconfigure(self.paw_overlay, state="normal")
        if self.paw_cell is None and self.paw_target != "mouse" and self.key_hl is not None:
            self.canvas.itemconfigure(self.key_hl, state="hidden")
        if not paw_active:
            self.paw_cur = None
            self.canvas.itemconfigure(self.paw_overlay, state="hidden")

        key = None
        if self.has_typing and not (self.mode == "walk" and vk is None):
            # 身体永远固定用 type_0 坐姿图，只靠独立爪子图层表现抬爪，避免换图看起来像换品种
            if self.dragging:
                idx = 3                               # 被拎起来：双爪抬起（临时换图）
            elif time.time() < self.petting_until:
                idx = 3                               # 被摸：双爪抬起（临时换图）
            else:
                idx = 0                               # 默认：固定坐姿，身体不动
            key = ("type", idx)
        elif vk is not None:
            # 没有正面动作图时，用侧面姿势凑合
            self.step += 1
            pose = TYPING_POSES[self.step % len(TYPING_POSES)]
            key = (pose, self.dir)
        elif self.dragging:
            pose = "sit"
        elif self.mode == "walk":
            self.timer -= dt
            self.step += 1
            speed = 26 * self.scale * dt
            self.x += speed if self.dir == "right" else -speed
            if self.x <= self.left:
                self.x = self.left
                self.dir = "right"
            elif self.x >= self.right - self.win_w:
                self.x = self.right - self.win_w
                self.dir = "left"
            pose = "walk1" if (self.step // 4) % 2 == 0 else "walk2"
            self.place()
            if self.timer <= 0 or not self.cfg["walk"]:
                self.set_mode("sit", random.uniform(1.5, 4.0))
        else:
            pose = "sit" if self.mode == "sit" else "idle"
            self.timer -= dt
            if self.timer <= 0 and self.cfg["walk"] and not self.cfg["locked"]:
                self.set_mode("walk", random.uniform(3.0, 8.0))
                if random.random() < 0.25:
                    self.dir = "left" if self.dir == "right" else "right"
            key = (pose, self.dir)

        if key != self.current_key:
            self.current_key = key
            self.canvas.itemconfigure(self.img_item, image=self.images[key])
        if key is None or key[0] != "type":
            slide = 0.0                                   # 走路、被拎起来时不横向滑动
        # 小猫滑向按键：每一帧移动一点，看起来是平滑地滑过去
        k = 1 - math.exp(-dt / 0.05)
        self.cat_dx += (slide - self.cat_dx) * k
        if abs(self.cat_dx - slide) < 0.3:
            self.cat_dx = slide
        self.cat_dx_target = slide
        if key is not None and key[0] == "type":
            # 呼吸起伏：垂直方向轻微上下浮动（不左右动）
            breath = math.sin(now * 2.2) * self.scale * 1.6
            self.canvas.coords(self.img_item, self.cat_cx + self.cat_dx,
                              self.bubble_h + self.frame_h // 2 + breath)
        self.update_margin_hit()

    # ----- 换猫：两只猫顶牛争位置 -----
    def start_fight(self, old_breed):
        """换猫时，新猫从右边走进来，和原来的猫隔着键盘头顶头互相推，把原来的猫挤走"""
        c = self.canvas
        self.end_fight()
        old = {}
        try:
            folder = os.path.join(FRAME_DIR, old_breed)
            for pose in POSES:
                for d in ("left", "right"):
                    path = os.path.join(folder, "cat_{}_{}_{}_{}.png".format(
                        pose, d, self.cfg["size"], self.scale_tag))
                    old[(pose, d)] = tk.PhotoImage(file=path)
        except Exception as e:
            self.log_error(e)
            self.current_key = None
            return
        z = self.zoom
        ground = self.bubble_h + self.frame_h              # 小猫脚底的位置
        new_img = self.images[("walk1", "left")]
        head_y = ground - new_img.height() * 0.72
        f = {"t0": time.time(), "old": old, "head_y": head_y, "dust": []}
        f["img2"] = c.create_image(self.win_w + new_img.width() / 2, ground - new_img.height() / 2,
                                   anchor="center", image=new_img, tags="fighter")
        c.tag_lower(f["img2"], "desk")                    # 键盘照样挡在新猫的脚前面
        # 温柔碰头：只用淡淡的粉色小爱心代替烟尘和"!!"
        for _ in range(4):
            r = max(2, int(round(random.uniform(2.5, 4) * z)))
            x = self.cat_cx + random.uniform(-16, 16) * z
            y = head_y - 4 * z + random.uniform(-6, 4) * z
            o = c.create_oval(x - r, y - r, x + r, y + r, fill="#FFC0CB", outline="#FFC0CB",
                              tags="dust", state="hidden")
            f["dust"].append((o, x, y))
        f["mark"] = c.create_text(self.cat_cx, head_y - 16 * z, text="♡", fill="#FF9BB0",
                                  font=tkfont.Font(family="Microsoft YaHei UI",
                                                   size=max(8, int(10 * z))),
                                  state="hidden")
        self.fight = f

    def update_fight(self, now):
        """争斗过程：新猫走进来 → 两猫头顶头来回较劲 → 旧猫被挤得往左退出画面"""
        f = self.fight
        c = self.canvas
        z = self.zoom
        t = now - f["t0"]
        ground = self.bubble_h + self.frame_h
        new_img = self.images[("walk1", "left")]
        old_img = f["old"][("walk1", "right")]
        new_w, new_h = new_img.width(), new_img.height()
        old_w, old_h = old_img.width(), old_img.height()
        cx = self.cat_cx
        base_old = cx - 0.42 * old_w                           # 旧猫站的位置，头朝右
        base_new = cx + 0.42 * new_w                           # 新猫站的位置，头朝左
        walk = "walk1" if int(t * 10) % 2 else "walk2"
        smoke = False
        if t < FIGHT_ENTER:                                    # 新猫从窗口右边走进来
            p = 1 - (1 - t / FIGHT_ENTER) ** 2
            x_old, x_new = base_old, self.win_w + new_w / 2 + (base_new - self.win_w - new_w / 2) * p
            img_old, img_new = ("idle", "right"), (walk, "left")
        elif t < FIGHT_ENTER + FIGHT_CLASH:                     # 温柔碰头，轻轻靠近
            tt = t - FIGHT_ENTER
            push = 2 * z * math.sin(tt * 10)                    # 缓慢小幅度摇摆
            gap = 1.5 * z * abs(math.sin(tt * 5))               # 只轻轻靠近一点
            x_old, x_new = base_old + push + gap, base_new + push - gap
            img_old, img_new = ("idle", "right"), ("idle", "left")
            smoke = True
        elif t < FIGHT_ENTER + FIGHT_CLASH + FIGHT_LEAVE:      # 旧猫转身往左退出画面，新猫走到键盘前
            p = (t - FIGHT_ENTER - FIGHT_CLASH) / FIGHT_LEAVE
            x_old = base_old - (base_old + old_w / 2 + 6 * z) * p
            x_new = base_new + (cx - base_new) * (1 - (1 - p) ** 2)
            img_old, img_new = (walk, "left"), (walk, "left")
            smoke = p < 0.25
        else:
            self.end_fight()
            return
        bob = 0.8 * z * math.sin(t * 8)                        # 碰头时轻轻呼吸式起伏
        c.itemconfigure(self.img_item, image=f["old"][img_old])
        c.coords(self.img_item, x_old, ground - old_h / 2 + (bob if smoke else 0))
        c.itemconfigure(f["img2"], image=self.images[img_new])
        c.coords(f["img2"], x_new, ground - new_h / 2 - (bob if smoke else 0))
        for o, x, y in f["dust"]:
            if smoke:
                r = random.uniform(2.5, 6.5) * z
                dx, dy = random.uniform(-3, 3) * z, random.uniform(-3, 3) * z
                c.coords(o, x + dx - r, y + dy - r, x + dx + r, y + dy + r)
            c.itemconfigure(o, state="normal" if smoke else "hidden")
        c.itemconfigure(f["mark"], state="normal" if smoke and int(t * 12) % 2 else "hidden")

    def end_fight(self):
        """收起争斗画面，键盘前只剩下新猫"""
        if self.fight is None:
            return
        c = self.canvas
        c.delete("fighter")
        c.delete("dust")
        c.delete(self.fight["mark"])
        self.fight = None
        self.current_key = None

    # ----- 键盘上每个键的位置 -----
    def key_rect(self, row, unit):
        """键盘上第 row 行、从左边数第 unit 份位置上的那个键的 (左, 上, 右, 下)"""
        if not self.key_rows:
            return None
        row = min(max(row, 0), len(self.key_rows) - 1)
        keys = self.key_rows[row]
        unit = min(max(unit, 0), keys[-1][0] + keys[-1][1] - 1)
        for start, width, rect in keys:
            if start <= unit < start + width:
                return rect
        return keys[-1][2]

    def key_units(self, row):
        """这一行一共有多少份宽度"""
        keys = self.key_rows[row]
        return keys[-1][0] + keys[-1][1]

    def key_cell(self, vk):
        """按键在画出来的小键盘上的位置 (第几行, 第几份)；对不上位置时返回 None"""
        rows = len(self.key_rows)
        if rows < 3 or vk is None:
            return None
        if 0x30 <= vk <= 0x39:                               # 数字键
            return (0, vk - 0x30)
        ch = chr(vk) if 0x41 <= vk <= 0x5A else ""
        last_row = min(rows - 2, 3)                           # 最下面一行字母所在的行（最后一行留给空格）
        if ch and ch in "QWERTYUIOP":
            return (1, "QWERTYUIOP".index(ch))
        if ch and ch in "ASDFGHJKL":
            return (2 if rows >= 4 else 1, "ASDFGHJKL".index(ch))
        if ch and ch in "ZXCVBNM":
            i = "ZXCVBNM".index(ch)
            if rows >= 5:
                return (3, i)
            return (2, i + 1) if rows >= 4 else (1, i)
        if vk == 0x20:                                       # 空格：最后一行中间最长的那条
            widest = max(self.key_rows[rows - 1], key=lambda k: k[1])
            return (rows - 1, widest[0] + widest[1] // 2)
        if vk == 0x08:                                       # 退格
            return (1, self.key_units(1) - 1)
        if vk == 0x0D:                                       # 回车
            r = 2 if rows >= 4 else 1
            return (r, self.key_units(r) - 1)
        if vk == 0x09 or vk == 0x1B:                         # Tab、Esc
            return (0 if vk == 0x1B else 1, 0)
        if vk == 0x14:                                       # 大小写锁定
            return (2 if rows >= 4 else 1, 0)
        if vk in MODIFIERS:                                  # Shift、Ctrl、Alt、Win
            r = 3 if rows >= 5 else (2 if rows >= 4 else 1)
            return (r, self.key_units(r) - 1)
        if 0x70 <= vk <= 0x7B:                               # F1~F12
            return (0, min(2 * (vk - 0x70) + 2, self.key_units(0) - 1))
        if vk in (0x25, 0x26, 0x27, 0x28):                   # 方向键
            return (last_row, min(self.key_units(last_row) - 5 + (vk - 0x25),
                                  self.key_units(last_row) - 1))
        if 0x60 <= vk <= 0x69:                               # 小键盘数字
            return (last_row, min(self.key_units(last_row) - 3, self.key_units(last_row) - 1))
        return (2 if rows >= 4 else 1, min(9 + vk % 4, self.key_units(2 if rows >= 4 else 1) - 1))

    def persist(self):
        self.cfg["x"], self.cfg["y"] = int(self.x / self.zoom), int(self.y / self.zoom)
        for name in ("locked", "top", "show_desk", "show_label"):
            try:
                self.cfg[name] = bool(self._var(name).get())
            except Exception:
                pass
        save_config(self.cfg)

    def quit(self):
        self.persist()
        save_config(self.cfg)
        if self.tray is not None:
            self.tray.close()
        self.monitor.close()
        self.root.destroy()

    def log_error(self, err):
        try:
            with open(ERROR_LOG, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc() + "\n")
        except Exception:
            pass


def already_running():
    k32 = ctypes.windll.kernel32
    handle = k32.CreateMutexW(None, False, MUTEX_NAME)
    return bool(k32.GetLastError() == 183)   # ERROR_ALREADY_EXISTS


def main():
    if already_running():
        return
    enable_dpi_awareness()
    root = tk.Tk()
    DesktopCat(root, load_config())
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        try:
            with open(ERROR_LOG, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc() + "\n")
            ctypes.windll.user32.MessageBoxW(
                0, "桌面小猫启动失败，详细信息已写入：\n" + ERROR_LOG, APP_TITLE, 0x10)
        except Exception:
            pass

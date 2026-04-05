import json
import os
import subprocess
import threading
from enum import Enum
from typing import Callable, List, Dict, Union, Literal

from loguru import logger


log = logger.bind(prefix="global-shortcut")


class Keys(str, Enum):
    # 修饰键别名 (用于 make_shortcut)
    Ctrl = "Ctrl"
    Shift = "Shift"
    Control = "Control"

    # 原始按键列表
    Alt = "Alt"
    AltGr = "AltGr"
    Apps = "Apps"
    BackQuote = "BackQuote"
    BackSlash = "BackSlash"
    Backspace = "Backspace"
    CapsLock = "CapsLock"
    Comma = "Comma"
    ControlLeft = "ControlLeft"
    ControlRight = "ControlRight"
    Delete = "Delete"
    Dot = "Dot"
    DownArrow = "DownArrow"
    End = "End"
    Equal = "Equal"
    Escape = "Escape"
    F1 = "F1"
    F2 = "F2"
    F3 = "F3"
    F4 = "F4"
    F5 = "F5"
    F6 = "F6"
    F7 = "F7"
    F8 = "F8"
    F9 = "F9"
    F10 = "F10"
    F11 = "F11"
    F12 = "F12"
    Home = "Home"
    Insert = "Insert"
    KeyA = "KeyA"
    KeyB = "KeyB"
    KeyC = "KeyC"
    KeyD = "KeyD"
    KeyE = "KeyE"
    KeyF = "KeyF"
    KeyG = "KeyG"
    KeyH = "KeyH"
    KeyI = "KeyI"
    KeyJ = "KeyJ"
    KeyK = "KeyK"
    KeyL = "KeyL"
    KeyM = "KeyM"
    KeyN = "KeyN"
    KeyO = "KeyO"
    KeyP = "KeyP"
    KeyQ = "KeyQ"
    KeyR = "KeyR"
    KeyS = "KeyS"
    KeyT = "KeyT"
    KeyU = "KeyU"
    KeyV = "KeyV"
    KeyW = "KeyW"
    KeyX = "KeyX"
    KeyY = "KeyY"
    KeyZ = "KeyZ"
    Kp0 = "Kp0"
    Kp1 = "Kp1"
    Kp2 = "Kp2"
    Kp3 = "Kp3"
    Kp4 = "Kp4"
    Kp5 = "Kp5"
    Kp6 = "Kp6"
    Kp7 = "Kp7"
    Kp8 = "Kp8"
    Kp9 = "Kp9"
    KpDecimal = "KpDecimal"
    KpDivide = "KpDivide"
    KpMinus = "KpMinus"
    KpMultiply = "KpMultiply"
    KpPlus = "KpPlus"
    LeftArrow = "LeftArrow"
    LeftBracket = "LeftBracket"
    MetaLeft = "MetaLeft"
    Minus = "Minus"
    Num0 = "Num0"
    Num1 = "Num1"
    Num2 = "Num2"
    Num3 = "Num3"
    Num4 = "Num4"
    Num5 = "Num5"
    Num6 = "Num6"
    Num7 = "Num7"
    Num8 = "Num8"
    Num9 = "Num9"
    NumLock = "NumLock"
    PageDown = "PageDown"
    PageUp = "PageUp"
    Pause = "Pause"
    PrintScreen = "PrintScreen"
    Quote = "Quote"
    Return = "Return"
    RightArrow = "RightArrow"
    RightBracket = "RightBracket"
    ScrollLock = "ScrollLock"
    SemiColon = "SemiColon"
    ShiftLeft = "ShiftLeft"
    ShiftRight = "ShiftRight"
    Slash = "Slash"
    Space = "Space"
    Tab = "Tab"
    UpArrow = "UpArrow"

    def __str__(self) -> str:
        return str(self.value)


ShortcutCallback = Callable[[], None]


class GlobalShortcut:
    def __init__(self, listener_sidecar_path: str):
        self.listener_sidecar_path = listener_sidecar_path
        self.key_state: Dict[str, bool] = {}
        self.shortcuts: Dict[str, ShortcutCallback] = {}
        self._process: Union[subprocess.Popen, None] = None

    def register(self, shortcut: str, callback: ShortcutCallback):
        """注册快捷键，例如 'Ctrl+KeyA'"""
        self.shortcuts[shortcut] = callback

    def unregister(self, shortcut: str):
        """注销快捷键"""
        if shortcut in self.shortcuts:
            del self.shortcuts[shortcut]

    def spawn(self):
        """启动外部侧边进程"""
        try:
            # 启动进程
            self._process = subprocess.Popen(
                [self.listener_sidecar_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,  # 自动处理字符串转换
                bufsize=1,  # 行缓冲
            )

            log.info("Shortcut listener spawned")

            # 启动监听线程，防止阻塞主线程
            thread = threading.Thread(target=self._read_stdout, daemon=True)
            thread.start()

            # 启动错误监听线程
            error_thread = threading.Thread(target=self._read_stderr, daemon=True)
            error_thread.start()

        except Exception as e:
            log.error(f"Failed to spawn shortcut listener: {e}")
            raise

    def _read_stdout(self):
        """读取标准输出并解析 JSON 事件"""
        if not self._process or not self._process.stdout:
            return

        for line in iter(self._process.stdout.readline, ""):
            line = line.strip()
            if not line:
                continue

            try:
                event = json.loads(line)
                event_type = event.get("event")
                key = event.get("key")

                if event_type == "keypress":
                    self.key_state[key] = True
                    self._fire_matching_shortcuts()
                elif event_type == "keyrelease":
                    self.key_state[key] = False

            except json.JSONDecodeError as e:
                log.error(f"Shortcut listener parse error: {e}")

    def _read_stderr(self):
        """读取标准错误输出"""
        if not self._process or not self._process.stderr:
            return
        for line in iter(self._process.stderr.readline, ""):
            log.debug(f"Sidecar Debug: {line.strip()}")

    def _fire_matching_shortcuts(self):
        """检测并触发匹配的快捷键"""
        for shortcut, callback in self.shortcuts.items():
            keys = shortcut.split("+")

            all_pressed = True
            for k in keys:
                # 逻辑兼容：处理修饰键别名
                if k in ("Ctrl", "Control"):
                    pressed = self.key_state.get("ControlLeft") or self.key_state.get(
                        "ControlRight"
                    )
                elif k == "Shift":
                    pressed = self.key_state.get("ShiftLeft") or self.key_state.get(
                        "ShiftRight"
                    )
                elif k == "Alt":
                    pressed = self.key_state.get("Alt") or self.key_state.get("AltGr")
                else:
                    pressed = self.key_state.get(k, False)

                if not pressed:
                    all_pressed = False
                    break

            if all_pressed:
                log.info(f"Shortcut fired: {shortcut}")
                callback()


# 实例化
sidecar_path = os.path.join(os.getcwd(), "sidecar", "node-global-shortcut-win-x86.exe")
global_shortcut = GlobalShortcut(sidecar_path)


def make_shortcut(keys: List[Union[Keys, str]]) -> str:
    return "+".join(str(k) for k in keys)

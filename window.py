import sys
import os

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QLabel,
    QSystemTrayIcon,
    QMenu,
    QVBoxLayout,
    QWidget,
    QPushButton,
)
from PySide6.QtGui import QIcon, QAction
from PySide6.QtCore import Qt, Signal, QObject
from loguru import logger

from pkgs.global_shortcut import global_shortcut, make_shortcut, Keys
from pkgs.settings import get_settings

log = logger.bind(prefix="window")


class AppState:
    def __init__(self):
        self.settings = get_settings()


class ShortcutListener(QObject):
    triggered = Signal()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Web as Agent")
        self.resize(600, 400)

        # 界面布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        self.label = QLabel(
            "Web as Agent Dashboard\n\n快捷键 [Ctrl + Shift + Alt + W] 呼出/隐藏窗口"
        )
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet(
            """
            QLabel {
                font-size: 18px;
                color: #333;
                background-color: #f5f5f5;
                border-radius: 10px;
                padding: 20px;
            }
        """
        )
        layout.addWidget(self.label)

        # 彻底退出按钮
        self.quit_button = QPushButton("彻底退出程序")
        self.quit_button.setCursor(Qt.PointingHandCursor)
        self.quit_button.setStyleSheet(
            """
            QPushButton {
                background-color: #ff4d4f;
                color: white;
                border-radius: 5px;
                padding: 10px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #ff7875;
            }
            QPushButton:pressed {
                background-color: #d9363e;
            }
        """
        )
        self.quit_button.clicked.connect(QApplication.instance().quit)
        layout.addWidget(self.quit_button)

        # 窗口属性
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

    def closeEvent(self, event):
        # 拦截关闭事件，改为隐藏到系统托盘
        event.ignore()
        self.hide()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    app_state = AppState()

    # 托盘图标
    icon_path = os.path.join(os.path.dirname(__file__), "assets", "icon-64.png")
    icon = QIcon(icon_path)

    window = MainWindow()

    # 系统托盘设置
    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip("Web as Agent")

    menu = QMenu()
    show_action = QAction("显示", menu)
    show_action.triggered.connect(window.showNormal)
    show_action.triggered.connect(window.activateWindow)

    quit_action = QAction("退出", menu)
    quit_action.triggered.connect(app.quit)

    menu.addAction(show_action)
    menu.addSeparator()
    menu.addAction(quit_action)

    tray.setContextMenu(menu)
    tray.show()

    # 快捷键监听逻辑
    listener = ShortcutListener()

    def toggle_window():
        if window.isVisible():
            window.hide()
        else:
            window.showNormal()
            window.activateWindow()

    listener.triggered.connect(toggle_window)

    def on_shortcut():
        # 全局快捷键在侧边进程线程中触发，通过信号安全切换到主线程
        logger.info("Shortcut triggered")
        listener.triggered.emit()

    # 启动快捷键监听侧边进程
    global_shortcut.spawn()
    global_shortcut.register(
        make_shortcut([Keys.Ctrl, Keys.Shift, Keys.Alt, Keys.KeyT]), on_shortcut
    )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

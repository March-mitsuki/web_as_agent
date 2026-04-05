import sys
import os
from pathlib import Path

from loguru import logger
from playwright.sync_api import sync_playwright

from pkgs.global_shortcut import global_shortcut, make_shortcut, Keys
from pkgs.config import get_config
from pkgs.task import Task


logger.remove()
logger.add(
    sys.stderr,
    format="[{time}][{extra[prefix]}][ {level: <8} ] {message}",
    level="DEBUG",
)

log = logger.bind(prefix="main")


def main():
    log.info("Attaching to browser...")

    config = get_config()

    global_shortcut.spawn()
    global_shortcut.register(
        make_shortcut([Keys.Control, Keys.Shift, Keys.Alt, Keys.KeyT]),
        lambda: print("Ctrl+Shift+Alt+T pressed"),
    )

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(
            f"http://localhost:{config['chrome_debugger_port']}"
        )

        contexts = browser.contexts
        if not contexts:
            log.error("No browser contexts found.")
            return

        current_ctx = contexts[0]
        pages = current_ctx.pages

        if len(pages) > 0:
            current_page = pages[0]
            log.info(f"已接管现有页面: {current_page.title()}")
        else:
            current_page = current_ctx.new_page()
            log.info("新建了一个页面")

        current_page.goto("https://gemini.google.com/app")
        log.info("Browser attached. Waiting for user login...")

        answer = input("如果已登录，请输入 yes/y 继续，否则请先登录：\n")
        if answer.lower() not in ["yes", "y"]:
            log.info("未登录，退出...")
            return

        task = Task("测试")
        task.send(
            current_ctx,
            prompt="pyqt6里我该如何获取拖动到窗口里的文件呢",
            attachments=[],
        )

    input("Press Enter to exit...")


if __name__ == "__main__":
    main()

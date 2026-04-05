import subprocess
import platform
import sys

from loguru import logger

from pkgs.config import get_config

logger.remove()
logger.add(
    sys.stderr,
    format="[{time}][{extra[prefix]}][ {level: <8} ] {message}",
    level="DEBUG",
)
log = logger.bind(prefix="open-browser")


def main():
    log.info("Starting browser...")

    # 2. 获取配置
    # 注意：这里调用你之前重构好的 get_config 函数
    try:
        config = get_config()
    except Exception as e:
        log.error(f"Failed to load config: {e}")
        return

    # 3. 准备启动参数
    executable = config["chrome_executable_path"]
    args = [
        executable,
        f"--remote-debugging-port={config['chrome_debugger_port']}",
        f"--user-data-dir={config['chrome_profile_path']}",
    ]

    # 4. 启动子进程 (对应 spawn)
    # shell: Windows 下为了处理带空格的路径通常设为 True，类 Unix 系统设为 False
    is_win = platform.system() == "Windows"

    try:
        process = subprocess.Popen(
            args,
            shell=is_win,
            stdout=subprocess.DEVNULL,  # 对应 stdio: "ignore"
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=(
                subprocess.CREATE_NEW_PROCESS_GROUP if is_win else 0
            ),  # 类似 detached
            start_new_session=not is_win,  # 类 Unix 下脱离终端会话
        )

        # 在 Node.js 中 browser.unref() 让父进程可以独立于子进程退出
        # 在 Python 中，Popen 默认就是非阻塞的，只要不调用 process.wait() 即可

        log.info("Browser started.")

    except Exception as e:
        log.error(f"Error launching browser: {e}")


if __name__ == "__main__":
    main()

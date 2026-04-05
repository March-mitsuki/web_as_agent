import json
import os
from pathlib import Path
from typing import TypedDict


# 使用 TypedDict 定义配置文件的结构（类似于 TypeScript 的 type）
class Config(TypedDict):
    chrome_executable_path: str
    chrome_debugger_port: int
    chrome_profile_path: str


def get_config() -> Config:
    # 获取当前工作目录下的 config.json 路径
    # process.cwd() 在 Python 中对应 os.getcwd()
    config_path = Path(os.getcwd()) / "config.json"

    # 读取并解析 JSON
    with open(config_path, "r", encoding="utf-8") as f:
        config: Config = json.load(f)

    # 转换路径为绝对路径并返回
    # .resolve() 相当于 path.resolve()
    return {
        **config,
        "chrome_executable_path": str(Path(config["chrome_executable_path"]).resolve()),
        "chrome_profile_path": str(Path(config["chrome_profile_path"]).resolve()),
    }

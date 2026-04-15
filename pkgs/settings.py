"""
settings 指的是用户层面的一些设置
"""

import os
from pathlib import Path
import json
from typing import TypedDict


class Settings(TypedDict):
    workspaces: list[Workspace]


default_settings: Settings = {"workspaces": []}


class Workspace(TypedDict):
    path: str
    name: str


def get_settings() -> Settings:
    # 获取当前工作目录下的 settings.json 路径
    settings_path = Path(os.getcwd()) / "settings.json"

    if settings_path.exists():
        # 读取并解析 JSON
        with open(settings_path, "r", encoding="utf-8") as f:
            settings: Settings = json.load(f)
        return settings
    else:
        # 创建默认的 settings.json
        with open(settings_path, "w", encoding="utf-8") as f:
            json.dump(default_settings, f, indent=4)
        return default_settings

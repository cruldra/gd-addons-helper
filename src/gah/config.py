"""配置管理模块"""

import json
from pathlib import Path
from typing import Any, Optional


class ConfigManager:
    """管理GAH的配置文件"""
    
    def __init__(self, config_dir: Optional[Path] = None) -> None:
        """初始化配置管理器
        
        Args:
            config_dir: 配置目录路径,默认为 ~/.gah
        """
        if config_dir is None:
            config_dir = Path.home() / ".gah"
        
        self.config_dir = config_dir
        self.config_path = config_dir / "config.json"
        self.data: dict[str, Any] = {}
        
        self._load()
    
    def _load(self) -> None:
        """加载配置文件"""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.data = {}
        else:
            self.data = {}
    
    def save(self) -> None:
        """保存配置文件"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项
        
        支持点号分隔的嵌套键,如 "godot.path"
        """
        keys = key.split(".")
        value = self.data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """设置配置项
        
        支持点号分隔的嵌套键,如 "godot.path"
        """
        keys = key.split(".")
        target = self.data
        
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        
        target[keys[-1]] = value
        self.save()
    
    def delete(self, key: str) -> None:
        """删除配置项"""
        keys = key.split(".")
        target = self.data
        
        for k in keys[:-1]:
            if isinstance(target, dict) and k in target:
                target = target[k]
            else:
                return
        
        if isinstance(target, dict) and keys[-1] in target:
            del target[keys[-1]]
            self.save()

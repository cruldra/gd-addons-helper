"""插件管理模块"""

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from git import Repo, InvalidGitRepositoryError


@dataclass
class PluginInfo:
    """插件信息数据类"""
    name: str
    version: str = "1.0.0"
    description: str = ""
    author: str = ""
    category: str = "Tools"
    godot_version: str = "4.2"
    license: str = "MIT"
    repo_url: str = ""
    script: str = ""
    commit_hash: str = ""
    dependencies: list[str] = field(default_factory=list)


class PluginManager:
    """管理插件的复制、配置和文件生成"""
    
    # Godot Asset Library 分类列表
    CATEGORIES = [
        "2D Tools",
        "3D Tools", 
        "Animation",
        "Audio",
        "Editor Tools",
        "Games",
        "GUI",
        "Input",
        "Misc",
        "Network",
        "Particles",
        "Physics",
        "Shaders",
        "Templates",
        "Tools",
        "Visual Effects",
    ]
    
    def __init__(self, plugin_source_path: Path) -> None:
        """
        Args:
            plugin_source_path: 插件源目录路径
        """
        self.source_path = plugin_source_path.resolve()
        self.plugin_name = self.source_path.name
        self._repo: Optional[Repo] = None
        
        # 尝试获取git仓库
        try:
            self._repo = Repo(self.source_path, search_parent_directories=True)
        except InvalidGitRepositoryError:
            pass
    
    def collect_info(
        self,
        name: Optional[str] = None,
        version: Optional[str] = None,
        description: Optional[str] = None,
        author: Optional[str] = None,
        category: str = "Tools",
        godot_version: str = "4.2",
        license: str = "MIT",
    ) -> PluginInfo:
        """收集插件信息
        
        从现有配置文件、git信息或用户输入中收集
        """
        # 尝试读取现有的plugin.cfg
        existing_cfg = self._read_existing_config()
        
        # 确定插件名称
        plugin_name = name or existing_cfg.get("name") or self.plugin_name
        # 转换为适合显示的格式
        plugin_name = plugin_name.replace("_", " ").title()
        
        # 确定版本
        plugin_version = version or existing_cfg.get("version")
        if not plugin_version and self._repo:
            # 尝试从git tag获取版本
            plugin_version = self._get_version_from_git()
        plugin_version = plugin_version or "1.0.0"
        
        # 确定描述
        plugin_description = description or existing_cfg.get("description")
        if not plugin_description:
            plugin_description = f"A {category.lower()} plugin for Godot {godot_version}"
        
        # 确定作者
        plugin_author = author or existing_cfg.get("author")
        if not plugin_author and self._repo:
            plugin_author = self._get_author_from_git()
        plugin_author = plugin_author or "Anonymous"
        
        # 确定脚本路径
        script = existing_cfg.get("script", "")
        
        # 获取最新提交哈希
        commit_hash = self._get_commit_hash_from_git() or ""
        
        return PluginInfo(
            name=plugin_name,
            version=plugin_version,
            description=plugin_description,
            author=plugin_author,
            category=category,
            godot_version=godot_version,
            license=license,
            script=script,
            commit_hash=commit_hash,
        )
    
    def _get_commit_hash_from_git(self) -> Optional[str]:
        """从git获取最新提交哈希"""
        if not self._repo:
            return None
        
        try:
            return self._repo.head.commit.hexsha
        except Exception:
            pass
        
        return None
    
    def _read_existing_config(self) -> dict:
        """读取现有的plugin.cfg文件"""
        plugin_cfg = self.source_path / "plugin.cfg"
        if not plugin_cfg.exists():
            return {}
        
        config = {}
        try:
            content = plugin_cfg.read_text(encoding="utf-8")
            
            # 解析plugin.cfg格式
            for line in content.splitlines():
                line = line.strip()
                if "=" in line and not line.startswith(";") and not line.startswith("["):
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip().strip('"')
                    config[key] = value
        except Exception:
            pass
        
        return config
    
    def _get_version_from_git(self) -> Optional[str]:
        """从git标签获取版本号"""
        if not self._repo:
            return None
        
        try:
            # 获取最近的标签
            tags = sorted(self._repo.tags, key=lambda t: t.commit.committed_datetime)
            if tags:
                latest_tag = str(tags[-1])
                # 去掉v前缀
                return latest_tag.lstrip("v")
        except Exception:
            pass
        
        return None
    
    def _get_author_from_git(self) -> Optional[str]:
        """从git配置获取作者"""
        if not self._repo:
            return None
        
        try:
            # 尝试获取git user.name
            value = self._repo.config_reader().get_value("user", "name")
            return str(value) if value else None
        except Exception:
            pass
        
        return None
    
    def get_git_remote_url(self) -> Optional[str]:
        """获取GitHub远程仓库URL"""
        if not self._repo:
            return None
        
        try:
            origin = self._repo.remote("origin")
            url = origin.url
            
            # 转换为HTTPS URL
            if url.startswith("git@github.com:"):
                # SSH格式: git@github.com:username/repo.git
                url = url.replace("git@github.com:", "https://github.com/")
            
            if url.endswith(".git"):
                url = url[:-4]
            
            return url
        except Exception:
            pass
        
        return None
    
    def prepare_for_publish(
        self,
        project_path: Path,
        plugin_info: PluginInfo,
    ) -> None:
        """准备插件发布文件
        
        Args:
            project_path: 目标项目路径
            plugin_info: 插件信息
        """
        # 1. 复制插件到目标项目
        target_addon_dir = project_path / "addons" / self.plugin_name
        if target_addon_dir.exists():
            shutil.rmtree(target_addon_dir)
        
        shutil.copytree(self.source_path, target_addon_dir, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "*.pyc", ".DS_Store"
        ))
        
        # 2. 生成/更新plugin.cfg
        self._write_plugin_cfg(target_addon_dir, plugin_info)
        
        # 3. 生成README.md
        self._write_readme(project_path, plugin_info)
        
        # 4. 生成LICENSE
        self._write_license(project_path, plugin_info)
        
        # 5. 生成示例icon.png占位符(如果需要)
        self._create_icon_placeholder(project_path)
    
    def _write_plugin_cfg(self, addon_dir: Path, plugin_info: PluginInfo) -> None:
        """写入plugin.cfg文件"""
        plugin_cfg = addon_dir / "plugin.cfg"
        
        # 安全处理描述文本
        description = plugin_info.description.replace('"', '\\"')
        
        content = f"""[plugin]

name="{plugin_info.name}"
description="{description}"
author="{plugin_info.author}"
version="{plugin_info.version}"
script="{plugin_info.script}"
"""
        
        plugin_cfg.write_text(content, encoding="utf-8")
    
    def _write_readme(self, project_path: Path, plugin_info: PluginInfo) -> None:
        """生成README.md文件"""
        readme = project_path / "README.md"
        
        content = f"""# {plugin_info.name}

{plugin_info.description}

## 安装

1. 下载并解压本插件
2. 将 `addons/{self.plugin_name}` 文件夹复制到你的 Godot 项目的 `addons/` 目录下
3. 在 Godot 编辑器中,进入 **项目 > 项目设置 > 插件**
4. 找到 "{plugin_info.name}" 并点击启用

## 使用方法

[在这里添加使用说明]

## 兼容性

- Godot 版本: {plugin_info.godot_version}+
- 许可证: {plugin_info.license}

## 作者

{plugin_info.author}

---

*本插件使用 [GAH](https://github.com/cruldra/gd-addons-helper) 发布*
"""
        
        readme.write_text(content, encoding="utf-8")
    
    def _write_license(self, project_path: Path, plugin_info: PluginInfo) -> None:
        """生成LICENSE文件"""
        license_file = project_path / "LICENSE"
        
        year = "2024"  # 可以使用datetime获取当前年份
        author = plugin_info.author
        
        if plugin_info.license.upper() == "MIT":
            content = f"""MIT License

Copyright (c) {year} {author}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
        elif plugin_info.license.upper() in ["APACHE", "APACHE-2.0", "APACHE 2.0"]:
            content = f"""                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

Copyright {year} {author}

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""
        else:
            content = f"""{plugin_info.license} License

Copyright (c) {year} {author}

[Add your license text here]
"""
        
        license_file.write_text(content, encoding="utf-8")
    
    def _create_icon_placeholder(self, project_path: Path) -> None:
        """创建icon.png占位符(如果需要)"""
        icon_path = project_path / "icon.png"
        
        if icon_path.exists():
            return
        
        # 创建一个简单的SVG图标作为占位符
        svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <rect width="256" height="256" fill="#478cbf"/>
  <text x="128" y="148" font-family="Arial, sans-serif" font-size="120" font-weight="bold" text-anchor="middle" fill="white">G</text>
</svg>"""
        
        # 保存SVG(用户可以用Godot或图像编辑器替换)
        svg_path = project_path / "icon.svg"
        svg_path.write_text(svg_content, encoding="utf-8")
        
        # 注意:实际发布前用户应该将SVG转换为PNG
        # 这里我们只是创建一个占位符

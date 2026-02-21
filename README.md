# GAH - Godot Addons Helper

**Godot插件发布助手** - 自动化Godot Asset Library发布流程

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## ✨ 功能

- 🔧 **插件打包**: 自动创建符合Godot Asset Library规范的发布项目
- 📝 **自动生成文件**: 生成README.md、LICENSE、plugin.cfg等必要文件
- 🌐 **自动提交**: 使用Playwright自动填写并提交Godot Asset Library表单
- 🔗 **Git集成**: 自动提取git信息(作者、版本、远程仓库URL)
- 🚀 **快速发布**: 在真实项目中开发,一键发布到资产库

## 📦 安装

### 方式一: 使用 uv tool install (推荐)

```bash
# 从 PyPI 安装
uv tool install gd-addons-helper

# 从 GitHub 安装最新版
uv tool install git+https://github.com/yourusername/gd-addons-helper

# 本地开发安装
uv tool install -e .
```

### 方式二: 使用 pip

```bash
pip install gd-addons-helper
```

### 方式三: 从源码运行

```bash
git clone https://github.com/yourusername/gd-addons-helper
cd gd-addons-helper
uv sync
uv run python -m gah --help
```

## 🚀 快速开始

### 1. 初始化配置

```bash
# 交互式配置
gah init

# 或指定Godot路径
gah init --godot "C:\Program Files\Godot\Godot.exe"
```

### 2. 检查环境

```bash
gah status
```

### 3. 发布插件

在你的Godot项目目录中:

```bash
# 发布 addons/my_plugin 目录下的插件
gah publish addons/my_plugin

# 带参数发布
gah publish addons/my_plugin \
  --name "My Plugin" \
  --version "1.0.0" \
  --description "A useful plugin" \
  --author "Your Name"
```

## 📖 工作流程

### 问题: 传统发布流程的痛点

在真实项目中开发插件很方便,但发布时却很麻烦:
1. ❌ 需要创建新的Godot项目
2. ❌ 手动复制插件文件
3. ❌ 手动编写README、LICENSE
4. ❌ 打开浏览器手动填写表单

### 解决方案: GAH 的工作流程

```
┌─────────────────────────────────────────────────────────────────┐
│  1. 开发阶段                                                    │
│     在真实 Godot 项目中开发、测试插件                           │
│     项目结构:                                                   │
│     my_game_project/                                            │
│     ├── addons/                                                 │
│     │   └── my_plugin/        ← 你的插件                        │
│     │       ├── plugin.cfg                                      │
│     │       └── ...                                             │
│     └── project.godot                                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. 运行 GAH                                                    │
│     $ gah publish addons/my_plugin                              │
│                                                                  │
│     GAH 自动执行:                                                │
│     ✓ 在 ~/.gah/projects/my_plugin 创建空 Godot 项目           │
│     ✓ 复制插件文件                                               │
│     ✓ 生成 README.md (基于模板)                                 │
│     ✓ 生成 LICENSE (默认 MIT)                                   │
│     ✓ 更新 plugin.cfg (提取 git 信息)                           │
│     ✓ 创建 .gitignore                                           │
│     ✓ 打开浏览器并填写表单                                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. 确认提交                                                    │
│     检查表单内容 → 点击提交按钮 → 等待审核通过 🎉               │
└─────────────────────────────────────────────────────────────────┘
```

## 🛠️ 命令参考

### 基础命令

```bash
gah --version              # 显示版本
gah --help                 # 显示帮助
```

### 配置管理

```bash
gah init                   # 初始化配置 (交互式)
gah init --godot <path>    # 指定 Godot 路径
gah config                 # 显示当前配置
gah status                 # 检查环境状态
```

### 发布插件

```bash
# 基本用法
gah publish <插件路径>

# 完整参数
gah publish addons/my_plugin \
  --name "My Plugin" \
  --version "1.0.0" \
  --description "插件描述" \
  --author "Your Name" \
  --category "Tools" \
  --godot-version "4.2" \
  --repo "https://github.com/username/repo"

# 干运行 (只生成文件,不实际发布)
gah publish addons/my_plugin --dry-run

# 跳过浏览器自动提交
gah publish addons/my_plugin --skip-browser
```

## ⚙️ 配置

配置文件位置: `~/.gah/config.json`

```json
{
  "godot": {
    "path": "/path/to/godot"
  },
  "github": {
    "username": "yourname"
  },
  "plugin": {
    "default_author": "Your Name",
    "default_license": "MIT"
  }
}
```

## 📋 发布前检查清单

- [ ] 插件功能已测试通过
- [ ] 已创建 GitHub 仓库
- [ ] 已推送代码到远程
- [ ] 已打版本标签 (如 v1.0.0)
- [ ] 已准备图标 (icon.png, 推荐 256x256)
- [ ] 使用 `--dry-run` 测试生成

## 📚 文档

- [完整使用指南](docs/GUIDE.md)

## 🧩 依赖

- Python >= 3.10
- Godot Engine 4.x
- Chromium 浏览器 (Playwright 自动安装)

## 📝 许可证

MIT License

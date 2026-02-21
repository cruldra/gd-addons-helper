# GAH 完整使用指南

## 目录

1. [安装](#安装)
2. [快速开始](#快速开始)
3. [工作流程](#工作流程)
4. [命令详解](#命令详解)
5. [配置说明](#配置说明)
6. [最佳实践](#最佳实践)
7. [故障排除](#故障排除)

---

## 安装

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

---

## 快速开始

### 1. 初始化配置

```bash
# 交互式配置
gah init

# 或指定参数
gah init --godot "C:\Program Files\Godot\Godot.exe"
```

### 2. 检查环境

```bash
gah status
```

### 3. 发布插件

假设你在 Godot 项目中开发了一个插件 `addons/batch_renamer`:

```bash
gah publish addons/batch_renamer \
  --name "Batch Renamer" \
  --version "1.0.0" \
  --description "批量重命名场景节点的工具" \
  --author "Your Name"
```

---

## 工作流程

### 传统方式的痛点

1. 在真实项目中开发插件 ✅
2. 创建新的 Godot 项目用于发布 ❌
3. 复制插件文件 ❌
4. 手动编写 README、LICENSE ❌
5. 打开浏览器手动填写表单 ❌

### GAH 的工作流程

```
┌─────────────────────────────────────────────────────────────────┐
│  1. 开发阶段                                                     │
│     在真实 Godot 项目中开发、测试插件                            │
│     项目结构:                                                    │
│     my_game_project/                                             │
│     ├── addons/                                                  │
│     │   └── my_plugin/        ← 你的插件                        │
│     │       ├── plugin.cfg                                       │
│     │       └── ...                                              │
│     └── project.godot                                            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. 准备发布                                                     │
│     $ gah publish addons/my_plugin                              │
│                                                                  │
│     GAH 自动执行:                                                │
│     ✓ 在 ~/.gah/projects/my_plugin 创建空 Godot 项目            │
│     ✓ 复制插件文件                                               │
│     ✓ 生成 README.md (基于模板)                                 │
│     ✓ 生成 LICENSE (默认 MIT)                                   │
│     ✓ 更新 plugin.cfg (提取 git 信息)                           │
│     ✓ 创建 .gitignore                                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. 自动提交                                                     │
│     ✓ 打开浏览器                                                 │
│     ✓ 导航到 Godot Asset Library                                │
│     ✓ 检测/等待登录                                              │
│     ✓ 自动填写表单                                               │
│     ✓ 等待用户确认提交                                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 命令详解

### `gah init`

初始化 GAH 配置。

```bash
# 交互式配置
gah init

# 指定参数
gah init --godot /path/to/godot --github-token ghp_xxxxx

# 参数说明
  --godot TEXT        Godot 可执行文件路径
  --github-token TEXT GitHub 个人访问令牌
```

### `gah publish`

发布插件到 Godot Asset Library。

```bash
# 基本用法
gah publish <插件路径>

# 完整用法
gah publish addons/my_plugin \
  --name "My Plugin" \
  --version "1.0.0" \
  --description "插件描述" \
  --author "Your Name" \
  --category "Tools" \
  --godot-version "4.2" \
  --repo "https://github.com/username/repo" \
  --dry-run \
  --skip-browser

# 参数说明
  插件路径               插件目录路径 (必需)
  --name, -n TEXT       插件显示名称
  --version, -v TEXT    版本号 (如 1.0.0)
  --description, -d TEXT 插件描述
  --author, -a TEXT     作者名
  --category, -c TEXT   分类 (默认: Tools)
  --godot-version TEXT  支持的 Godot 版本 (默认: 4.2)
  --repo, -r TEXT       GitHub 仓库 URL
  --dry-run             仅生成文件,不实际发布
  --skip-browser        跳过浏览器自动提交
```

### `gah config`

显示当前配置。

```bash
gah config
```

### `gah status`

检查环境状态。

```bash
gah status
```

---

## 配置说明

配置文件位置: `~/.gah/config.json`

```json
{
  "godot": {
    "path": "/path/to/godot"
  },
  "github": {
    "username": "yourname",
    "token": "ghp_xxxxx"
  },
  "plugin": {
    "default_author": "Your Name",
    "default_license": "MIT"
  }
}
```

### 配置项说明

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `godot.path` | Godot 可执行文件路径 | `"C:\\Program Files\\Godot\\Godot.exe"` |
| `github.username` | GitHub 用户名 | `"johndoe"` |
| `github.token` | GitHub Personal Access Token | `"ghp_..."` |
| `plugin.default_author` | 默认插件作者 | `"John Doe"` |
| `plugin.default_license` | 默认开源协议 | `"MIT"` |

---

## 最佳实践

### 1. 插件开发阶段

在真实项目中开发插件的好处:

```
my_game_project/
├── addons/
│   └── my_plugin/          ← 插件代码
├── scenes/                  ← 测试场景
└── project.godot           ← 真实项目配置
```

- 可以实时测试插件功能
- 使用真实项目数据验证
- 无需切换项目

### 2. 版本管理

```bash
# 开发新版本前打 tag
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0

# GAH 会自动提取最新 tag 作为版本号
gah publish addons/my_plugin
```

### 3. README 模板

GAH 会自动生成基础 README.md，你应该在此基础上补充:

```markdown
# 插件名称

## 功能特性

- 特性 1
- 特性 2

## 安装

1. 复制到 addons/ 目录
2. 在项目设置中启用

## 使用方法

### 基本用法

```gdscript
# 示例代码
```

### 高级用法

...

## 截图/GIF

[添加展示动图]

## 更新日志

### v1.0.0

- 初始发布
```

### 4. 发布前检查清单

- [ ] 插件功能已测试通过
- [ ] 已创建 GitHub 仓库
- [ ] 已推送代码到远程
- [ ] 已打版本标签 (如 v1.0.0)
- [ ] 已准备图标 (icon.png, 推荐 256x256)
- [ ] README.md 已完善
- [ ] 使用 `--dry-run` 测试生成

---

## 故障排除

### 问题 1: 找不到 Godot

**错误信息:**
```
✗ Godot: 未找到
```

**解决方案:**
```bash
# 方式 1: 设置 PATH 环境变量
export PATH="/path/to/godot:$PATH"

# 方式 2: 使用 gah init 指定路径
gah init --godot "/path/to/godot"
```

### 问题 2: 浏览器无法自动登录

**情况:** 浏览器打开但未自动填写登录信息

**解决方案:**
GAH 设计为半自动流程，需要你:
1. 在打开的浏览器窗口中手动登录 Godot 账户
2. 登录完成后 GAH 会自动继续

或使用 `--skip-browser` 跳过自动提交，手动填写表单。

### 问题 3: 表单填写不完整

**情况:** 某些字段未正确填写

**原因:** Godot Asset Library 网站结构可能更新

**解决方案:**
1. 手动补充缺失信息
2. 向 GAH 项目报告问题，我们会更新选择器

### 问题 4: 插件复制后无法使用

**检查:**
```bash
# 使用 --dry-run 查看生成的项目
gah publish addons/my_plugin --dry-run

# 检查目录结构
ls -la ~/.gah/projects/my_plugin/addons/my_plugin/
```

**常见问题:**
- `plugin.cfg` 中的 `script` 路径是否正确
- 依赖文件是否完整复制

---

## 示例: 完整发布流程

假设你在开发一个批量重命名工具:

```bash
# 1. 初始化 GAH
gah init --godot "C:\Program Files\Godot\Godot.exe"

# 2. 检查环境
gah status

# 3. 干运行测试
gah publish addons/batch_renamer \
  --name "Batch Renamer" \
  --version "1.0.0" \
  --dry-run

# 检查生成的文件
ls -la ~/.gah/projects/batch_renamer/

# 4. 正式发布
gah publish addons/batch_renamer \
  --name "Batch Renamer" \
  --version "1.0.0" \
  --description "批量重命名场景节点的工具" \
  --author "Your Name" \
  --category "Editor Tools"

# 5. 在浏览器中确认提交
# (浏览器会自动打开,检查表单后点击提交)

# 6. 等待审核通过 🎉
```

---

## 更新日志

### v0.1.0

- 初始发布
- 支持插件自动打包
- 支持浏览器自动表单填写
- 支持 Git 信息自动提取

---

## 贡献

欢迎提交 Issue 和 PR!

## 许可证

MIT License

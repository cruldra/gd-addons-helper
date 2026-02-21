"""GAH - Godot Addons Helper CLI

主命令行界面
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from gah.config import ConfigManager
from gah.github_manager import GitHubManager
from gah.godot import GodotManager
from gah.plugin import PluginManager
from gah.publisher import AssetLibraryPublisher


console = Console()

app = typer.Typer(
    name="gah",
    help="Godot插件发布助手 - 自动化Godot Asset Library发布流程",
    no_args_is_help=True,
    add_completion=False,
)


@app.command(name="init")
def init_config(
    godot_path: Optional[str] = typer.Option(
        None, "--godot", "-g", help="Godot可执行文件路径"
    ),
    github_token: Optional[str] = typer.Option(
        None, "--github-token", help="GitHub个人访问令牌"
    ),
    openai_api_key: Optional[str] = typer.Option(
        None, "--openai-api-key", help="OpenAI API Key (已弃用，现使用 Playwright 直接填写)"
    ),
    openrouter_api_key: Optional[str] = typer.Option(
        None, "--openrouter-api-key", help="OpenRouter API Key (已弃用)"
    ),
    godot_username: Optional[str] = typer.Option(
        None, "--godot-username", help="Godot资产库用户名"
    ),
    godot_password: Optional[str] = typer.Option(
        None, "--godot-password", help="Godot资产库密码"
    ),
) -> None:
    """初始化GAH配置"""
    config = ConfigManager()
    
    console.print(Panel.fit(
        "[bold blue]GAH 配置初始化[/bold blue]",
        border_style="blue"
    ))
    
    if godot_path:
        config.set("godot.path", godot_path)
        console.print(f"[green]✓[/green] Godot路径: {godot_path}")
    
    if github_token:
        config.set("github.token", github_token)
        console.print("[green]✓[/green] GitHub Token已保存")
    
    if openai_api_key:
        config.set("openai.api_key", openai_api_key)
        console.print("[green]✓[/green] OpenAI API Key已保存")
    
    if openrouter_api_key:
        config.set("openrouter.api_key", openrouter_api_key)
        console.print("[green]✓[/green] OpenRouter API Key已保存")
    
    if godot_username:
        config.set("godot.username", godot_username)
        console.print("[green]✓[/green] Godot用户名已保存")
    
    if godot_password:
        config.set("godot.password", godot_password)
        console.print("[green]✓[/green] Godot密码已保存")
    
    # 如果没有提供参数，进行交互式配置
    if not any([godot_path, github_token, openai_api_key, openrouter_api_key, godot_username, godot_password]):
        _interactive_init(config)
    
    console.print("\n[green]配置已保存到:[/green]", config.config_path)


def _interactive_init(config: ConfigManager) -> None:
    """交互式配置"""
    console.print("\n[bold]请配置以下选项 (直接回车跳过):[/bold]\n")
    
    godot_path = typer.prompt("Godot可执行文件路径", default="")
    if godot_path:
        config.set("godot.path", godot_path)
    
    github_username = typer.prompt("GitHub用户名", default="")
    if github_username:
        config.set("github.username", github_username)
    
    default_author = typer.prompt("默认插件作者名", default=github_username or "")
    if default_author:
        config.set("plugin.default_author", default_author)
    
    default_license = typer.prompt("默认开源协议", default="MIT")
    if default_license:
        config.set("plugin.default_license", default_license)
    
    # Godot 资产库登录配置
    console.print("\n[bold]Godot 资产库登录配置 (用于自动填写表单):[/bold]")
    godot_username = typer.prompt("Godot资产库用户名", default=config.get("godot.username", ""))
    if godot_username:
        config.set("godot.username", godot_username)
    
    godot_password = typer.prompt("Godot资产库密码", default=config.get("godot.password", ""), hide_input=True)
    if godot_password:
        config.set("godot.password", godot_password)
    
    # API Key 配置已弃用，跳过
    pass


@app.command(name="publish")
def publish_plugin(
    plugin_path: Path = typer.Argument(
        ..., help="插件目录路径 (相对于当前项目)"
    ),
    name: Optional[str] = typer.Option(
        None, "--name", "-n", help="插件名称"
    ),
    version: Optional[str] = typer.Option(
        None, "--version", "-v", help="插件版本号 (如 1.0.0)"
    ),
    description: Optional[str] = typer.Option(
        None, "--description", "-d", help="插件描述"
    ),
    author: Optional[str] = typer.Option(
        None, "--author", "-a", help="插件作者"
    ),
    category: str = typer.Option(
        "Tools", "--category", "-c", help="插件分类"
    ),
    godot_version: str = typer.Option(
        "4.2", "--godot-version", help="支持的Godot版本"
    ),
    repo_url: Optional[str] = typer.Option(
        None, "--repo", "-r", help="GitHub仓库URL"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="仅生成文件,不实际发布"
    ),
    skip_browser: bool = typer.Option(
        False, "--skip-browser", help="跳过浏览器自动提交"
    ),
    auto_create_repo: bool = typer.Option(
        True, "--auto-create-repo/--no-auto-create-repo", help="自动创建 GitHub 仓库"
    ),
    private_repo: bool = typer.Option(
        False, "--private", help="创建私有仓库 (默认公开)"
    ),
) -> None:
    """发布插件到Godot Asset Library"""
    
    console.print(Panel.fit(
        f"[bold blue]GAH - 发布插件[/bold blue]\n"
        f"[dim]目标: {plugin_path}[/dim]",
        border_style="blue"
    ))
    
    config = ConfigManager()
    
    # 1. 验证插件路径
    if not plugin_path.exists():
        console.print(f"[red]✗ 错误: 插件路径不存在: {plugin_path}[/red]")
        raise typer.Exit(1)
    
    plugin_manager = PluginManager(plugin_path)
    
    # 2. 收集插件信息
    console.print("\n[bold cyan]步骤 1/5:[/bold cyan] 收集插件信息...")
    plugin_info = plugin_manager.collect_info(
        name=name,
        version=version,
        description=description,
        author=author or config.get("plugin.default_author"),
        category=category,
        godot_version=godot_version,
    )
    
    console.print(f"  [green]✓[/green] 插件名称: {plugin_info.name}")
    console.print(f"  [green]✓[/green] 版本: {plugin_info.version}")
    console.print(f"  [green]✓[/green] 作者: {plugin_info.author}")
    
    # 3. 创建发布项目
    console.print("\n[bold cyan]步骤 2/5:[/bold cyan] 创建发布项目...")
    godot_manager = GodotManager(config)
    project_path = godot_manager.create_project(plugin_info.name)
    console.print(f"  [green]✓[/green] 项目创建: {project_path}")
    
    # 4. 准备插件文件
    console.print("\n[bold cyan]步骤 3/5:[/bold cyan] 准备插件文件...")
    plugin_manager.prepare_for_publish(
        project_path=project_path,
        plugin_info=plugin_info,
    )
    console.print(f"  [green]✓[/green] 插件文件已复制")
    console.print(f"  [green]✓[/green] README.md 已生成")
    console.print(f"  [green]✓[/green] LICENSE 已生成")
    console.print(f"  [green]✓[/green] plugin.cfg 已更新")
    
    if dry_run:
        console.print(f"\n[yellow]⚠ 干运行模式 - 项目已生成在: {project_path}[/yellow]")
        console.print("[dim]请检查生成的文件,然后手动发布或重新运行不加 --dry-run[/dim]")
        return
    
    # 5. Git操作
    console.print("\n[bold cyan]步骤 4/5:[/bold cyan] 准备Git仓库...")
    
    # 检测项目目录是否已经是 git 仓库
    is_git_repo = (project_path / ".git").exists()
    detected_repo_url = None
    repo_exists = False
    
    if is_git_repo:
        console.print("  [green]✓[/green] 检测到已存在的 Git 仓库")
        detected_repo_url = plugin_manager.get_git_remote_url()
        if detected_repo_url:
            console.print(f"  [green]✓[/green] 远程仓库地址: {detected_repo_url}")
            repo_url = detected_repo_url
            repo_exists = True
    
    if not repo_url:
        repo_url = detected_repo_url
    
    if repo_exists:
        console.print(f"  [green]✓[/green] 使用现有远程仓库: {repo_url}")
        console.print("  [dim]跳过仓库创建和推送步骤[/dim]")
    elif repo_url:
        console.print(f"  [green]✓[/green] 使用远程仓库: {repo_url}")
    elif auto_create_repo:
        # 自动创建 GitHub 仓库
        console.print("  [dim]自动创建 GitHub 仓库...[/dim]")
        
        github_manager = GitHubManager(config.data)
        
        # 检查 gh CLI
        if not github_manager.is_gh_installed():
            console.print("  [yellow]![/yellow] 未检测到 GitHub CLI (gh)")
            console.print("  [dim]安装指南: https://cli.github.com/[/dim]")
            console.print("  [dim]或使用 --no-auto-create-repo 手动提供仓库 URL[/dim]")
            
            # 回退到手动输入
            repo_url = typer.prompt("请输入GitHub仓库URL (如 https://github.com/username/repo) 或按 Ctrl+C 取消")
        elif not github_manager.is_authenticated():
            console.print("  [yellow]![/yellow] GitHub CLI 未登录")
            console.print("  [dim]请先运行: gh auth login[/dim]")
            
            # 回退到手动输入
            repo_url = typer.prompt("请输入GitHub仓库URL (如 https://github.com/username/repo) 或按 Ctrl+C 取消")
        else:
            # 生成仓库名 (使用插件名称的蛇形命名)
            import re
            repo_name = re.sub(r'[^a-zA-Z0-9]+', '_', plugin_info.name.lower()).strip('_')
            
            success, repo_url = github_manager.create_repo(
                repo_name=repo_name,
                description=plugin_info.description,
                private=private_repo,
                project_path=project_path,
            )
            
            if not success:
                console.print("  [red]✗[/red] 自动创建仓库失败")
                repo_url = typer.prompt("请输入GitHub仓库URL (如 https://github.com/username/repo) 或按 Ctrl+C 取消")
            else:
                console.print(f"  [green]✓[/green] 仓库创建成功: {repo_url}")
                
                # 创建 tag 和 release
                github_manager.create_tag_and_release(
                    project_path=project_path,
                    version=plugin_info.version,
                    description=f"Release {plugin_info.version}",
                )
    else:
        console.print("  [yellow]![/yellow] 未检测到GitHub仓库 (已禁用自动创建)")
        repo_url = typer.prompt("请输入GitHub仓库URL (如 https://github.com/username/repo)")
    
    if not repo_url:
        console.print("[red]✗ 错误: 未提供仓库URL[/red]")
        raise typer.Exit(1)
    
    # 6. 浏览器自动提交
    if not skip_browser:
        console.print("\n[bold cyan]步骤 5/5:[/bold cyan] 自动提交到Godot Asset Library...")
        publisher = AssetLibraryPublisher(config)
        
        try:
            success = publisher.publish(
                plugin_info=plugin_info,
                repo_url=repo_url,
                icon_path=project_path / "icon.png",
            )
            if success:
                console.print("\n[bold green]🎉 插件发布成功![/bold green]")
                console.print(f"[dim]资产库URL: https://godotengine.org/asset-library/asset/...[/dim]")
            else:
                console.print("\n[yellow]⚠ 自动提交未完成,请手动完成剩余步骤[/yellow]")
        except Exception as e:
            console.print(f"\n[red]✗ 自动提交失败: {e}[/red]")
            console.print("[dim]您可以访问 https://godotengine.org/asset-library/asset 手动提交[/dim]")
    else:
        console.print("\n[bold cyan]步骤 5/5:[/bold cyan] [dim]已跳过浏览器提交[/dim]")
        console.print(f"\n[green]✓[/green] 项目已准备就绪: {project_path}")
        console.print("[dim]请访问 https://godotengine.org/asset-library/asset 手动提交[/dim]")


@app.command(name="config")
def show_config() -> None:
    """显示当前配置"""
    config = ConfigManager()
    
    console.print(Panel.fit(
        "[bold blue]GAH 当前配置[/bold blue]",
        border_style="blue"
    ))
    
    if not config.config_path.exists():
        console.print("[yellow]⚠ 未找到配置文件[/yellow]")
        console.print("[dim]运行 'gah init' 创建配置[/dim]")
        return
    
    console.print(f"[dim]配置文件路径:[/dim] {config.config_path}\n")
    
    for key, value in config.data.items():
        if isinstance(value, dict):
            console.print(f"[bold]{key}:[/bold]")
            for sub_key, sub_value in value.items():
                display_value = sub_value if "token" not in sub_key.lower() else "***"
                console.print(f"  {sub_key}: {display_value}")
        else:
            display_value = value if "token" not in key.lower() else "***"
            console.print(f"{key}: {display_value}")


@app.command(name="status")
def check_status() -> None:
    """检查环境状态"""
    config = ConfigManager()
    godot_manager = GodotManager(config)
    
    console.print(Panel.fit(
        "[bold blue]GAH 环境状态检查[/bold blue]",
        border_style="blue"
    ))
    
    # 检查Godot
    godot_path = godot_manager.find_godot()
    if godot_path:
        console.print(f"[green]✓[/green] Godot: {godot_path}")
        version = godot_manager.get_version()
        if version:
            console.print(f"  [dim]版本: {version}[/dim]")
    else:
        console.print("[red]✗[/red] Godot: 未找到")
        console.print("  [dim]提示: 运行 'gah init --godot <path>' 设置路径[/dim]")
    
    # 检查配置文件
    if config.config_path.exists():
        console.print(f"[green]✓[/green] 配置文件: {config.config_path}")
    else:
        console.print("[yellow]![/yellow] 配置文件: 未创建")
    
    # 检查工作目录
    work_dir = Path.home() / ".gah"
    if work_dir.exists():
        console.print(f"[green]✓[/green] 工作目录: {work_dir}")
    else:
        console.print(f"[dim]- 工作目录: {work_dir} (将在首次发布时创建)[/dim]")


@app.command(name="version")
def show_version():
    """显示版本信息"""
    from gah import __version__
    console.print(f"[bold blue]GAH[/bold blue] version [green]{__version__}[/green]")


def main():
    """CLI入口点"""
    import sys
    # 处理 --version 和 -v 参数
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        from gah import __version__
        console.print(f"[bold blue]GAH[/bold blue] version [green]{__version__}[/green]")
        return
    app()


if __name__ == "__main__":
    main()

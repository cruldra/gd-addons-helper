"""发布模块 - 使用 Playwright 自动提交到 Godot Asset Library

使用 Playwright 直接通过选择器定位并填写表单
"""

import asyncio
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.prompt import Confirm

from gah.config import ConfigManager
from gah.plugin import PluginInfo

console = Console()


class AssetLibraryPublisher:
    """Godot Asset Library 自动发布器 - 使用 Playwright"""
    
    ASSET_LIBRARY_URL: str = "https://godotengine.org/asset-library/asset"
    SUBMIT_URL: str = "https://godotengine.org/asset-library/asset/submit"
    LOGIN_URL: str = "https://godotengine.org/asset-library/login"
    
    def __init__(self, config: ConfigManager) -> None:
        self.config: ConfigManager = config
    
    def publish(
        self,
        plugin_info: PluginInfo,
        repo_url: str,
        icon_path: Optional[Path] = None,
    ) -> bool:
        """发布插件到 Godot Asset Library (同步入口)"""
        return asyncio.run(self._publish_async(plugin_info, repo_url, icon_path))
    
    async def _publish_async(
        self,
        plugin_info: PluginInfo,
        repo_url: str,
        icon_path: Optional[Path] = None,
    ) -> bool:
        """异步发布插件"""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            console.print("[red]✗[/red] 缺少依赖: playwright")
            console.print("[dim]请运行: uv add playwright[/dim]")
            return False
        
        # 获取 Godot 资产库凭据
        godot_username = self.config.get("godot.username")
        godot_password = self.config.get("godot.password")
        
        if not godot_username or not godot_password:
            console.print("\n[yellow]![/yellow] 未配置 Godot 资产库用户名或密码")
            console.print("[dim]建议运行 'gah init' 进行配置，以便自动登录[/dim]")
            if not Confirm.ask("\n是否继续手动登录并填写？", default=True):
                return False
        
        # 构建图标 URL
        icon_url = ""
        if icon_path and icon_path.exists():
            repo_parts = repo_url.replace("https://github.com/", "").strip("/").split("/")
            if len(repo_parts) >= 2:
                username_github, repo = repo_parts[0], repo_parts[1]
                icon_url = f"https://raw.githubusercontent.com/{username_github}/{repo}/v{plugin_info.version}/icon.png"

        console.print(f"  [dim]正在启动浏览器 (Playwright)...[/dim]")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False) # 使用有头模式以便用户检查
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # 1. 登录
                if godot_username and godot_password:
                    console.print(f"  [dim]正在登录 Godot Asset Library...[/dim]")
                    await page.goto(self.LOGIN_URL)
                    await page.fill("#login-form-username", str(godot_username))
                    await page.fill("#login-form-password", str(godot_password))
                    await page.click("button[type='submit'].btn-primary")
                    # 等待登录完成，通常会跳转
                    await page.wait_for_url(lambda url: "/login" not in url)
                
                # 2. 进入提交页面
                console.print(f"  [dim]正在填写资产信息...[/dim]")
                await page.goto(self.SUBMIT_URL)
                
                # 3. 填写表单 (基于用户提供的选择器)
                # 资产名称
                await page.fill("#title", plugin_info.name)
                
                # 描述
                await page.fill("#description", plugin_info.description)
                
                # 分类
                await page.select_option("#category", label=plugin_info.category)
                
                # License
                await page.select_option("#license", label=plugin_info.license)
                
                # 仓库主机
                await page.select_option("#download_provider", label="GitHub")
                
                # 仓库地址
                await page.fill("#browse", repo_url)
                
                # 最小 godot 版本 (用户要求选 4.1)
                # 优先使用插件信息的版本，如果没有则使用 4.1
                godot_ver = plugin_info.godot_version if plugin_info.godot_version else "4.1"
                try:
                    await page.select_option("#godot_version", label=godot_ver)
                except Exception:
                    # 如果 label 匹配失败，尝试直接选 4.1
                    await page.select_option("#godot_version", label="4.1")
                
                # 资产版本
                await page.fill("#version", plugin_info.version)
                
                # Download Commit/URL
                # 优先使用提交哈希，因为资产库不再支持标签或分支
                commit_val = plugin_info.commit_hash or f"v{plugin_info.version}"
                if not plugin_info.commit_hash:
                    console.print(f"  [yellow]![/yellow] 未能自动获取提交哈希，将使用版本号: {commit_val}")
                else:
                    console.print(f"  [dim]使用提交哈希: {commit_val[:8]}...[/dim]")
                await page.fill("#commit", commit_val)
                
                # Icon URL
                if icon_url:
                    await page.fill("#icon", icon_url)
                
                console.print(f"[green]✓[/green] 表单填写完成")
                console.print("\n[bold yellow]请检查浏览器中的表单内容，确认无误后点击提交按钮[/bold yellow]")
                console.print("[dim]提示: 提交按钮的选择器是 #submit[/dim]")
                console.print("[dim]完成后在终端按回车键关闭浏览器并继续...[/dim]")
                
                # 阻塞直到用户在终端按回车
                await asyncio.get_event_loop().run_in_executor(None, input)
                
                return True
                
            except Exception as e:
                console.print(f"[red]✗[/red] 自动化填写失败: {e}")
                console.print("[dim]你可以访问 https://godotengine.org/asset-library/asset 手动提交[/dim]")
                # 发生错误时也保持浏览器打开一段时间供检查
                await asyncio.sleep(5)
                return False
            finally:
                await browser.close()


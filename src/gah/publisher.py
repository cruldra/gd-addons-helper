"""发布模块 - 自动提交到Godot Asset Library

使用Playwright实现浏览器自动化
"""

from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout
from rich.console import Console

from gah.config import ConfigManager
from gah.plugin import PluginInfo


console = Console()


class AssetLibraryPublisher:
    """Godot Asset Library自动发布器"""
    
    ASSET_LIBRARY_URL = "https://godotengine.org/asset-library/asset"
    SUBMIT_URL = "https://godotengine.org/asset-library/asset/submit"
    
    # Godot版本选项映射
    GODOT_VERSIONS = {
        "3.0": "3.0",
        "3.1": "3.1",
        "3.2": "3.2",
        "3.3": "3.3",
        "3.4": "3.4",
        "3.5": "3.5",
        "4.0": "4.0",
        "4.1": "4.1",
        "4.2": "4.2",
        "4.3": "4.3",
        "4.4": "4.4",
    }
    
    # 分类映射
    CATEGORIES = {
        "2D Tools": 1,
        "3D Tools": 2,
        "Animation": 3,
        "Audio": 4,
        "Editor Tools": 5,
        "Games": 6,
        "GUI": 7,
        "Input": 8,
        "Misc": 9,
        "Network": 10,
        "Particles": 11,
        "Physics": 12,
        "Shaders": 13,
        "Templates": 14,
        "Tools": 15,
        "Visual Effects": 16,
    }
    
    def __init__(self, config: ConfigManager) -> None:
        self.config = config
        self._playwright = None
        self._browser = None
    
    def publish(
        self,
        plugin_info: PluginInfo,
        repo_url: str,
        icon_path: Optional[Path] = None,
        headless: bool = False,
    ) -> bool:
        """发布插件到Godot Asset Library
        
        Args:
            plugin_info: 插件信息
            repo_url: GitHub仓库URL
            icon_path: 图标文件路径
            headless: 是否使用无头模式(默认False以让用户看到操作)
            
        Returns:
            是否成功提交
        """
        with sync_playwright() as p:
            # 启动浏览器
            browser = p.chromium.launch(
                headless=headless,
                slow_mo=100,  # 减慢操作以便观察
            )
            
            try:
                context = browser.new_context(
                    viewport={"width": 1280, "height": 800}
                )
                page = context.new_page()
                
                console.print("  [dim]正在打开Godot Asset Library...[/dim]")
                
                # 1. 打开资产库
                page.goto(self.ASSET_LIBRARY_URL)
                page.wait_for_load_state("networkidle")
                
                # 2. 检查是否已登录
                if not self._check_login(page):
                    console.print("  [yellow]![/yellow] 需要登录Godot账户")
                    console.print("  [dim]请在打开的浏览器窗口中完成登录...[/dim]")
                    
                    if not self._wait_for_login(page):
                        console.print("  [red]✗[/red] 登录超时或失败")
                        return False
                
                console.print("  [green]✓[/green] 已登录")
                
                # 3. 导航到提交页面
                console.print("  [dim]导航到提交页面...[/dim]")
                page.goto(self.SUBMIT_URL)
                page.wait_for_load_state("networkidle")
                
                # 4. 填写表单
                console.print("  [dim]正在填写表单...[/dim]")
                self._fill_form(page, plugin_info, repo_url, icon_path)
                
                console.print("  [green]✓[/green] 表单已填写")
                
                # 5. 等待用户确认提交
                console.print("\n  [bold yellow]请检查表单内容,确认无误后:[/bold yellow]")
                console.print("  1. 手动点击页面上的 'Submit' 按钮")
                console.print("  2. 或者关闭浏览器取消提交")
                console.print("\n  [dim]等待提交完成...[/dim]")
                
                # 等待页面跳转或用户关闭
                try:
                    # 等待一段时间看是否会跳转到成功页面
                    page.wait_for_url("**/asset/**", timeout=30000)
                    console.print("  [green]✓[/green] 检测到提交成功!")
                    return True
                except PlaywrightTimeout:
                    console.print("  [yellow]![/yellow] 等待超时,请手动确认提交状态")
                    return False
                
            finally:
                if not headless:
                    console.print("  [dim]按任意键关闭浏览器...[/dim]")
                    input()
                browser.close()
    
    def _check_login(self, page: Page) -> bool:
        """检查用户是否已登录"""
        try:
            # 检查是否存在登录按钮或用户菜单
            # 如果页面有"Submit Asset"链接且可点击,说明已登录
            submit_link = page.locator('a[href="/asset-library/asset/submit"]')
            return submit_link.is_visible(timeout=2000)
        except PlaywrightTimeout:
            return False
    
    def _wait_for_login(self, page: Page, timeout: int = 120000) -> bool:
        """等待用户完成登录
        
        Args:
            page: Playwright页面
            timeout: 超时时间(毫秒)
            
        Returns:
            是否成功登录
        """
        # 点击登录按钮
        try:
            login_link = page.locator('a[href*="login"], a:has-text("Login"), a:has-text("Sign in")').first
            if login_link.is_visible(timeout=5000):
                login_link.click()
        except PlaywrightTimeout:
            pass
        
        # 等待登录完成(通过检测提交链接是否出现)
        try:
            page.wait_for_selector('a[href="/asset-library/asset/submit"]', timeout=timeout)
            return True
        except PlaywrightTimeout:
            return False
    
    def _fill_form(
        self,
        page: Page,
        plugin_info: PluginInfo,
        repo_url: str,
        icon_path: Optional[Path],
    ) -> None:
        """填写提交表单"""
        
        # Asset Name
        page.fill('input[name="title"], input#title, input[placeholder*="Asset name"]', plugin_info.name)
        
        # Category
        category_value = self.CATEGORIES.get(plugin_info.category, 15)  # 默认Tools
        page.select_option('select[name="category_id"], select#category_id', str(category_value))
        
        # Godot Version
        godot_ver = self._map_godot_version(plugin_info.godot_version)
        page.select_option('select[name="godot_version"], select#godot_version', godot_ver)
        
        # Version String
        page.fill('input[name="version_string"], input#version_string', plugin_info.version)
        
        # Repository Provider (GitHub)
        page.select_option('select[name="repo_provider"], select#repo_provider', 'GitHub')
        
        # Repository URL
        page.fill('input[name="repo_url"], input#repo_url', repo_url)
        
        # Download Commit or Tag
        # 尝试提取tag或分支
        tag = f"v{plugin_info.version}"
        page.fill('input[name="commit"], input#commit', tag)
        
        # Icon URL (可选)
        if icon_path and icon_path.exists():
            # 构建GitHub raw URL
            raw_url = self._build_raw_icon_url(repo_url, icon_path.name)
            if raw_url:
                page.fill('input[name="icon_url"], input#icon_url', raw_url)
        
        # Description
        page.fill('textarea[name="description"], textarea#description', plugin_info.description)
        
        # License
        page.select_option('select[name="license"], select#license', plugin_info.license)
        
        # Cost (免费)
        page.select_option('select[name="cost"], select#cost', 'CC0')  # 或 'MIT' 等
    
    def _map_godot_version(self, version: str) -> str:
        """映射Godot版本到选项值"""
        # 提取主版本号,如 "4.2.1" -> "4.2"
        parts = version.split(".")
        if len(parts) >= 2:
            major_minor = f"{parts[0]}.{parts[1]}"
            return self.GODOT_VERSIONS.get(major_minor, "4.2")
        return "4.2"
    
    def _build_raw_icon_url(self, repo_url: str, icon_filename: str = "icon.png") -> Optional[str]:
        """构建GitHub raw文件URL"""
        try:
            parsed = urlparse(repo_url)
            if parsed.netloc != "github.com":
                return None
            
            # 提取用户和仓库名
            path_parts = parsed.path.strip("/").split("/")
            if len(path_parts) >= 2:
                user, repo = path_parts[0], path_parts[1]
                # 构建raw URL (假设tag是v1.0.0格式)
                return f"https://raw.githubusercontent.com/{user}/{repo}/v{{version}}/{icon_filename}"
            
            return None
        except Exception:
            return None


class HeadlessPublisher(AssetLibraryPublisher):
    """无头发布器(用于CI/CD)"""
    
    def publish_with_credentials(
        self,
        plugin_info: PluginInfo,
        repo_url: str,
        credentials: dict,
        icon_path: Optional[Path] = None,
    ) -> bool:
        """无头模式发布(需要预先提供登录凭证)
        
        Args:
            plugin_info: 插件信息
            repo_url: GitHub仓库URL
            credentials: 包含username和password的字典
            icon_path: 图标文件路径
            
        Returns:
            是否成功提交
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            
            try:
                context = browser.new_context()
                page = context.new_page()
                
                # 登录流程
                page.goto(self.ASSET_LIBRARY_URL)
                self._perform_login(page, credentials)
                page.wait_for_load_state("networkidle")
                
                # 继续提交流程
                page.goto(self.SUBMIT_URL)
                self._fill_form(page, plugin_info, repo_url, icon_path)
                
                # 提交表单
                page.click('button[type="submit"], input[type="submit"]')
                
                # 等待成功提示
                page.wait_for_selector(".alert-success, .success-message", timeout=10000)
                
                return True
                
            except Exception as e:
                console.print(f"  [red]✗[/red] 发布失败: {e}")
                return False
            finally:
                browser.close()
    
    def _perform_login(self, page: Page, credentials: dict) -> None:
        """执行登录"""
        page.click('a[href*="login"]')
        page.fill('input[name="username"], input#username', credentials["username"])
        page.fill('input[name="password"], input#password', credentials["password"])
        page.click('button[type="submit"], input[type="submit"]')
        page.wait_for_load_state("networkidle")

"""发布模块 - 使用 browser-use 自动提交到 Godot Asset Library

使用 browser-use 让 AI 自动填写表单，支持 OpenAI 和 OpenRouter
"""

import asyncio
import os
from pathlib import Path
from typing import Optional, Tuple

from rich.console import Console
from rich.prompt import Confirm

from gah.config import ConfigManager
from gah.plugin import PluginInfo

console = Console()


class AssetLibraryPublisher:
    """Godot Asset Library 自动发布器 - 使用 browser-use"""
    
    ASSET_LIBRARY_URL = "https://godotengine.org/asset-library/asset"
    SUBMIT_URL = "https://godotengine.org/asset-library/asset/submit"
    
    # OpenRouter 基础 URL
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
    
    def __init__(self, config: ConfigManager) -> None:
        self.config = config
    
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
            from browser_use import Agent, Browser, ChatOpenAI
        except ImportError as e:
            console.print(f"[red]✗[/red] 缺少依赖: {e}")
            console.print("[dim]请运行: uv add browser-use[/dim]")
            return False
        
        # 获取 API key 和配置
        api_key, base_url, model, provider = self._get_api_config()
        
        if not api_key:
            console.print("\n[yellow]![/yellow] 需要提供 API Key 来使用 browser-use")
            console.print("[dim]你可以:[/dim]")
            console.print("  1. 运行 'gah init --openai-api-key your-key' 配置 OpenAI")
            console.print("  2. 运行 'gah init --openrouter-api-key your-key' 配置 OpenRouter")
            console.print("  3. 设置环境变量: export OPENAI_API_KEY=your-key 或 OPENROUTER_API_KEY=your-key")
            console.print("  4. 使用 --skip-browser 跳过自动提交，手动填写表单")
            
            if not Confirm.ask("\n是否继续手动提交？", default=True):
                return False
            
            console.print("\n[dim]请手动访问: https://godotengine.org/asset-library/asset/submit[/dim]\n")
            return False
        
        # 设置环境变量
        if provider == "openrouter":
            os.environ["OPENAI_API_KEY"] = api_key
            os.environ["OPENAI_BASE_URL"] = self.OPENROUTER_BASE_URL
        else:
            os.environ["OPENAI_API_KEY"] = api_key
            if base_url:
                os.environ["OPENAI_BASE_URL"] = base_url
        
        console.print(f"  [dim]正在启动浏览器代理 (使用 {provider})...[/dim]")
        
        try:
            browser = Browser()
            
            # 构建任务描述
            task = self._build_task(plugin_info, repo_url, icon_path)
            
            console.print(f"  [dim]任务: 自动填写 Godot Asset Library 表单...[/dim]")
            
            # 创建 LLM
            # browser-use 的 ChatOpenAI 通过环境变量读取配置
            llm = ChatOpenAI(model=model)
            
            agent = Agent(
                task=task,
                llm=llm,
                browser=browser,
            )
            
            console.print("  [dim]正在自动填写表单，请稍候... (不要关闭浏览器)[/dim]")
            
            # 运行 agent
            result = await agent.run()
            
            if result:
                console.print(f"[green]✓[/green] 表单填写完成")
                console.print("\n[bold yellow]请检查浏览器中的表单内容，确认无误后点击提交按钮[/bold yellow]")
                console.print("[dim]完成后按回车键继续...[/dim]")
                input()
                return True
            else:
                console.print("[yellow]![/yellow] 表单填写可能未完成")
                return False
                
        except Exception as e:
            console.print(f"[red]✗[/red] 浏览器自动化失败: {e}")
            console.print("[dim]你可以访问 https://godotengine.org/asset-library/asset 手动提交[/dim]")
            return False
    
    def _get_api_config(self) -> Tuple[Optional[str], Optional[str], str, str]:
        """获取 API 配置
        
        按优先级检查:
        1. 环境变量 OPENAI_API_KEY / OPENROUTER_API_KEY
        2. 配置文件中的 openai.api_key / openrouter.api_key
        3. .env 文件
        
        Returns:
            (api_key, base_url, model, provider)
        """
        # 1. 检查 OpenAI 环境变量
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return api_key, None, "gpt-4o-mini", "openai"
        
        # 2. 检查 OpenRouter 环境变量
        api_key = os.getenv("OPENROUTER_API_KEY")
        if api_key:
            # OpenRouter 支持免费模型，比如 openai/gpt-4o-mini
            model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
            return api_key, self.OPENROUTER_BASE_URL, model, "openrouter"
        
        # 3. 检查配置文件 - OpenAI
        api_key = self.config.get("openai.api_key")
        if api_key:
            return api_key, None, "gpt-4o-mini", "openai"
        
        # 4. 检查配置文件 - OpenRouter
        api_key = self.config.get("openrouter.api_key")
        if api_key:
            model = self.config.get("openrouter.model", "openai/gpt-4o-mini")
            return api_key, self.OPENROUTER_BASE_URL, model, "openrouter"
        
        # 5. 检查 .env 文件
        try:
            from pathlib import Path
            env_path = Path.cwd() / ".env"
            if env_path.exists():
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("OPENAI_API_KEY="):
                            return line.split("=", 1)[1].strip('"\''), None, "gpt-4o-mini", "openai"
                        elif line.startswith("OPENROUTER_API_KEY="):
                            key = line.split("=", 1)[1].strip('"\'')
                            model = "openai/gpt-4o-mini"
                            return key, self.OPENROUTER_BASE_URL, model, "openrouter"
        except Exception:
            pass
        
        return None, None, "", ""
    
    def _build_task(
        self,
        plugin_info: PluginInfo,
        repo_url: str,
        icon_path: Optional[Path] = None,
    ) -> str:
        """构建 browser-use 任务描述"""
        
        # 构建图标 URL
        icon_url = ""
        if icon_path and icon_path.exists():
            repo_parts = repo_url.replace("https://github.com/", "").strip("/").split("/")
            if len(repo_parts) >= 2:
                username, repo = repo_parts[0], repo_parts[1]
                icon_url = f"https://raw.githubusercontent.com/{username}/{repo}/v{plugin_info.version}/icon.png"
        
        task = f"""Go to {self.SUBMIT_URL} and fill in the Godot Asset Library submission form with these exact values:

1. Asset Name: {plugin_info.name}
2. Category: {plugin_info.category}
3. Godot Version: {plugin_info.godot_version}
4. Version String: {plugin_info.version}
5. Repository Provider: GitHub
6. Repository URL: {repo_url}
7. Download Commit or Tag: v{plugin_info.version}"""
        
        if icon_url:
            task += f"\n8. Icon URL: {icon_url}"
        
        task += f"""
9. Description: {plugin_info.description}
10. License: {plugin_info.license}

Instructions:
1. Navigate to {self.SUBMIT_URL}
2. Fill each field one by one with the values listed above
3. For dropdown menus, click and select the correct option
4. For text fields, clear any existing content and type the new value
5. Wait for each field to be filled before moving to the next
6. When ALL fields are filled, STOP and mark the task as complete
7. DO NOT click the Submit button
8. DO NOT refresh or navigate to any other page

IMPORTANT: Once all fields are filled, simply stop and indicate success. The user will manually review and submit the form."""
        
        return task

"""GitHub 仓库管理模块

自动创建 GitHub 仓库并推送代码
"""

import subprocess
from pathlib import Path
from typing import Optional

from rich.console import Console

console = Console()


class GitHubManager:
    """管理 GitHub 仓库的创建和推送"""
    
    def __init__(self, config: dict) -> None:
        self.config = config
        self.username = config.get("github", {}).get("username")
    
    def is_gh_installed(self) -> bool:
        """检查是否安装了 GitHub CLI"""
        try:
            result = subprocess.run(
                ["gh", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def is_authenticated(self) -> bool:
        """检查是否已经认证 GitHub CLI"""
        try:
            result = subprocess.run(
                ["gh", "auth", "status"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def create_repo(
        self,
        repo_name: str,
        description: str = "",
        private: bool = False,
        project_path: Optional[Path] = None,
    ) -> tuple[bool, str]:
        """创建 GitHub 仓库并推送代码
        
        Args:
            repo_name: 仓库名称
            description: 仓库描述
            private: 是否为私有仓库
            project_path: 项目路径，如果提供则自动推送
            
        Returns:
            (是否成功, 仓库URL)
        """
        # 检查 gh CLI
        if not self.is_gh_installed():
            console.print("[red]✗[/red] 未检测到 GitHub CLI (gh)")
            console.print("[dim]请先安装: https://cli.github.com/[/dim]")
            return False, ""
        
        # 检查认证
        if not self.is_authenticated():
            console.print("[yellow]![/yellow] 请先登录 GitHub CLI")
            console.print("[dim]运行: gh auth login[/dim]")
            return False, ""
        
        # 获取用户名
        try:
            result = subprocess.run(
                ["gh", "api", "user", "-q", ".login"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                username = result.stdout.strip()
            else:
                username = self.username
        except Exception:
            username = self.username
        
        if not username:
            console.print("[red]✗[/red] 无法获取 GitHub 用户名")
            return False, ""
        
        # 如果提供了项目路径，先初始化 git 仓库
        if project_path:
            self._ensure_git_repo(project_path)
        
        # 检查仓库是否已存在
        repo_url = f"https://github.com/{username}/{repo_name}"
        
        try:
            result = subprocess.run(
                ["gh", "repo", "view", f"{username}/{repo_name}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                console.print(f"[yellow]![/yellow] 仓库已存在: {repo_url}")
                # 不要在这里推送，由调用方决定是否推送
                return True, repo_url
        except Exception:
            pass
        
        # 创建仓库
        console.print(f"[dim]正在创建 GitHub 仓库: {repo_name}...[/dim]")
        
        try:
            cmd = [
                "gh", "repo", "create",
                repo_name,
                "--description", description or f"Godot plugin: {repo_name}",
                "--source", str(project_path) if project_path else ".",
                "--remote", "origin",
                "--push",
            ]
            
            if not private:
                cmd.append("--public")
            else:
                cmd.append("--private")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(project_path) if project_path else None,
            )
            
            if result.returncode == 0:
                console.print(f"[green]✓[/green] 仓库创建成功: {repo_url}")
                return True, repo_url
            else:
                console.print(f"[red]✗[/red] 创建失败: {result.stderr}")
                return False, ""
                
        except subprocess.TimeoutExpired:
            console.print("[red]✗[/red] 创建仓库超时")
            return False, ""
        except Exception as e:
            console.print(f"[red]✗[/red] 创建出错: {e}")
            return False, ""
    
    def create_tag_and_release(
        self,
        project_path: Path,
        version: str,
        description: str = "",
    ) -> bool:
        """创建 Git tag 和 Release
        
        Args:
            project_path: 项目路径
            version: 版本号 (如 "1.0.0")
            description: 发布说明
            
        Returns:
            是否成功
        """
        tag = f"v{version}"
        
        # 检查 tag 是否已存在
        try:
            result = subprocess.run(
                ["git", "tag", "-l", tag],
                cwd=str(project_path),
                capture_output=True,
                text=True,
            )
            if result.returncode == 0 and tag in result.stdout:
                console.print(f"  [dim]Tag {tag} 已存在，跳过创建[/dim]")
                return True
        except Exception:
            pass
        
        try:
            # 创建 tag
            subprocess.run(
                ["git", "tag", "-a", tag, "-m", f"Release {tag}"],
                cwd=str(project_path),
                check=True,
            )
            
            # 推送 tag
            subprocess.run(
                ["git", "push", "origin", tag],
                cwd=str(project_path),
                check=True,
            )
            
            console.print(f"[green]✓[/green] Tag 创建成功: {tag}")
            
            # 创建 GitHub Release (使用 gh CLI)
            try:
                result = subprocess.run(
                    [
                        "gh", "release", "create", tag,
                        "--title", tag,
                        "--notes", description or f"Release {tag}",
                    ],
                    cwd=str(project_path),
                    capture_output=True,
                    text=True,
                )
                
                if result.returncode == 0:
                    console.print(f"[green]✓[/green] Release 创建成功")
                
                return True
                
            except Exception:
                # 即使没有创建 release，tag 也已经创建成功
                return True
                
        except subprocess.CalledProcessError as e:
            console.print(f"[yellow]![/yellow] 创建 tag 失败: {e}")
            return False

    def _ensure_git_repo(self, project_path: Path) -> bool:
        """确保项目目录是 git 仓库
        
        Args:
            project_path: 项目路径
            
        Returns:
            是否成功
        """
        git_dir = project_path / ".git"
        
        if git_dir.exists():
            return True
        
        console.print(f"  [dim]初始化 git 仓库...[/dim]")
        
        try:
            # 初始化 git 仓库
            subprocess.run(
                ["git", "init"],
                cwd=str(project_path),
                check=True,
                capture_output=True,
            )
            
            # 配置 git 用户信息（使用 GitHub 用户名或默认值）
            username = self.username or "GAH User"
            email = f"{username}@users.noreply.github.com"
            
            subprocess.run(
                ["git", "config", "user.name", username],
                cwd=str(project_path),
                check=True,
                capture_output=True,
            )
            
            subprocess.run(
                ["git", "config", "user.email", email],
                cwd=str(project_path),
                check=True,
                capture_output=True,
            )
            
            # 添加所有文件并提交
            subprocess.run(
                ["git", "add", "."],
                cwd=str(project_path),
                check=True,
                capture_output=True,
            )
            
            subprocess.run(
                ["git", "commit", "-m", "Initial commit"],
                cwd=str(project_path),
                check=True,
                capture_output=True,
            )
            
            console.print(f"  [green]✓[/green] Git 仓库初始化完成")
            return True
            
        except subprocess.CalledProcessError as e:
            console.print(f"  [yellow]![/yellow] Git 初始化失败: {e}")
            return False

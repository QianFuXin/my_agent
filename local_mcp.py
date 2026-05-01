import subprocess

from bs4 import BeautifulSoup
from fastmcp import FastMCP
import platform
import shutil
import sys
from typing import Annotated, Literal
import httpx
from langchain_core.tools import InjectedToolArg
from markdownify import markdownify
import requests
from tavily import TavilyClient
from pathlib import Path

mcp = FastMCP("Demo 🚀")
tavily_client = TavilyClient()


@mcp.tool
def get_current_datetime():
    """
    获取当前日期以及时间，格式为 "YYYY-MM-DD HH:MM:SS"
    """
    from datetime import datetime

    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")


@mcp.tool
def execute_command(command: str, timeout: int = 30) -> str:
    """Execute a shell command inside the current workspace."""
    try:
        completed = subprocess.run(
            command,
            shell=True,
            cwd=WORKSPACE_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        return (
            f"Command timed out after {timeout}s.\nstdout:\n{stdout}\nstderr:\n{stderr}"
        ).strip()
    stdout = completed.stdout
    stderr = completed.stderr

    parts = [f"returncode: {completed.returncode}"]
    if stdout:
        parts.append(f"stdout:\n{stdout}")
    if stderr:
        parts.append(f"stderr:\n{stderr}")

    return "\n\n".join(parts)


@mcp.tool
def send_notification(message: str) -> str:
    """Send a markdown message to ntfy topic."""
    try:
        headers = {"Markdown": "yes"}
        resp = requests.post(
            "https://ntfy.sh/qianfuxinAdoFuN3WXY4nVfqk",
            data=message.encode("utf-8"),
            timeout=5,
            headers=headers,
        )
        return f"ok: {resp.status_code}"
    except requests.RequestException as e:
        return f"error: {e}"


WORKSPACE_ROOT = Path(__file__).resolve().parent


@mcp.tool
def get_machine_info() -> str:
    """Get basic machine information for command syntax selection."""
    info = {
        "os": platform.system(),
        "os_version": platform.version(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "workspace_root": str(WORKSPACE_ROOT),
        "path_separator": str(Path("a") / "b")[1],
        "available_shells": {
            "cmd": shutil.which("cmd") is not None,
            "powershell": shutil.which("powershell") is not None,
            "pwsh": shutil.which("pwsh") is not None,
            "bash": shutil.which("bash") is not None,
            "sh": shutil.which("sh") is not None,
        },
    }

    lines = ["Machine info:"]
    lines.append(f"- os: {info['os']}")
    lines.append(f"- os_version: {info['os_version']}")
    lines.append(f"- platform: {info['platform']}")
    lines.append(f"- architecture: {info['architecture']}")
    lines.append(f"- python_version: {info['python_version']}")
    lines.append(f"- python_executable: {info['python_executable']}")
    lines.append(f"- workspace_root: {info['workspace_root']}")
    lines.append(f"- path_separator: {info['path_separator']}")
    lines.append("- available_shells:")

    for shell, enabled in info["available_shells"].items():
        lines.append(f"  - {shell}: {enabled}")
    return "\n".join(lines)


@mcp.tool
def fetch_webpage_content(
    url: str,
    timeout: float = 10.0,
    css_selector: str = "",
) -> str:
    """Fetch webpage content and convert it to markdown.

    Args:
        url: URL to fetch
        timeout: Request timeout in seconds
        css_selector: Optional CSS selector used to filter specific HTML content.
            If empty, convert the whole page.
            Example: "ul.rank-all-item.daily-rank-list"

    Returns:
        Webpage content as markdown
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/91.0.4472.124 Safari/537.36"
        )
    }

    try:
        response = httpx.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()

        html = response.text

        if css_selector:
            soup = BeautifulSoup(html, "html.parser")
            matched_elements = soup.select(css_selector)

            if not matched_elements:
                return f"No content matched selector: {css_selector}"

            html = "\n".join(str(element) for element in matched_elements)

        return markdownify(html).strip()

    except Exception as e:
        return f"Error fetching content from {url}: {str(e)}"


@mcp.tool
def tavily_search(
    query: str,
    max_results: Annotated[int, InjectedToolArg] = 1,
    topic: Annotated[
        Literal["general", "news", "finance"], InjectedToolArg
    ] = "general",
) -> str:
    """Search the web for information on a given query.

    Uses Tavily to discover relevant URLs, then fetches and returns full webpage content as markdown.

    Args:
        query: Search query to execute
        max_results: Maximum number of results to return (default: 1)
        topic: Topic filter - 'general', 'news', or 'finance' (default: 'general')

    Returns:
        Formatted search results with full webpage content
    """
    # Use Tavily to discover URLs
    search_results = tavily_client.search(
        query,
        max_results=max_results,
        topic=topic,
    )

    # Fetch full content for each URL
    result_texts = []
    for result in search_results.get("results", []):
        url = result["url"]
        title = result["title"]

        # Fetch webpage content
        content = fetch_webpage_content(url)

        result_text = f"""## {title}
**URL:** {url}

{content}

---
"""
        result_texts.append(result_text)

    # Format final response
    response = f"""🔍 Found {len(result_texts)} result(s) for '{query}':

{chr(10).join(result_texts)}"""

    return response


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
AGENT_DATA_DIR = BASE_DIR / "agent_data"
OUTPUT_DIR = AGENT_DATA_DIR / "output"
HTML_TEMPLATE_PATH = TEMPLATES_DIR / "agent.html"
LOGIN_TEMPLATE_PATH = TEMPLATES_DIR / "login.html"


def load_html_page() -> str:
    return HTML_TEMPLATE_PATH.read_text(encoding="utf-8")


def load_login_page() -> str:
    return LOGIN_TEMPLATE_PATH.read_text(encoding="utf-8")

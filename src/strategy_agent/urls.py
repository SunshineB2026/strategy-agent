"""Rules for which links the crawler may follow."""

import re
from urllib.parse import parse_qsl, urljoin, urlsplit, urlunsplit

DEFAULT_PORTS = {"http": 80, "https": 443}

FILE_EXTENSIONS = (
    ".pdf .zip .gz .tar .exe .dmg .msi .apk .doc .docx .xls .xlsx .ppt .pptx .csv .json .xml "
    ".jpg .jpeg .png .gif .svg .webp .ico .mp3 .mp4 .webm .mov .css .js .txt"
).split()

# Opening one of these could end a session or change data, even with a plain link.
RISKY_WORDS = re.compile(
    r"(^|[^a-z])(log-?_?out|sign-?_?out|log-?_?off|delete|remove|unsubscribe|destroy|deactivate)"
    r"([^a-z]|$)",
    re.IGNORECASE,
)


def normalise(url: str, base: str = "") -> str | None:
    """Return one standard form of a web address, or None if it is not one."""
    try:
        parts = urlsplit(urljoin(base, url.strip()))
        host, port = parts.hostname, parts.port
    except ValueError:
        return None
    if parts.scheme not in DEFAULT_PORTS or not host:
        return None
    if ":" in host:
        host = f"[{host}]"
    netloc = host if port in (None, DEFAULT_PORTS[parts.scheme]) else f"{host}:{port}"
    # "#/orders" is a separate screen in some single-page apps. "#top" is the same page.
    fragment = parts.fragment if parts.fragment.startswith(("/", "!/")) else ""
    return urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, fragment))


def same_site(a: str, b: str) -> bool:
    """True if both addresses are on the same host. "www." makes no difference."""

    def key(url: str) -> tuple[str, int | None]:
        parts = urlsplit(url)
        port = parts.port if parts.port not in DEFAULT_PORTS.values() else None
        return (parts.hostname or "").removeprefix("www."), port

    return key(a) == key(b)


def skip_reason(url: str) -> str | None:
    """Say why an address should not be opened, or None if it is fine."""
    parts = urlsplit(url)
    if parts.path.lower().endswith(tuple(FILE_EXTENSIONS)):
        return "file, not a page"
    if RISKY_WORDS.search(f"{parts.path}?{parts.query}#{parts.fragment}"):
        return "could sign out or change data"
    return None


def split_query(url: str) -> tuple[str, list[str]]:
    """Separate an address from its query, keeping only the names of the parameters."""
    parts = urlsplit(url)
    names = sorted({name for name, _ in parse_qsl(parts.query, keep_blank_values=True)})
    host = parts.netloc.rpartition("@")[2]
    return urlunsplit((parts.scheme, host, parts.path, "", "")), names

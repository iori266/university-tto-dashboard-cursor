"""Base types and helpers for HTML list parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from dateutil import parser as date_parser

SKIP_TITLES = frozenset(
    {
        "首页",
        "关于我们",
        "部门职能",
        "联系我们",
        "单位介绍",
        "新闻中心",
        "更多",
        "MORE",
        "下一页",
        "上一页",
        "返回",
    }
)

SKIP_HREF_FRAGMENTS = (
    "/gywm/",
    "/Data/List/bmgk",
    "/Data/List/lsyg",
    "fwzn.jsp",
    "/list.htm",
    "/main.htm",
)

EDU_SUFFIXES = (
    ".edu.cn",
    "mp.weixin.qq.com",
)

DATE_PATTERNS = [
    re.compile(r"(\d{4})[年./-](\d{1,2})[月./-](\d{1,2})"),
    re.compile(r"(\d{4})-(\d{2})-(\d{2})"),
    re.compile(r"(\d{4})\.(\d{2})\.(\d{2})"),
    re.compile(r"(\d{2})-(\d{2})"),  # MM-DD on news lists
]


@dataclass
class ParsedItem:
    title: str
    url: str
    published_at: Optional[str] = None
    summary: Optional[str] = None


def normalize_date(text: str, default_year: Optional[int] = None) -> Optional[str]:
    text = (text or "").strip()
    if not text:
        return None
    for pat in DATE_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        groups = m.groups()
        try:
            if len(groups) == 3:
                y, mo, d = int(groups[0]), int(groups[1]), int(groups[2])
            elif len(groups) == 2 and default_year:
                y = default_year
                mo, d = int(groups[0]), int(groups[1])
            else:
                continue
            return f"{y:04d}-{mo:02d}-{d:02d}"
        except ValueError:
            continue
    try:
        dt = date_parser.parse(text, fuzzy=True, dayfirst=False)
        return dt.strftime("%Y-%m-%d")
    except (ValueError, OverflowError):
        return None


def is_valid_link(href: str, base_url: str) -> bool:
    if not href or href.startswith(("#", "javascript:", "mailto:")):
        return False
    skip_ext = (".jpg", ".png", ".pdf", ".doc", ".zip", ".css", ".js")
    lower = href.lower().split("?")[0]
    if any(lower.endswith(ext) for ext in skip_ext):
        return False
    full = urljoin(base_url, href)
    host_base = urlparse(base_url).netloc
    host_full = urlparse(full).netloc
    # Allow same site and common subdomains (weixin links allowed)
    if any(host_full.endswith(s) or s in host_full for s in EDU_SUFFIXES):
        return True
    if host_full and host_base and not (
        host_full == host_base or host_full.endswith("." + host_base)
    ):
        return False
    return True


def is_nav_item(title: str, href: str) -> bool:
    if title in SKIP_TITLES:
        return True
    if any(frag in href for frag in SKIP_HREF_FRAGMENTS):
        # Allow detail pages that happen to contain list.htm in query strings
        if "/info/" in href or "/Data/View/" in href or "page.htm" in href:
            return False
        if href.rstrip("/").endswith("list.htm") or href.rstrip("/").endswith("list.psp"):
            return True
    return False


def clean_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title or "").strip()
    title = re.sub(r"^(更多|MORE)\s*\+?\s*", "", title, flags=re.I)
    return title


def extract_from_soup(soup: BeautifulSoup, page_url: str, base_url: str) -> list[ParsedItem]:
    """Try multiple common CMS list patterns used by Chinese university sites."""
    items: list[ParsedItem] = []
    seen: set[str] = set()

    selectors = [
        "ul.data-list li",
        "ul.clearfloat li",
        "ul.news_list li",
        "ul.list li",
        "motion.ul li",
        "div.list ul li",
        "div.news-list li",
        "div.main_list li",
        "table.winstyle127943 tr",
        "div.article-list li",
        "ul.wp_article_list li",
        "div.list_box ul li",
        "div.text-list ul li",
        "div.ny-right ul li",
        "div.lm_list ul li",
        "div.sub_list ul li",
    ]

    for sel in selectors:
        for li in soup.select(sel):
            _append_link_item(li, page_url, base_url, items, seen)

    # Fallback: all links in main content area
    main = (
        soup.select_one("div.main")
        or soup.select_one("div.main")
        or soup.select_one("div.content")
        or soup.select_one("div#content")
        or soup.body
    )
    if main and len(items) < 3:
        for a in main.find_all("a", href=True):
            parent = a.parent
            if parent and parent.name in ("li", "tr", "div"):
                _append_anchor(a, parent, page_url, base_url, items, seen)

    return items


def _append_link_item(
    li, page_url: str, base_url: str, items: list[ParsedItem], seen: set[str]
) -> None:
    a = li.find("a", href=True)
    if not a:
        return
    _append_anchor(a, li, page_url, base_url, items, seen)


def _append_anchor(
    a, container, page_url: str, base_url: str, items: list[ParsedItem], seen: set[str]
) -> None:
    href = a.get("href", "")
    if not is_valid_link(href, base_url):
        return
    title = clean_title(a.get_text())
    if len(title) < 4 or is_nav_item(title, href):
        return
    url = urljoin(page_url, href)
    if url in seen:
        return
    seen.add(url)

    date_text = ""
    for span in container.find_all(["span", "em", "i", "time", "td"]):
        t = span.get_text()
        if re.search(r"\d{2,4}", t):
            date_text = t
            break
    if not date_text:
        date_text = container.get_text()

    pub = normalize_date(date_text)
    items.append(ParsedItem(title=title, url=url, published_at=pub))

"""Tsinghua OTT site parser."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from scraper.parsers.base import ParsedItem, clean_title, extract_from_soup, normalize_date
from scraper.parsers.standard_list import parse as standard_parse


def parse(html: str, page_url: str, base_url: str) -> list[ParsedItem]:
    soup = BeautifulSoup(html, "lxml")
    items: list[ParsedItem] = []

    # Homepage news block: title + date in link text
    for a in soup.select("a[href]"):
        text = a.get_text(strip=True)
        if not text or len(text) < 8:
            continue
        m = re.match(r"^(.+?)(\d{2}\s+\d{2})$", text.replace("\n", ""))
        if m and ("活动" in m.group(1) or "通知" in m.group(1) or "培训" in m.group(1)):
            title = clean_title(m.group(1))
            href = a.get("href", "")
            if href.startswith("http"):
                items.append(
                    ParsedItem(
                        title=title,
                        url=href,
                        published_at=normalize_date(m.group(2)),
                    )
                )

    # Achievement cards / tables
    for block in soup.select("div.list, div.cg-list, ul li, table tr"):
        link = block.find("a", href=True)
        if not link:
            continue
        title = clean_title(link.get_text())
        if len(title) < 4:
            continue
        href = link["href"]
        if href.startswith("/") or "tsinghua" in href:
            from urllib.parse import urljoin

            url = urljoin(page_url, href)
            date_el = block.find(class_=re.compile(r"date|time", re.I))
            pub = normalize_date(date_el.get_text()) if date_el else None
            items.append(ParsedItem(title=title, url=url, published_at=pub))

    standard = standard_parse(html, page_url, base_url)
    seen = {i.url for i in items}
    for it in standard:
        if it.url not in seen:
            items.append(it)
            seen.add(it.url)

    return items

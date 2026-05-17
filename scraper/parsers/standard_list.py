"""Standard list-page parser for most university CMS sites."""

from __future__ import annotations

from bs4 import BeautifulSoup

from scraper.parsers.base import ParsedItem, extract_from_soup


def parse(html: str, page_url: str, base_url: str) -> list[ParsedItem]:
    soup = BeautifulSoup(html, "lxml")
    return extract_from_soup(soup, page_url, base_url)

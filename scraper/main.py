"""CLI entry: scrape university TTO feeds into SQLite."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scraper.db import clear_all, count_records, upsert_records  # noqa: E402
from scraper.demo_data import DEMO_RECORDS  # noqa: E402
from scraper.fetch import fetch_html  # noqa: E402
from scraper.parsers import get_parser  # noqa: E402


def load_config() -> dict[str, Any]:
    path = ROOT / "config" / "universities.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def scrape_university(uni: dict[str, Any], verbose: bool = True) -> int:
    parser_name = uni.get("parser", "standard_list")
    parse = get_parser(parser_name)
    base_url = uni["base_url"].rstrip("/")
    total = 0

    for feed in uni.get("feeds", []):
        path = feed["path"]
        page_url = urljoin(base_url + "/", path.lstrip("/"))
        category = feed["category"]
        label = feed.get("label", category)

        if verbose:
            print(f"  → {label}: {page_url}")

        html = fetch_html(page_url)
        if not html:
            print(f"    ⚠ 无法获取页面，跳过")
            continue

        items = parse(html, page_url, base_url)
        rows = [
            {
                "university_id": uni["id"],
                "university_name": uni["name"],
                "region": uni.get("region"),
                "category": category,
                "feed_label": label,
                "title": it.title,
                "url": it.url,
                "published_at": it.published_at,
                "summary": it.summary,
            }
            for it in items
        ]
        n = upsert_records(rows)
        total += n
        if verbose:
            print(f"    ✓ 解析 {len(items)} 条，写入/更新 {n} 条")

    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="高校 TTO 成果转化信息抓取")
    parser.add_argument(
        "--university",
        "-u",
        nargs="*",
        help="指定学校 id（默认全部）",
    )
    parser.add_argument("--all", action="store_true", help="抓取配置中的全部高校")
    parser.add_argument("--demo", action="store_true", help="写入示例数据（不联网）")
    parser.add_argument("--clear", action="store_true", help="清空数据库后抓取")
    parser.add_argument("-q", "--quiet", action="store_true")
    args = parser.parse_args()

    if args.clear:
        clear_all()
        if not args.quiet:
            print("已清空数据库")

    if args.demo:
        n = upsert_records(DEMO_RECORDS)
        print(f"已写入 {n} 条示例数据，库内共 {count_records()} 条")
        return

    cfg = load_config()
    universities = cfg.get("universities", [])
    if args.university:
        ids = set(args.university)
        universities = [u for u in universities if u["id"] in ids]
    elif not args.all:
        parser.print_help()
        print("\n请使用 --all 抓取全部，或 -u <id> 指定学校，或 --demo 使用示例数据")
        sys.exit(1)

    grand = 0
    for uni in universities:
        if uni.get("enabled") is False:
            if not args.quiet:
                print(f"\n[{uni['name']}] 已跳过（enabled: false）")
            continue
        if not args.quiet:
            print(f"\n[{uni['name']}]")
        grand += scrape_university(uni, verbose=not args.quiet)

    print(f"\n完成。本次处理 {grand} 条写入/更新，库内共 {count_records()} 条")


if __name__ == "__main__":
    main()

from scraper.parsers import standard_list, tsinghua

PARSERS = {
    "standard_list": standard_list.parse,
    "tsinghua": tsinghua.parse,
}


def get_parser(name: str | None):
    return PARSERS.get(name or "standard_list", standard_list.parse)

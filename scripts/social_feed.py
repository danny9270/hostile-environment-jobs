"""Adds a roundup post to the social RSS feeds that Zapier reads to post on the LinkedIn and Facebook Pages.

Usage: python3 scripts/social_feed.py YYYY-MM-DD linkedin.txt facebook.txt
Each feed keeps the 20 most recent posts (roundups and the weekly closing-soon post from scripts/closing_soon.py). A post already in a feed (same date) is replaced.
"""
import datetime
import html
import re
import sys
from pathlib import Path

import hashtags

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://hostileenvironmentjobs.com"
KEEP = 20
# Dobbo, Dec 2026: no clickable links on Facebook until 1 Jan (link limit hit), so the site goes in as plain text.
FB_LINKS_FROM = "2027-01-01"


def read_items(path):
    if not path.exists():
        return []
    return re.findall(r"<item>.*?</item>", path.read_text(encoding="utf-8"), re.S)


def item(key, network, text, day, hour=6):
    date = datetime.datetime.combine(datetime.date.fromisoformat(day), datetime.time(hour, 0), datetime.timezone.utc)
    title = text.strip().splitlines()[0]
    body = text.strip().replace("]]>", "]]&gt;")
    return (f"<item><title>{html.escape(title)}</title><link>{SITE}/</link>"
            f"<guid isPermaLink=\"false\">hej-{network}-{key}</guid>"
            f"<pubDate>{date.strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
            f"<description><![CDATA[{body}]]></description></item>")


def plain_links(text):
    """Until FB_LINKS_FROM, Facebook posts carry the site as plain text: no https:// and no tracking tags."""
    text = re.sub(r"https?://(?:www\.)?hostileenvironmentjobs\.com([^\s?#]*)\?[^\s#]*", r"hostileenvironmentjobs.com\1", text)
    return re.sub(r"https?://(?:www\.)?hostileenvironmentjobs\.com", "hostileenvironmentjobs.com", text)


def write_feed(network, key, text, day=None, hour=6):
    """key names the post (the roundup's date, or e.g. "closing-<date>"); day and hour set its publish time.
    Every post gets a topic-matched hashtag line (scripts/hashtags.py)."""
    text = hashtags.add_tags(text, network)
    if network == "facebook" and (day or key)[:10] < FB_LINKS_FROM:
        text = plain_links(text)
    path = ROOT / "social" / f"{network}.xml"
    guid = f"hej-{network}-{key}<"
    items = [i for i in read_items(path) if guid not in i]
    items = [item(key, network, text, day or key, hour)] + items
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
        f"<title>Hostile Environment Jobs: {network.title()} posts</title><link>{SITE}/</link>\n"
        "<description>New jobs and courses roundups and closing-soon reminders, published automatically to the social pages.</description>\n"
        + "\n".join(items[:KEEP]) + "\n</channel></rss>\n", encoding="utf-8")


if __name__ == "__main__":
    day, linkedin, facebook = sys.argv[1:4]
    write_feed("linkedin", day, Path(linkedin).read_text(encoding="utf-8"))
    write_feed("facebook", day, Path(facebook).read_text(encoding="utf-8"))

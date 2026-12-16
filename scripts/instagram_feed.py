"""Builds social/instagram.xml: one Instagram post per new job, each with a branded 1080x1350 job card image.

Zapier's "HE Jobs → Instagram" workflow watches this feed and publishes each new item to the Instagram
Business account, using the card at social/ig/<job id>.jpg and the item's description as the caption.

Usage: python3 scripts/instagram_feed.py   (writes the feed and social/ig/cards.json, the cards still to draw)
       node scripts/instagram_cards.js     (draws every card in cards.json that has no image yet)
Only jobs posted on or after START are used, and at most MAX_NEW are added per run so a big refresh
doesn't flood the account. The feed keeps the KEEP most recent posts; older card images are deleted.
"""
import datetime
import html
import json
import re
from pathlib import Path

from closing_soon import CATEGORY_EMOJI
from hashtags import tags_for

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://hostileenvironmentjobs.com"
FEED = ROOT / "social" / "instagram.xml"
CARDS = ROOT / "social" / "ig"
START = "2026-12-15"
MAX_NEW = 3
KEEP = 20


def closing_text(job):
    c = job.get("closing") or ""
    try:
        return "Closes " + datetime.date.fromisoformat(c).strftime("%a %-d %b")
    except ValueError:
        return "Rolling, apply soon" if c.lower() == "rolling" else (c or "Open until filled")


def caption(job):
    emoji = CATEGORY_EMOJI.get(job.get("category"), "📌")
    lines = [f"{emoji} {job['title']}", "",
             f"🏢 {job['employer']}", f"📍 {job['location']}", f"⏳ {closing_text(job)}"]
    if job.get("salary") and job["salary"].lower() != "not stated":
        lines.append(f"💷 {job['salary']}")
    if job.get("summary"):
        lines += ["", job["summary"]]
    reqs = [r for r in job.get("requirements", [])[:3]]
    if reqs:
        lines += ["", "What they want:"] + [f"• {r}" for r in reqs]
    lines += ["", "Full details and apply link: link in bio 🔗", "Checked before it went up. Know someone who'd fit? Tag them 👇"]
    text = "\n".join(lines)
    tags = tags_for(f"{job['title']} {job.get('category','')}\n{text}", "instagram")
    return text + "\n\n" + " ".join(tags)


def card(job):
    return {"id": job["id"], "kicker": f"New job · {job.get('category', '')}", "title": job["title"],
            "employer": job["employer"], "location": job["location"], "closing": closing_text(job)}


def item(job, now):
    text = caption(job).replace("]]>", "]]&gt;")
    image = f"{SITE}/social/ig/{job['id']}.jpg"
    return (f"<item><title>{html.escape(job['title'])}</title><link>{SITE}/jobs/{job['id']}/</link>"
            f"<guid isPermaLink=\"false\">hej-instagram-{job['id']}</guid>"
            f"<pubDate>{now.strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
            f"<enclosure url=\"{image}\" type=\"image/jpeg\" length=\"0\"/>"
            f"<description><![CDATA[{text}]]></description></item>")


def main():
    jobs = json.loads((ROOT / "jobs.json").read_text(encoding="utf-8"))
    items = re.findall(r"<item>.*?</item>", FEED.read_text(encoding="utf-8"), re.S) if FEED.exists() else []
    done = set(re.findall(r"hej-instagram-([\w-]+)</guid>", "\n".join(items)))
    new = [j for j in jobs if j.get("posted", "") >= START and j["id"] not in done]
    new = sorted(new, key=lambda j: j["posted"])[:MAX_NEW]
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    # Oldest first, a minute apart, so the newest job ends up at the top of the feed.
    added = [item(j, now + datetime.timedelta(minutes=i)) for i, j in enumerate(new)]
    items = (added[::-1] + items)[:KEEP]
    FEED.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
        f"<title>Hostile Environment Jobs: Instagram posts</title><link>{SITE}/</link>\n"
        "<description>One post per new job with its card image, published automatically to Instagram.</description>\n"
        + "\n".join(items) + "\n</channel></rss>\n", encoding="utf-8")
    kept = set(re.findall(r"hej-instagram-([\w-]+)</guid>", "\n".join(items)))
    CARDS.mkdir(parents=True, exist_ok=True)
    for img in CARDS.glob("*.jpg"):
        if img.stem not in kept:
            img.unlink()
    by_id = {j["id"]: j for j in jobs}
    todo = [card(by_id[k]) for k in kept if k in by_id and not (CARDS / f"{k}.jpg").exists()]
    (CARDS / "cards.json").write_text(json.dumps(todo, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Added {len(added)} post(s); {len(todo)} card(s) to draw")


if __name__ == "__main__":
    main()

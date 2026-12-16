"""Topic-matched hashtags for the Facebook and LinkedIn Page posts.

social_feed.write_feed() calls add_tags() on every post it writes, so the daily posts, the new-jobs roundups
and the closing-soon posts all end with one hashtag line built from what the post is about.

How the tags are chosen:
  1. Topic tags: each rule below whose words appear in the post adds its tags (EOD post -> #EOD #IEDD ...).
     Rules are checked in order, so the most specific topics come first.
  2. Country tags for any country the post names (#Ukraine, #Syria ...).
  3. Any tags the post already had (e.g. #PayGuide), so a writer can still add a one-off tag.
  4. Our own tag #HostileEnvironmentJobs, then general reach tags to fill up to the limit.
The same sets are used in the daily reel captions, so Pages and reels tag the same way.
"""
import re

LIMIT = {"facebook": 8, "linkedin": 8, "instagram": 15}
BRAND = "#HostileEnvironmentJobs"
FILLERS = ["#Veterans", "#ExForces", "#HostileEnvironment", "#Jobs"]

# (words to look for, tags to add). Words are matched case-insensitively on word boundaries.
TOPICS = [
    (r"IEDD|IED", ["#IEDD", "#CounterIED"]),
    (r"EOD|explosive ordnance|bomb disposal|ammunition technical|ATO", ["#EOD", "#BombDisposal"]),
    (r"UXO|unexploded|munitions response", ["#UXO", "#UXOJobs"]),
    (r"mine action|HMA|demining|deminers?|NTS|EORE|clearance|landmine", ["#MineAction", "#HumanitarianMineAction", "#Demining"]),
    (r"C-?UAS|counter[- ]drone|drone", ["#CounterUAS"]),
    (r"CBRN", ["#CBRN"]),
    (r"close protection|bodyguard|CPO|PSD", ["#CloseProtection", "#CPO", "#PSD"]),
    (r"maritime|PMSO|MSO|anti-piracy|vessels?", ["#MaritimeSecurity", "#PMSO"]),
    (r"medics?|paramedics?|FREC|HEFAT|TCCC|medical|nurses?", ["#RemoteMedic", "#HEMedic", "#FREC"]),
    (r"K9|canine|dog handler|explosive detection dog", ["#K9", "#ExplosiveDetection"]),
    (r"HEAT|hostile environment awareness|HEFAT", ["#HEAT", "#HEATCourse"]),
    (r"risk analys\w*|intelligence|intel analysts?|risk analysts?", ["#RiskAnalysis", "#SecurityRisk"]),
    (r"NGO|humanitarian|DRC|INGO|aid worker", ["#NGOSecurity", "#HumanitarianJobs"]),
    (r"safety officer|safety manager|safety & access|security & access|access manager", ["#SafetyAndSecurity", "#NGOSecurity"]),
    (r"security", ["#SecurityJobs"]),
    (r"courses?|training|diploma", ["#Training"]),
    (r"pay|earn|salary|salaries|day rates?|going rates?", ["#PayGuide", "#DayRate"]),
    (r"rotations?|R&R", ["#OnRotation"]),
    (r"service leaver|resettlement|leaving the forces", ["#ServiceLeavers", "#Resettlement"]),
    (r"CVs?|CV builder", ["#CVTips"]),
    (r"closing soon", ["#ClosingSoon"]),
    (r"company reviews?", ["#CompanyReviews"]),
    (r"hiring|post a job|posting a job", ["#Hiring"]),
]

COUNTRIES = ["Ukraine", "Syria", "Iraq", "Afghanistan", "Lebanon", "Libya", "Yemen", "Somalia", "Sudan", "South Sudan",
             "Mali", "Nigeria", "DRC", "Colombia", "Venezuela", "Kosovo", "Bosnia", "Cambodia", "Laos", "Vietnam",
             "Gaza", "Jordan", "Kurdistan", "Mozambique", "Angola", "Zimbabwe", "UAE", "Dubai", "Saudi Arabia"]
COUNTRY_TAG = {"DRC": None, "Dubai": "#Dubai", "Saudi Arabia": "#SaudiArabia", "South Sudan": "#SouthSudan",
               "UAE": "#UAE"}

TAG_LINE = re.compile(r"\n*(?:\s*#\w+)+\s*$")
TAG = re.compile(r"#[A-Za-z]\w*")


def _has(words, text):
    return re.search(rf"(?<![\w#])(?:{words})(?!\w)", text, re.I) is not None


def tags_for(text, network, keep=()):
    """The hashtags for a post: topic tags, countries, tags the writer gave, our brand tag, then fillers."""
    out = []

    def add(t):
        if t and t.lower() not in {o.lower() for o in out}:
            out.append(t)

    # Topics named in the post's first line (its subject) come before ones only mentioned further down.
    title = text.strip().split("\n", 1)[0]
    head = [tags for words, tags in TOPICS if _has(words, title)]
    body = [tags for words, tags in TOPICS if _has(words, text) and tags not in head]
    known = {t.lower(): t for _, tags in TOPICS for t in tags} | {t.lower(): t for t in FILLERS + [BRAND]}
    keep = [known.get(t.lower(), t) for t in keep]
    countries = [COUNTRY_TAG.get(c, "#" + c.replace(" ", "")) for c in COUNTRIES if re.search(rf"\b{c}\b", text)]
    limit = LIMIT.get(network, 8)
    # Keep room for the brand tag and up to two countries, and give each topic its first (main) tag before extras.
    order = ([tags[0] for tags in head] + keep[:2] + countries[:2] + [t for tags in head for t in tags]
             + [tags[0] for tags in body] + keep + [t for tags in body for t in tags])
    for t in order:
        if len(out) >= limit - 1:
            break
        add(t)
    add(BRAND)
    for t in FILLERS:
        if len(out) >= limit:
            break
        add(t)
    return out[:limit]


def add_tags(text, network):
    """Replace any hashtag line at the end of the post with one built by tags_for()."""
    body = text.rstrip()
    existing = []
    m = TAG_LINE.search(body)
    if m:
        existing = TAG.findall(m.group(0))
        body = body[:m.start()].rstrip()
    return body + "\n\n" + " ".join(tags_for(body, network, existing))

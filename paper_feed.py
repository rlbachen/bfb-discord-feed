"""Post new arXiv and bioRxiv papers on structural brain MRI foundation models to Discord.
Standard library only."""
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

STATE = "state.json"
HOOK = os.environ["DISCORD_WEBHOOK_PAPERS"]
UA = {"User-Agent": "bfb-discord-feed (BrainFMBench)"}

FM = re.compile(r"foundation model|self[- ]supervised|pre[- ]?train|masked (image|autoencod)|contrastive|representation learning|vision transformer|\bJEPA\b|\bMAE\b", re.I)
MRI = re.compile(r"\bMRI\b|magnetic resonance|\bsMRI\b|\bT1w?\b|T1[- ]weighted|neuroimag", re.I)
BRAIN = re.compile(r"brain|neuro|cortical|cortex|alzheimer|dementia|psychiatr", re.I)
STRUCT = re.compile(r"structural|anatomical|\bT1w?\b|T1[- ]weighted|\bsMRI\b|morpholog|brain age|segmentation|atrophy|cortical thickness|volumetr", re.I)
EXCLUDE = re.compile(r"\bfMRI\b|functional MRI|resting[- ]state|BOLD|\bEEG\b|\bMEG\b|diffusion tensor|tractograph|connectom", re.I)


def relevant(title, abstract):
    text = f"{title} {abstract}"
    if not (FM.search(text) and MRI.search(text) and BRAIN.search(text) and STRUCT.search(text)):
        return False
    # Drop functional or diffusion work unless it is clearly also structural T1 work
    if EXCLUDE.search(text) and not re.search(r"\bT1w?\b|T1[- ]weighted|\bsMRI\b|structural MRI", text, re.I):
        return False
    return True


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def arxiv():
    q = '(abs:"foundation model" OR abs:"self-supervised" OR abs:pretrained OR abs:pretraining) AND abs:MRI AND abs:brain'
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": q, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 100})
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(fetch(url))
    for e in root.findall("a:entry", ns):
        yield {
            "id": "arxiv:" + e.find("a:id", ns).text.rsplit("/", 1)[-1].split("v")[0],
            "title": " ".join(e.find("a:title", ns).text.split()),
            "abstract": " ".join(e.find("a:summary", ns).text.split()),
            "url": e.find("a:id", ns).text,
            "authors": [a.find("a:name", ns).text for a in e.findall("a:author", ns)],
            "source": "arXiv",
        }


def biorxiv(days=3):
    end = dt.date.today()
    start = end - dt.timedelta(days=days)
    cursor = 0
    while True:
        data = json.loads(fetch(f"https://api.biorxiv.org/details/biorxiv/{start}/{end}/{cursor}"))
        items = data.get("collection", [])
        for p in items:
            if p.get("category", "").lower() not in ("neuroscience", "bioinformatics", "bioengineering"):
                continue
            yield {
                "id": "biorxiv:" + p["doi"],
                "title": p["title"],
                "abstract": p.get("abstract", ""),
                "url": f"https://www.biorxiv.org/content/{p['doi']}v{p.get('version', 1)}",
                "authors": [a.strip() for a in p.get("authors", "").split(";") if a.strip()],
                "source": "bioRxiv",
            }
        if len(items) < 100:
            break
        cursor += 100


def post(p):
    authors = ", ".join(p["authors"][:4]) + (" et al." if len(p["authors"]) > 4 else "")
    embed = {
        "title": p["title"][:256],
        "url": p["url"],
        "description": (p["abstract"][:350] + "…") if len(p["abstract"]) > 350 else p["abstract"],
        "color": 0xB07AA1 if p["source"] == "arXiv" else 0x59A14F,
        "footer": {"text": f"{p['source']} · {authors}"[:2048]},
    }
    body = json.dumps({"username": "BrainFMBench Papers", "embeds": [embed]}).encode()
    req = urllib.request.Request(HOOK, data=body, headers={"Content-Type": "application/json", **UA})
    urllib.request.urlopen(req, timeout=30).read()


def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    seen = set(state.get("papers_seen", []))
    first_run = not seen
    found = []
    for source in (arxiv, biorxiv):
        try:
            for p in source():
                if p["id"] not in seen and relevant(p["title"], p["abstract"]):
                    found.append(p)
                    seen.add(p["id"])
        except Exception as exc:  # one source failing should not block the other
            print(f"{source.__name__} failed: {exc}")
    if not first_run:  # first run only records what exists
        for p in found[:10]:
            post(p)
    state["papers_seen"] = sorted(seen)[-3000:]
    json.dump(state, open(STATE, "w"), indent=1)
    print(f"{len(found)} new relevant papers{' (recorded, not posted)' if first_run else ''}")


if __name__ == "__main__":
    main()

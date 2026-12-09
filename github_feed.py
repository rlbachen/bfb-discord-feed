"""Post new BrainFMBench GitHub activity to Discord. Standard library only."""
import json
import os
import urllib.request

REPO = "epics-lab/BrainFMBench"
STATE = "state.json"
HOOK = os.environ["DISCORD_WEBHOOK_GITHUB"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "bfb-discord-feed"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def post(embed):
    body = json.dumps({"username": "BrainFMBench GitHub", "embeds": [embed]}).encode()
    req = urllib.request.Request(HOOK, data=body, headers={"Content-Type": "application/json", "User-Agent": "bfb-discord-feed"})
    urllib.request.urlopen(req, timeout=30).read()


def describe(e):
    t, p, who = e["type"], e["payload"], e["actor"]["login"]
    if t == "PullRequestEvent":
        pr = p["pull_request"]
        if p["action"] == "opened":
            return 0x4E79A7, f"PR opened #{pr['number']}: {pr['title']}", pr["html_url"], who
        if p["action"] == "closed" and pr.get("merged"):
            return 0x59A14F, f"PR merged #{pr['number']}: {pr['title']}", pr["html_url"], who
    if t == "IssuesEvent" and p["action"] == "opened":
        i = p["issue"]
        return 0xF28E2B, f"Issue opened #{i['number']}: {i['title']}", i["html_url"], who
    if t == "ReleaseEvent" and p["action"] == "published":
        r = p["release"]
        return 0xD81B60, f"Release {r['tag_name']}: {r.get('name') or ''}".strip(), r["html_url"], who
    if t == "WatchEvent":
        return 0xEDC948, f"New star from {who}", f"https://github.com/{REPO}", who
    if t == "ForkEvent":
        return 0x76B7B2, f"Forked by {who}", p["forkee"]["html_url"], who
    return None


def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    last = int(state.get("last_event_id", 0))
    events = get(f"https://api.github.com/repos/{REPO}/events?per_page=100")
    new = sorted((e for e in events if int(e["id"]) > last), key=lambda e: int(e["id"]))
    if last == 0:
        new = []  # first run only records the position, so the channel is not flooded
    for e in new:
        d = describe(e)
        if d:
            color, title, url, who = d
            post({"title": title[:256], "url": url, "color": color, "footer": {"text": who}, "timestamp": e["created_at"]})
    if events:
        state["last_event_id"] = max(int(e["id"]) for e in events + [{"id": last}])
    json.dump(state, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    main()

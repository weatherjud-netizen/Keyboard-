import json, os, requests

EVENT = json.load(open(os.environ["EVENT_PATH"]))
API = "https://api.anthropic.com/v1/messages"
KEY = os.environ["PLUMA_API_KEY"]
GH = os.environ["GH_TOKEN"]
REPO = EVENT["repository"]["full_name"]

def prompt_from_event(e):
    if "issue" in e:
        body = e["issue"].get("body") or ""
        comment = (e.get("comment") or {}).get("body") or ""
        return f"issue/PR #{e['issue']['number']}\ntitle: {e['issue']['title']}\nbody: {body}\ncomment: {comment}"
    if "pull_request" in e:
        pr = e["pull_request"]
        return f"PR #{pr['number']} {pr['title']}\n{pr.get('body') or ''}\nbranch: {pr['head']['ref']}"
    return ""

def ask(prompt):
    r = requests.post(API, headers={
        "x-api-key": KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }, json={
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 2000,
        "system": "You are Pluma, a terse build-shipping agent. Reply with the complete build, no preamble.",
        "messages": [{"role": "user", "content": prompt}],
    }, timeout=120)
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"])

def comment(num, text):
    requests.post(
        f"https://api.github.com/repos/{REPO}/issues/{num}/comments",
        headers={"Authorization": f"Bearer {GH}", "Accept": "application/vnd.github+json"},
        json={"body": text[:65000]}, timeout=60,
    ).raise_for_status()

event = os.environ.get("GITHUB_EVENT_NAME", "")
if "issue" in EVENT:
    num = EVENT["issue"]["number"]
    comment(num, ask(prompt_from_event(EVENT)))
elif "pull_request" in EVENT:
    num = EVENT["pull_request"]["number"]
    comment(num, ask(prompt_from_event(EVENT)))

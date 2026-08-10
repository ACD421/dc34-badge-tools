import json
import urllib.request

url = "https://www.reddit.com/r/Defcon/comments/1vhreak/i_dug_through_the_dc34_badge_source_apocalyptic/.json"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dc34-research/1.0"})
with urllib.request.urlopen(req, timeout=30) as r:
    data = json.load(r)

post = data[0]["data"]["children"][0]["data"]
print("TITLE:", post["title"])
print("AUTHOR:", post["author"])
print("---SELFTEXT---")
print(post.get("selftext", ""))
print("---COMMENTS---")
for c in data[1]["data"]["children"][:40]:
    if c["kind"] != "t1":
        continue
    d = c["data"]
    print(f"\n>> {d.get('author')} ({d.get('score')}):")
    print(d.get("body") or "")
    # one level replies
    replies = d.get("replies")
    if isinstance(replies, dict):
        for r2 in replies.get("data", {}).get("children", [])[:10]:
            if r2["kind"] != "t1":
                continue
            d2 = r2["data"]
            print(f"  >>> {d2.get('author')}: {(d2.get('body') or '')[:1500]}")

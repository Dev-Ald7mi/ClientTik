#!/usr/bin/env python3
"""ClientTik (Python) - جلب تعليقات تيك توك والبحث عن تعليقات مستخدم في فيديوهات حساب

أمثلة:
  python3 clienttik.py video  https://vt.tiktok.com/XXXX/ -s "كلمة" -o out.csv
  python3 clienttik.py user   https://www.tiktok.com/@account  falah_123 --limit 30 -o falah.csv


FaLaH 2026 أخوكم
"""
import argparse, csv, re, sys, time
import requests

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
S = requests.Session()
S.headers["User-Agent"] = UA


def get(url, retries=3, **kw):
    err = None
    for i in range(retries):
        try:
            return S.get(url, timeout=20, **kw)
        except requests.RequestException as e:
            err = e
            time.sleep((i + 1) * 0.7)
    raise err


def find(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else None


def resolve_video_id(raw):
    raw = raw.strip()
    if raw.isdigit() and len(raw) >= 15:
        return raw
    url = find(r"(https?://\S+)", raw)
    if not url:
        raise SystemExit("أدخل رابط تيك توك أو رقم فيديو صحيح")
    pats = [r"/video/(\d{15,25})", r"/photo/(\d{15,25})", r"[?&]share_item_id=(\d{15,25})"]
    for p in pats:
        if (v := find(p, url)):
            return v
    r = get(url)
    for src in (r.url, r.text):
        for p in pats + [r'"video":\{"id":"(\d{15,25})"']:
            if (v := find(p, src)):
                return v
    raise SystemExit("تعذر استخراج رقم الفيديو من الرابط")


def fetch_comments(video_id):
    cursor, seen, empty = 0, set(), 0
    while True:
        r = get("https://www.tiktok.com/api/comment/list/",
                params={"aid": 1988, "aweme_id": video_id, "count": 50, "cursor": cursor},
                headers={"Referer": f"https://www.tiktok.com/@x/video/{video_id}"})
        try:
            page = r.json()
        except ValueError:
            raise RuntimeError("استجابة غير صالحة من تيك توك")
        fresh = []
        for c in page.get("comments") or []:
            if c["cid"] in seen:
                continue
            seen.add(c["cid"])
            u = c.get("user") or {}
            fresh.append({
                "cid": c["cid"], "video_id": video_id,
                "username": u.get("unique_id", ""), "nickname": u.get("nickname", ""),
                "text": c.get("text", ""), "likes": c.get("digg_count", 0),
                "replies": c.get("reply_comment_total", 0),
                "date": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(c.get("create_time", 0))),
            })
        empty = 0 if fresh else empty + 1
        if fresh:
            yield fresh, page.get("total", 0)
        nxt = page.get("cursor") or (cursor + len(page.get("comments") or []))
        if page.get("has_more") != 1 or nxt <= cursor or empty >= 3:
            return
        cursor = nxt
        time.sleep(0.25)


# ---------- الحساب ----------
def norm_user(s):
    s = find(r"tiktok\.com/@([\w.]+)", s) or s
    return s.strip().lstrip("@").lower()


def resolve_profile(raw):
    raw = raw.strip()
    url = raw if raw.startswith("http") else f"https://www.tiktok.com/@{norm_user(raw)}"
    r = get(url)
    username = find(r"tiktok\.com/@([\w.]+)", r.url) or find(r'"uniqueId":"([^"]+)"', r.text)
    sec_uid = find(r'"secUid":"([^"]+)"', r.text)
    if not username or not sec_uid:
        raise SystemExit("تعذر قراءة الحساب، تأكد من الرابط")
    html_ids = list(dict.fromkeys(re.findall(r"/video/(\d{15,25})", r.text)))
    return username, sec_uid, html_ids


def ytdlp_video_ids(username, limit):
    try:
        import yt_dlp
    except ImportError:
        print("تنبيه: ثبّت yt-dlp للحصول على قائمة كاملة:  pip install yt-dlp", file=sys.stderr)
        return []
    opts = {"extract_flat": True, "quiet": True, "no_warnings": True}
    if limit:
        opts["playlistend"] = limit
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.tiktok.com/@{username}", download=False)
        return [e["id"] for e in (info.get("entries") or []) if e and e.get("id")]
    except Exception as e:
        print(f"yt-dlp فشل: {e}", file=sys.stderr)
        return []


def fetch_profile_video_ids(username, sec_uid, html_ids, limit):
    ids = ytdlp_video_ids(username, limit)
    if ids:
        return ids
    ids, cursor = [], "0"
    while not limit or len(ids) < limit:
        try:
            page = get("https://www.tiktok.com/api/post/item_list/",
                       params={"aid": 1988, "secUid": sec_uid, "count": 30, "cursor": cursor},
                       headers={"Referer": f"https://www.tiktok.com/@{username}"}).json()
        except Exception:
            break
        items = page.get("itemList") or []
        if not items:
            break
        ids += [i["id"] for i in items if i.get("id") and i["id"] not in ids]
        nxt = str(page.get("cursor", ""))
        if not page.get("hasMore") or nxt == cursor:
            break
        cursor = nxt
        time.sleep(0.3)
    ids = ids or html_ids     
    return ids[:limit] if limit else ids

def save_csv(rows, path):
    cols = ["username", "nickname", "text", "likes", "replies", "date", "video_id"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:   # BOM ليفتح العربي في Excel
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"تم الحفظ: {path} ({len(rows)} تعليق)")


def show(c):
    print(f"\n@{c['username']} ({c['nickname']})  ♥{c['likes']}  {c['date']}\n  {c['text']}"
          f"\n  https://www.tiktok.com/@x/video/{c['video_id']}")


def cmd_video(a):
    vid = resolve_video_id(a.link)
    print(f"رقم الفيديو: {vid}")
    rows = []
    for page, total in fetch_comments(vid):
        rows += page
        print(f"\rتم جلب {len(rows)}" + (f" من {total}" if total else ""), end="", file=sys.stderr)
    print(file=sys.stderr)
    if a.search:
        q = a.search.lower()
        rows = [c for c in rows if q in c["text"].lower() or q in c["username"].lower() or q in c["nickname"].lower()]
    if a.sort == "likes":
        rows.sort(key=lambda c: -c["likes"])
    elif a.sort == "newest":
        rows.sort(key=lambda c: c["date"], reverse=True)
    elif a.sort == "oldest":
        rows.sort(key=lambda c: c["date"])
    if a.output:
        save_csv(rows, a.output)
    else:
        for c in rows:
            show(c)
        print(f"\nالمجموع: {len(rows)}")


def cmd_user(a):
    target = norm_user(a.target)
    username, sec_uid, html_ids = resolve_profile(a.profile)
    print(f"جاري جلب فيديوهات @{username}...")
    ids = fetch_profile_video_ids(username, sec_uid, html_ids, a.limit)
    if not ids:
        raise SystemExit("تعذر جلب فيديوهات الحساب (قد يكون خاصاً أو محجوباً)")
    print(f"عدد الفيديوهات: {len(ids)} - البحث عن @{target}")
    matches, scanned = [], 0
    try:
        for n, vid in enumerate(ids, 1):
            try:
                for page, _ in fetch_comments(vid):
                    scanned += len(page)
                    found = [c for c in page if c["username"].lower() == target]
                    matches += found
                    for c in found:
                        show(c)
            except Exception as e:      # فيديو واحد فشل، نكمل الباقي
                print(f"  تخطي {vid}: {e}", file=sys.stderr)
            print(f"[{n}/{len(ids)}] فُحص {scanned} تعليق - وُجد {len(matches)}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nتم الإيقاف")
    if a.output and matches:
        save_csv(matches, a.output)
    print(f"\nالنتيجة: {len(matches)} تعليق لـ @{target}")


def main():
    p = argparse.ArgumentParser(description="ClientTik - أداة تعليقات تيك توك")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("video", help="جلب كل تعليقات فيديو")
    v.add_argument("link", help="رابط الفيديو (حتى المختصر) أو رقمه")
    v.add_argument("-s", "--search", help="فلترة بكلمة أو اسم مستخدم")
    v.add_argument("--sort", choices=["original", "newest", "oldest", "likes"], default="original")
    v.add_argument("-o", "--output", help="ملف CSV")
    v.set_defaults(fn=cmd_video)

    u = sub.add_parser("user", help="البحث عن تعليقات مستخدم في فيديوهات حساب")
    u.add_argument("profile", help="رابط الحساب أو @username")
    u.add_argument("target", help="اسم المستخدم المراد البحث عن تعليقاته")
    u.add_argument("--limit", type=int, default=30, help="عدد الفيديوهات (0 = الكل)")
    u.add_argument("-o", "--output", help="ملف CSV")
    u.set_defaults(fn=cmd_user)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()

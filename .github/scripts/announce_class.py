#!/usr/bin/env python3
"""Email Buttondown subscribers when a new class goes up on the TTP Companion.

Run by .github/workflows/class-emails.yml.

Automatic: when a push to main adds the class file for the newest class
(classes/YYYY-MM-DD.json), this waits until that class is live on the site,
then emails every subscriber. Nothing is sent for edits to a class that is
already up, or for filling in an older week. Each class is emailed at most
once: its email gets the address (slug) class-YYYY-MM-DD in Buttondown, and
Buttondown won't make a second email with the same one.

By hand (Actions tab > Class emails > Run workflow): give a class date and
choose "draft" to save that class's email in Buttondown so you can preview it,
or "send" to email every subscriber.

Needs the BUTTONDOWN_API_KEY repository secret. Uses only the standard library.
"""

import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

SITE_URL = os.environ.get("SITE_URL", "https://brooklynttp.github.io/ttp-companion/")
API_URL = os.environ.get("BUTTONDOWN_API_URL", "https://api.buttondown.com/v1/emails")
API_VERSION = "2026-04-01"
USER_AGENT = "ttp-companion-class-emails"

CLASS_ID = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CLASS_FILE = re.compile(r"^classes/(\d{4}-\d{2}-\d{2})\.json$")
MAX_TOPICS = 5            # commentary titles listed in the email
LIVE_TIMEOUT = 15 * 60    # seconds to wait for GitHub Pages to publish the class
LIVE_POLL = 20

# Chapters of Meaningful to Behold by paragraph number (same table as index.html)
MTB_CHAPTERS = [
    (1, 245, 1, "The Benefits of Bodhichitta"),
    (246, 508, 2, "Purification and Accumulation"),
    (509, 547, 3, "Accepting Bodhichitta"),
    (548, 714, 4, "Conscientiousness"),
    (715, 922, 5, "Guarding the Mind with Alertness"),
    (923, 1080, 6, "Patience"),
    (1081, 1194, 7, "Effort"),
    (1195, 1489, 8, "Concentration"),
    (1490, 1922, 9, "Wisdom"),
    (1923, 1985, 10, "Dedication"),
]

SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "if", "in",
               "into", "nor", "of", "on", "or", "so", "the", "to", "with", "yet"}


# ---------- output for the Actions log and run summary ----------

def notice(message):
    print(f"::notice::{message}")


def fail(message):
    print(f"::error::{message}")
    write_summary(f"**No email sent.** {message}")
    sys.exit(1)


def write_summary(markdown):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(markdown + "\n\n")


# ---------- which class to announce ----------

def classes_on_site():
    """Class IDs the app shows: listed in the manifest and with a class file."""
    with open("classes/manifest.json", encoding="utf-8") as f:
        listed = json.load(f).get("classes", [])
    return [c for c in listed if os.path.exists(f"classes/{c}.json")]


def added_class_ids(before, after):
    """Class files added between two commits (edits and deletions don't count)."""
    if not before or set(before) == {"0"} or not after:
        return []
    try:
        out = subprocess.run(
            ["git", "diff", "--no-renames", "--name-only", "--diff-filter=A",
             before, after, "--", "classes"],
            capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError as err:
        print(f"::warning::Couldn't compare {before[:7]}..{after[:7]}: {err.stderr.strip()}")
        return []
    ids = []
    for line in out.splitlines():
        m = CLASS_FILE.match(line.strip())
        if m:
            ids.append(m.group(1))
    return sorted(ids)


def load_class(class_id):
    with open(f"classes/{class_id}.json", encoding="utf-8") as f:
        return json.load(f)


# ---------- the email ----------

def md(text):
    """Plain text made safe to drop into Markdown."""
    text = " ".join(str(text).split())
    return re.sub(r"([\\`*_\[\]<>])", r"\\\1", text)


def title_case(text):
    """MTB section titles are stored in capitals; give them title case."""
    words = text.lower().split()
    out = []
    for i, word in enumerate(words):
        if 0 < i < len(words) - 1 and word in SMALL_WORDS:
            out.append(word)
        else:
            parts = [re.sub(r"[a-z]", lambda m: m.group().upper(), p, count=1)
                     for p in word.split("-")]
            out.append("-".join(parts))
    return " ".join(out)


def mtb_chapter(paragraph):
    for start, end, number, name in MTB_CHAPTERS:
        if start <= paragraph <= end:
            return f"Chapter {number}: {name}"
    return None


def reading_list(preview):
    """Section titles for next week's reading, and the chapter they're in."""
    if not preview:
        return None
    try:
        with open("texts/mtb-sections.json", encoding="utf-8") as f:
            mtb = json.load(f)
    except (OSError, ValueError):
        return None
    sections = mtb.get("sections", {})

    picked = []  # (slug, continued)
    if preview.get("ranges"):
        picked = [(r.get("section"), False) for r in preview["ranges"]]
    elif preview.get("sections"):
        picked = [(s, False) for s in preview["sections"]]
    elif preview.get("startParagraph"):
        start = preview["startParagraph"]
        end = preview.get("endParagraph") or start
        by_paragraph = mtb.get("paragraphToSection", {})
        seen = set()
        for pid in range(start, end + 1):
            slug = by_paragraph.get(str(pid))
            if slug in sections and slug not in seen:
                seen.add(slug)
                ids = [p["id"] for p in sections[slug].get("paragraphs", [])]
                picked.append((slug, bool(ids) and min(ids) < pid))
    picked = [(s, cont) for s, cont in picked if s in sections]
    if not picked:
        return None

    titles = [title_case(sections[s]["title"]) + (" (continued)" if cont else "")
              for s, cont in picked]
    first_ids = [p["id"] for p in sections[picked[0][0]].get("paragraphs", [])]
    first = preview.get("startParagraph") or (min(first_ids) if first_ids else 0)
    chapter = mtb_chapter(first)
    where = f"Meaningful to Behold, {chapter}" if chapter else "Meaningful to Behold"
    return where, titles


def build_email(cls, others):
    when = datetime.date.fromisoformat(cls["id"])
    long_date = f"{when:%B} {when.day}"
    topic = (cls.get("topic") or "").strip() or "New class"
    subject = f"New class posted: {topic} ({cls.get('date') or long_date})"

    lines = [
        "<!-- buttondown-editor-mode: plaintext -->",
        f"The companion page for the **{long_date}** class, **{md(topic)}**, is up.",
    ]

    practice = cls.get("practice") or {}
    if practice.get("title"):
        lines += ["", f"**This week's practice: {md(practice['title'])}**"]
        if practice.get("quote"):
            lines += ["", f"> “{md(practice['quote'])}” — KK"]

    topics = [c["title"] for c in (cls.get("commentary") or []) if c.get("title")]
    if topics:
        lines += ["", "**From Kadam Kyle's commentary**", ""]
        lines += [f"- {md(t)}" for t in topics[:MAX_TOPICS]]
        if len(topics) > MAX_TOPICS:
            lines.append(f"- …and {len(topics) - MAX_TOPICS} more")

    reading = reading_list(cls.get("preview"))
    if reading:
        where, titles = reading
        lines += ["", f"**Next week's reading** ({md(where)})", ""]
        lines += [f"- {md(t)}" for t in titles]

    for other in others:
        lines += ["", f"Also new on the site: **{md(other.get('topic', ''))}** ({other.get('date', other['id'])})."]

    lines += ["", f"[Open the TTP Companion →]({SITE_URL})", ""]
    return subject, "\n".join(lines)


# ---------- the site and Buttondown ----------

def wait_until_live(class_id):
    """GitHub Pages takes a minute or two to publish; don't email before then."""
    url = f"{SITE_URL}classes/{class_id}.json"
    deadline = time.time() + LIVE_TIMEOUT
    print(f"Waiting for {url} to go live...")
    while True:
        try:
            req = urllib.request.Request(f"{url}?v={int(time.time())}",
                                         headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                if json.loads(resp.read()).get("id") == class_id:
                    print("It's live.")
                    return
        except (urllib.error.URLError, OSError, ValueError):
            pass
        if time.time() > deadline:
            fail(f"The {class_id} class still isn't showing on {SITE_URL} after "
                 f"{LIVE_TIMEOUT // 60} minutes. Once the site is up to date, run this "
                 f"workflow by hand for {class_id} with mode \"send\".")
        time.sleep(LIVE_POLL)


def create_email(api_key, payload, confirm_send):
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "application/json",
        "X-API-Version": API_VERSION,
        "User-Agent": USER_AGENT,
    }
    if confirm_send:
        # Buttondown asks for this once per API key before it will send through the API
        headers["X-Buttondown-Live-Dangerously"] = "true"
    data = json.dumps(payload).encode("utf-8")
    for attempt in range(4):
        req = urllib.request.Request(API_URL, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", "replace")
            try:
                body = json.loads(raw)
            except ValueError:
                body = {"detail": raw[:500]}
            if not isinstance(body, dict):
                body = {"detail": str(body)[:500]}
            if err.code == 429 and attempt < 3:
                time.sleep(30)
                continue
            return err.code, body
        except (urllib.error.URLError, OSError) as err:
            # A retry can't double-send: a second email with the same slug is refused
            if attempt < 3:
                time.sleep(15)
                continue
            return 0, {"detail": str(getattr(err, "reason", err))}


def explain(status, body):
    code = body.get("code") or ""
    detail = body.get("detail") or ""
    if status == 401:
        return ("Buttondown didn't accept the API key. Check the BUTTONDOWN_API_KEY secret "
                "under Settings > Secrets and variables > Actions.")
    if code == "email_not_confirmed":
        return ("Buttondown wants you to confirm your account's email address before it will "
                "send through the API. Look for its confirmation email, then run this again.")
    if status == 0:
        return f"Couldn't reach Buttondown: {detail}"
    return f"Buttondown answered {status} {code}: {detail}".strip()


# ---------- main ----------

def main():
    event = os.environ.get("EVENT_NAME", "")
    on_site = classes_on_site()
    if not on_site:
        fail("No classes found in classes/manifest.json.")
    newest = max(on_site)
    others = []

    if event == "workflow_dispatch":
        class_id = os.environ.get("CLASS_ID", "").strip()
        mode = os.environ.get("MODE", "draft").strip() or "draft"
        if not CLASS_ID.match(class_id):
            fail(f"\"{class_id}\" isn't a class date. Use the form 2026-12-13.")
        if class_id not in on_site:
            fail(f"There's no {class_id} class on the site (it needs classes/{class_id}.json "
                 f"and an entry in classes/manifest.json).")
    else:
        added = added_class_ids(os.environ.get("BEFORE_SHA", ""), os.environ.get("AFTER_SHA", ""))
        if not added:
            notice("No new class files in this push, so no email.")
            return
        for c in added:
            if c not in on_site:
                print(f"::warning::classes/{c}.json was added, but {c} isn't in classes/manifest.json, "
                      f"so the site won't show it and no email was sent for it.")
        if newest not in added:
            notice(f"Added {', '.join(added)}, but the newest class on the site is {newest}. "
                   f"Filling in an earlier week doesn't send an email.")
            return
        class_id = newest
        others = [c for c in added if c in on_site and c != newest]
        mode = "send"

    if mode not in ("draft", "send"):
        fail(f"Unknown mode \"{mode}\": use draft or send.")

    api_key = os.environ.get("BUTTONDOWN_API_KEY", "").strip()
    if not api_key:
        fail("The BUTTONDOWN_API_KEY secret isn't set. Add it under Settings > Secrets and "
             "variables > Actions > Secrets.")

    cls = load_class(class_id)
    subject, body = build_email(cls, [load_class(c) for c in others])
    print(f"Subject: {subject}\n\n{body}")

    wait_until_live(class_id)

    preview = f"**Subject:** {subject}\n\n<details><summary>Email text</summary>\n\n{body}\n\n</details>"
    if mode == "draft":
        status, reply = create_email(api_key, {"subject": subject, "body": body, "status": "draft"},
                                     confirm_send=False)
        if status not in (200, 201):
            fail(explain(status, reply))
        notice(f"Saved as a draft in Buttondown: {subject}")
        write_summary("**Saved as a draft in Buttondown** (nothing was sent). Open Buttondown > "
                      "Emails > Drafts to preview it or send yourself a test, then delete the draft.\n\n"
                      + preview)
        return

    status, reply = create_email(
        api_key,
        {"subject": subject, "body": body, "status": "about_to_send", "slug": f"class-{class_id}"},
        confirm_send=True)
    if status in (200, 201):
        notice(f"Emailed subscribers: {subject}")
        write_summary("**Emailed subscribers.**\n\n" + preview)
        return
    if reply.get("code") in ("slug_invalid", "email_duplicate"):
        notice(f"The {class_id} class has already been emailed (Buttondown already has class-{class_id}), "
               f"so nothing was sent.")
        write_summary(f"**Nothing sent:** the {class_id} class has already been emailed.")
        return
    fail(explain(status, reply))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check every transcript against the structure in transcripts/TRANSCRIPTION_GUIDE.md.

The app only shows the sections it knows by name, so a section saved under another name
(dataShares instead of practiceReports, say) silently disappears from the class page.
This check makes that kind of slip loud.

Run it from the repo root before publishing:

    python3 .github/scripts/check_transcripts.py

It prints each problem and exits with an error if there are any. The same check runs on
GitHub whenever a transcript is pushed (see .github/workflows/check-transcripts.yml).

If the structure itself changes, change it in four places together: the guide, this file,
loadTranscript() in index.html, and TRANSCRIPT_PARTS in search.html.
"""

import glob
import json
import os
import sys

TOP_REQUIRED = ["classId", "date", "session1", "session2"]
TOP_OPTIONAL = ["teacher", "speakerMap", "notes"]

# Sections, in order. Every one is present in every transcript; null means the class had no such part.
SESSION1 = ["classIntro", "chantedPrayers", "guidedMeditation", "postMeditation", "shantidevaReading",
            "postReading", "practiceReports", "mainTeaching", "announcements", "dedication"]
SESSION2 = ["chantedPrayers", "guidedMeditation", "teaching", "pairedDiscussion", "practiceDiscussion",
            "conclusion", "closingPrayer"]
SESSION2_ONLY_WHEN_USED = {"guidedMeditation", "closingPrayer"}   # left out, not null, when the class had none
SESSION_NOTES = ["status", "note"]    # may come before a session's sections, e.g. status "not recorded"

ENTRY_LISTS = {"classIntro", "guidedMeditation", "postMeditation", "postReading", "practiceReports",
               "mainTeaching", "announcements", "dedication", "teaching", "practiceDiscussion", "conclusion"}
PRAYERS = {"chantedPrayers", "closingPrayer"}

WRONG_NAMES = {
    "dataShares": "practiceReports (dataShares belongs to the class file)",
    "shantiDevaReading": "shantidevaReading (lowercase d)",
    "practiceAgreement": "practiceDiscussion",
    "smallGroupDiscussion": "pairedDiscussion",
    "questionAndAnswer": "the section it happened in (teaching, practiceDiscussion or conclusion)",
}


def check_entries(where, entries, problems):
    for i, entry in enumerate(entries):
        at = f"{where}[{i}]"
        if not isinstance(entry, dict):
            problems.append(f"{at} should be an entry with speaker, time and text")
            continue
        text = entry.get("text")
        if not isinstance(text, str) or not text.strip():
            problems.append(f"{at} has no text (for a part that wasn't recorded, use null and say so in the notes)")
        elif text.lstrip().startswith("STATUS:"):
            problems.append(f"{at} is a STATUS placeholder, not what was said")
        if not isinstance(entry.get("speaker"), str) or not entry.get("speaker"):
            problems.append(f"{at} has no speaker")
        if "time" in entry and not isinstance(entry["time"], str):
            problems.append(f"{at} time should be text like \"1:04:00\"")


def check_session(name, session, order, only_when_used, problems):
    if not isinstance(session, dict):
        problems.append(f"{name} should be an object")
        return
    for key in session:
        if key in order or key in SESSION_NOTES:
            continue
        if name == "session1" and key == "teaching":
            problems.append("session1.teaching: Session 1 uses mainTeaching (teaching is Session 2's key)")
        elif key in WRONG_NAMES:
            problems.append(f"{name}.{key}: use {WRONG_NAMES[key]}")
        else:
            problems.append(f"{name}.{key} is not a section the app knows, so it won't be shown")
    for key in order:
        if key not in session and key not in only_when_used:
            problems.append(f"{name}.{key} is missing (use null if the class had no such part)")
    present = [k for k in session if k in order]
    if present != [k for k in order if k in session]:
        problems.append(f"{name}: sections are out of order; expected {', '.join(k for k in order if k in session)}")

    for key, value in session.items():
        where = f"{name}.{key}"
        if value is None:
            continue
        if key in SESSION_NOTES:
            if not isinstance(value, str):
                problems.append(f"{where} should be text")
        elif key in ENTRY_LISTS:
            if not isinstance(value, list):
                problems.append(f"{where} should be a list of entries or null, not {type(value).__name__}")
            else:
                check_entries(where, value, problems)
        elif key in PRAYERS:
            if not isinstance(value, dict):
                problems.append(f"{where} should be an object with text and time, or null")
        elif key == "shantidevaReading":
            if isinstance(value, list):
                check_entries(where, value, problems)
            elif isinstance(value, dict):
                if "readBy" in value:
                    problems.append(f"{where}.readBy: use reader")
            else:
                problems.append(f"{where} should be an object (reader, chapter, startVerse, endVerse, time, text) or null")
        elif key == "pairedDiscussion":
            if not isinstance(value, dict) or value.get("status") != "removed":
                problems.append(f"{where} should be {{\"status\": \"removed\", \"time\": ..., \"note\": ...}} or null")


def check_file(path):
    problems = []
    try:
        with open(path, encoding="utf-8-sig") as f:
            t = json.load(f)
    except (OSError, ValueError) as e:
        return [f"can't be read as JSON: {e}"]
    if not isinstance(t, dict):
        return ["should be an object"]
    for key in TOP_REQUIRED:
        if key not in t:
            problems.append(f"{key} is missing")
    for key in t:
        if key not in TOP_REQUIRED and key not in TOP_OPTIONAL:
            problems.append(f"{key} is not a known top-level key")
    expected = os.path.basename(path)[len("transcript-"):-len(".json")]
    if t.get("classId") != expected:
        problems.append(f"classId is {t.get('classId')!r} but the file is named for {expected}")
    if "session1" in t:
        check_session("session1", t["session1"], SESSION1, set(), problems)
    if "session2" in t:
        check_session("session2", t["session2"], SESSION2, SESSION2_ONLY_WHEN_USED, problems)
    return problems


def main():
    paths = sorted(glob.glob(os.path.join("transcripts", "transcript-*.json")))
    if not paths:
        print("No transcripts found. Run this from the repo root.")
        return 1
    bad = 0
    for path in paths:
        problems = check_file(path)
        if problems:
            bad += 1
            print(f"\n{path}")
            for p in problems:
                print(f"  - {p}")
    if bad:
        print(f"\n{bad} of {len(paths)} transcripts need fixing.")
        return 1
    print(f"All {len(paths)} transcripts match the structure in transcripts/TRANSCRIPTION_GUIDE.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

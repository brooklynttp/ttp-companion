# TTP Companion App

A web-based companion site for the KMC Brooklyn Teacher Training Program (TTP), taught by **Kadam Kyle**.

Students can review weekly practices, read KK's teaching commentary, access the root texts (Meaningful to Behold and Guide to the Bodhisattva's Way of Life), listen to class recordings, and read full class transcripts.

---

## Directory Structure

```
brooklynttp/
│
├── index.html                          ← The app (single-page, all UI + logic)
├── search.html                         ← Search across the texts, commentary, practices and KK's words in the transcripts
├── texts.html                          ← Shantideva verse by verse: tap a verse for MTB, KK's commentary on it and that week's practice
├── README.md                           ← This file
│
├── .github/
│   ├── workflows/class-emails.yml      ← Emails subscribers when a new class goes up
│   ├── scripts/announce_class.py       ← Builds and sends that email through Buttondown
│   ├── workflows/check-transcripts.yml ← Checks pushed transcripts; opens an issue if one doesn't match the guide
│   ├── scripts/check_transcripts.py    ← The check itself (run it by hand before publishing)
│   ├── workflows/build-text-links.yml  ← Rebuilds texts/text-links.json when classes, transcripts or texts change
│   └── scripts/build_text_links.py     ← Works out what the Texts page shows for each verse
│
├── classes/
│   ├── manifest.json                   ← List of class IDs to load
│   ├── 2025-11-02.json                 ← Weekly class file (one per class)
│   ├── 2025-11-09.json
│   ├── ...
│   ├── 2026-01-18.json
│   ├── class-TEMPLATE.json             ← Template for creating new class files
│   └── CLASS_FILE_GUIDE.md             ← How to assemble weekly class JSON files
│
├── texts/
│   ├── mtb-sections.json               ← Full text of Meaningful to Behold (paragraphed, sectioned)
│   ├── shantideva.json                 ← Full text of Guide to the Bodhisattva's Way of Life (by chapter/verse)
│   ├── prayers-for-meditation.json     ← Prayers for Meditation (by prayer section)
│   ├── Prayers_for_Meditation.txt      ← Human-readable prayer reference
│   └── mtb-reference-guide.md          ← Paragraph ID lookup for MTB sections
│
└── transcripts/
    ├── transcript-2025-11-02.json      ← Processed class transcript (one per class)
    ├── transcript-2025-11-09.json
    ├── ...
    └── TRANSCRIPTION_GUIDE.md          ← How to process raw audio transcripts
```

---

## Search (search.html)

One search box over Shantideva's verses, Meaningful to Behold, KK's commentary, the weekly practices and KK's own words in the class transcripts. It reads the same files the app does, so a newly published class is searchable with nothing extra to build or upload.

- **Students aren't searched.** Only segments whose speaker is `Kadam Kyle` are read from the transcripts.
- **Names are hidden.** Class members' names can't be searched for and show as `[name]` in results. The names come from the transcripts' speaker labels, plus the `EXTRA_NAMES` list near the top of the script for people who are named but never labelled as a speaker. Add to that list if a name slips through.
- **Results open the class page at the passage**, using links like `index.html?class=2026-12-06&open=transcript&t=1:04:00&find=...` (see `followSearchLink` in index.html).
- It isn't linked from the app's header yet; open `search.html` directly.

---

## Texts (texts.html)

Shantideva's Guide, chapter by chapter. Tapping a verse shows up to four kinds of thing, always in the same order and each in its own labelled, coloured block:

1. **📘 Meaningful to Behold** on that verse. The book marks verse numbers in square brackets (`[23] Now that we have found...`), and a verse's commentary runs from its marker to the next one, together with the headings that introduce it.
2. **📖 Teaching points**: the commentary points from the class file that KK taught after reading that passage.
3. **☸ Practice**: the practice for that week.
4. **📝 From the transcript**: the first things KK said after he finished reading the passage, in his own words, with a link that opens the transcript there. Sentences that name a class member are left out (the names come from the transcripts' speaker labels plus `EXTRA_NAMES` in the script).

None of this is entered by hand. `.github/scripts/build_text_links.py` works it out from the class files, transcripts and texts and writes `texts/text-links.json`:

- **Readings** are found by matching KK's words in the transcript against the book, which is why transcripts keep his readings as he spoke them.
- **Each commentary point** in a class file is located in the transcript by its wording (its `quote` counts double) and tied to the reading that came before that place. Opening remarks at the start of a session go with the reading they introduce. A point can follow two readings.
- A point taught in the teaching but not after a reading (for example when KK taught first and read afterwards) is listed under "Also taught in this class" for the pages that class covered. Points that answer practice reports are not tied to the text and only appear on the class page.

`python3 .github/scripts/build_text_links.py --report` prints every reading and every point's match, class by class; check it after publishing a class. The workflow `build-text-links.yml` rebuilds the file on every push that touches a class file, transcript or text, so a new class appears on the Texts page without any extra step.

Links into the page look like `texts.html?c=4&v=23`. It isn't linked from the app's header yet.

---

## How It All Connects

### Data Flow

```
Raw audio transcript (.txt)
        │
        ▼  [transcripts/TRANSCRIPTION_GUIDE.md]
Processed transcript JSON ──────────────────────► transcripts/transcript-YYYY-MM-DD.json
        │
        ▼  [classes/CLASS_FILE_GUIDE.md]
Weekly class JSON ──────────────────────────────► classes/YYYY-MM-DD.json
                                                         │
                                                         ▼
                                                  classes/manifest.json (add the new ID)
                                                         │
                                                         ▼
                                                    index.html (loads everything at runtime)
```

### What index.html Loads at Runtime

When a user opens the app, `index.html` does the following:

1. **Fetches `classes/manifest.json`** — gets the ordered list of class IDs
2. **Fetches each `classes/{id}.json`** in parallel — loads all weekly class data
3. **Renders the most recent class** — shows practice, commentary, root text sections, recording link, transcript
4. **Lazy-loads text content on demand:**
   - When user opens "Meaningful to Behold" → fetches `texts/mtb-sections.json`, pulls paragraphs by ID range
   - When user opens "Guide to the Bodhisattva's Way of Life" → fetches `texts/shantideva.json`, pulls verses by chapter/number
   - When user opens "Class Transcript" → fetches `transcripts/transcript-{id}.json`

The text files (`mtb-sections.json`, `shantideva.json`) are cached after first load so subsequent classes don't re-fetch them.

---

## Source Text Files (texts/)

These are the authoritative reference texts. They serve two purposes: the app loads them at runtime to display root text content, and the transcription workflow uses them for verbatim replacement of prayers and Shantideva verses.

### mtb-sections.json

The full text of **Meaningful to Behold** by Geshe Kelsang Gyatso, organized into sections with globally numbered paragraphs.

```json
{
  "title": "Meaningful to Behold",
  "sections": {
    "section-slug": {
      "title": "Section Title",
      "paragraphs": [
        { "id": 173, "text": "Paragraph content..." },
        { "id": 174, "text": "Next paragraph..." }
      ]
    }
  }
}
```

Paragraph IDs are globally unique across the entire book (1 through ~1985). Class files reference MTB content by paragraph range — the app pulls the matching paragraphs at display time. See `texts/mtb-reference-guide.md` for a complete lookup of section slugs and paragraph ID ranges.

### shantideva.json

The full text of **Guide to the Bodhisattva's Way of Life** by Shantideva, organized by chapter and verse number.

```json
{
  "chapters": {
    "1": {
      "title": "An Explanation of the Benefits of Bodhichitta",
      "verses": {
        "1": "Verse text with\nnewlines between lines...",
        "2": "Next verse..."
      }
    }
  }
}
```

Class files reference Shantideva content by chapter and verse range — the app pulls the matching verses at display time.

### prayers-for-meditation.json

The full text of **Prayers for Meditation** (Brief Preparatory Prayers for Meditation), from Appendix I of Heart Jewel. Organized by prayer section with slug keys.

```json
{
  "prayers": {
    "liberating-prayer": {
      "title": "Liberating Prayer — Praise to Buddha Shakyamuni",
      "text": "O Blessed One, Shakyamuni Buddha,\nPrecious treasury of compassion..."
    },
    "stages-of-the-path": {
      "title": "Prayer of the Stages of the Path",
      "verses": {
        "1": "The path begins with strong reliance...",
        "2": "This human life with all its freedoms..."
      }
    }
  },
  "session_order": {
    "session1_full": ["liberating-prayer", "going-for-refuge", ...],
    "session2_abbreviated": ["liberating-prayer", "bodhisattva-vows", ...],
    "closing": ["dedication", "prayers-for-the-virtuous-tradition", ...]
  }
}
```

This file is primarily used as the authoritative source for transcript processing — prayer sections in the raw transcript should be replaced verbatim with the text from this file. The `session_order` maps document which prayers are used in Session 1 (full practice), Session 2 (abbreviated), and closing.

**Note:** The app does not currently load this file at runtime (prayers are rendered in the transcript JSON, not as a separate expandable section). This may change in the future if a standalone "Prayers" section is added to the UI.

---

## Weekly Class Files (classes/)

Each class gets its own JSON file in `classes/`. The file is named by date: `YYYY-MM-DD.json`.

### manifest.json

A simple list of class IDs in chronological order. The app uses this to know which class files to fetch.

```json
{
  "classes": [
    "2025-11-02",
    "2025-11-09",
    "2025-11-16",
    "2025-11-30",
    "2025-12-07",
    "2025-12-14",
    "2026-01-04",
    "2026-01-11",
    "2026-01-18"
  ]
}
```

When adding a new class, add its ID to this array.

### Class File Schema

See `classes/class-TEMPLATE.json` for the full template. Key fields:

```json
{
  "id": "2026-01-18",
  "date": "Jan 18",
  "year": "2026",
  "topic": "Love in Action",
  "recording": "https://drive.google.com/file/d/.../view?usp=share_link",

  "practice": {
    "title": "Do Everything with Love",
    "steps": ["Step 1...", "Step 2..."],
    "quote": "Optional KK quote"
  },

  "commentary": [
    {
      "title": "Teaching Point Title",
      "content": ["Paragraph 1...", "Paragraph 2..."],
      "quote": "Optional KK quote"
    }
  ],

  "mtb": {
    "startParagraph": 184,
    "endParagraph": 188
  },

  "shantideva": {
    "chapter": 1,
    "startVerse": 15,
    "endVerse": 25
  },

  "preview": {
    "startParagraph": 189,
    "endParagraph": 217
  }
}
```

**How root text references work:** The `mtb`, `shantideva`, and `preview` fields don't contain the actual text — they contain *pointers* (paragraph ranges, chapter/verse ranges) into the source text files. When the user clicks to expand these sections, the app fetches the source JSON and pulls the matching content. This means:

- You never duplicate text across class files
- If a typo is fixed in `mtb-sections.json`, it's fixed everywhere
- Class files stay small and focused on the curated content (practice, commentary, data shares)

For the full guide to assembling class files, see `classes/CLASS_FILE_GUIDE.md`.

---

## Transcript Files (transcripts/)

Processed class transcripts live in `transcripts/` as `transcript-YYYY-MM-DD.json`. These are structured into sessions with named sections:

```json
{
  "session1": {
    "classIntro": [...],
    "chantedPrayers": { "time": "25:17 - 41:12", "text": "..." },
    "guidedMeditation": [...],
    "postMeditation": [...],
    "shantidevaReading": [...],
    "postReading": [...],
    "practiceReports": [...],
    "mainTeaching": [...]
  },
  "session2": {
    "chantedPrayers": { "time": "2:30:30 - 2:34:01", "text": "..." },
    "guidedMeditation": [...],
    "teaching": [...],
    "conclusion": [...]
  }
}
```

Teaching segments are arrays of speaker objects:

```json
{ "speaker": "Kadam Kyle", "time": "49:22", "text": "Teaching content..." }
```

Prayer sections use the `text` field with the full verbatim prayer text (replaced from `prayers-for-meditation.json` during transcript processing — never the raw transcription software output).

For the full guide to processing raw transcripts, see `transcripts/TRANSCRIPTION_GUIDE.md`.

---

## Workflow: Adding a New Class

1. **Process the raw transcript** → Follow `transcripts/TRANSCRIPTION_GUIDE.md` → Save as `transcripts/transcript-YYYY-MM-DD.json`
2. **Assemble the class file** → Follow `classes/CLASS_FILE_GUIDE.md` → Save as `classes/YYYY-MM-DD.json`
3. **Update the manifest** → Add the new class ID to `classes/manifest.json`
4. **Add the recording link** → Update the `recording` field in the class JSON once the Google Drive link is available
5. **Test** → Open `index.html`, verify the new class appears in the chip selector and all sections render correctly

Pushing a new class file to `main` also emails subscribers (see below), so push it once it's ready to be seen.

---

## Email Updates (Buttondown)

People sign up with the **Get notified when new classes are added** box at the bottom of each class page. It posts to Buttondown (newsletter `davidherson`), which sends them a confirmation email and handles unsubscribes. The subscriber list lives in Buttondown, never in this repo.

`.github/workflows/class-emails.yml` sends the emails, using `.github/scripts/announce_class.py`:

- **Automatic:** when a push to `main` adds the class file for the newest class (`classes/YYYY-MM-DD.json`), it waits until the class is live on the site, then emails every subscriber the topic, the week's practice, the commentary topics, next week's reading and a link. Edits to a class that's already up, and filling in an older week, send nothing.
- **Once per class:** each email gets the Buttondown address `class-YYYY-MM-DD`, and Buttondown refuses a second email with the same one.
- **By hand:** Actions → Class emails → Run workflow, with a class date and `draft` (save the email in Buttondown to preview it; nothing is sent) or `send` (email every subscriber).
- **Needs** the `BUTTONDOWN_API_KEY` repository secret (Settings → Secrets and variables → Actions → Secrets).
- **If an automatic run fails,** it opens an issue in this repo (so the owner is notified); the run's page in the Actions tab says why.

---

## Documentation

| File | Purpose |
|------|---------|
| `README.md` | This file — project overview and architecture |
| `transcripts/TRANSCRIPTION_GUIDE.md` | How to process raw `.txt` transcripts into clean transcript JSON |
| `classes/CLASS_FILE_GUIDE.md` | How to assemble weekly class companion JSON from a clean transcript |
| `texts/mtb-reference-guide.md` | Paragraph ID and section slug lookup for Meaningful to Behold |
| `classes/class-TEMPLATE.json` | Template for creating new weekly class files |

---

## Series: Transforming Through Patience

| # | Date | Class ID | Topic |
|---|------|----------|-------|
| 1 | Nov 2, 2025 | `2025-11-02` | Introduction |
| 2 | Nov 9, 2025 | `2025-11-09` | The Traveler |
| 3 | Nov 16, 2025 | `2025-11-16` | Precious Human Life |
| 4 | Nov 30, 2025 | `2025-11-30` | Bodhichitta |
| 5 | Dec 7, 2025 | `2025-12-07` | Benefits of Bodhichitta |
| 6 | Dec 14, 2025 | `2025-12-14` | Aspiring & Engaging |
| 7 | Jan 4, 2026 | `2026-01-04` | Equanimity |
| 8 | Jan 11, 2026 | `2026-01-11` | Equanimity Practice |
| 9 | Jan 18, 2026 | `2026-01-18` | Love in Action |

---

*Last updated: February 2, 2026*

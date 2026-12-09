# TTP Transcription Guide

A comprehensive reference for processing raw speaker-diarized audio transcripts from the Brooklyn Tharpa Tradition Program (TTP) into clean, structured transcript data.

For assembling the weekly class companion page (practices, commentary, root text, recording links, etc.), see the separate **[CLASS_FILE_GUIDE.md](../classes/CLASS_FILE_GUIDE.md)**.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Source Materials](#source-materials)
3. [Raw Transcript Format](#raw-transcript-format)
4. [Speaker Identification](#speaker-identification)
5. [Class Structure & Two-Session Flow](#class-structure--two-session-flow)
6. [Prayers](#prayers)
7. [Jibber-Jabber: What to Exclude](#jibber-jabber-what-to-exclude)
8. [Special Character & Encoding Cleanup](#special-character--encoding-cleanup)
9. [Transcript JSON Output Structure](#transcript-json-output-structure)
10. [Transcript Quality Control Checklist](#transcript-quality-control-checklist)
11. [Technical Tools & Commands](#technical-tools--commands)

---

## Project Overview

The TTP (Tharpa Tradition Program) is a Buddhist study group at KMC Brooklyn. The current series, **"Transforming Through Patience,"** runs from November 2025 onward. The teacher is **Kadam Kyle (KK)**.

The class studies two primary texts:

- **Meaningful to Behold** by Geshe Kelsang Gyatso â€” the primary commentary being taught
- **Guide to the Bodhisattva's Way of Life** by Shantideva â€” the root verse text that Meaningful to Behold comments on

**This guide covers the first stage of the workflow:** taking a raw speaker-diarized `.txt` file and producing a clean transcript â€” speakers identified, jibber-jabber removed, encoding fixed, class structure mapped. The output of this stage feeds into the class file assembly process (documented separately in `../classes/CLASS_FILE_GUIDE.md`).

---

## Source Materials

The project repo should contain:

| File | Description |
|------|-------------|
| `../texts/shantideva.json` | Shantideva's root verses, organized by chapter and verse number |
| `../texts/mtb-sections.json` | Geshe Kelsang's commentary, organized by section with numbered paragraphs |
| `../texts/prayers-for-meditation.json` | Authoritative prayer texts used in TTP classes (Liberating Prayer, refuge, Lamrim prayer, dedications, etc.) |
| `TTP_MMDDYY.txt` | Raw speaker-diarized transcript files (one per class) |
| `index.html` | The companion app â€” loads class files and source texts at runtime |

See the project `../README.md` for the full directory structure and how all the files connect.

---

## Raw Transcript Format

Transcripts come from speaker-diarized audio processing. Each speaker segment looks like this:

```
[Speaker 3] (0:22 - 0:55)
I'm annoyed at myself. I had so many packages to bring today that I left my book bag on.
```

The format is:

```
[Speaker N] (START_TIME - END_TIME)
Content text, which may span multiple paragraphs.

Additional paragraphs are separated by blank lines.

[Speaker M] (START_TIME - END_TIME)
Next speaker's content...
```

Key characteristics of the raw format:

- Speaker numbers are **arbitrary and inconsistent across transcripts.** Speaker 1 in one transcript is not the same as Speaker 1 in another. The diarization software assigns numbers fresh each time.
- Timestamps are in `H:MM:SS` or `M:SS` format.
- **Timestamps may occasionally be missing.** If a transcript arrives without timestamps, request a re-export with timestamps included. Timestamps are essential for verifying chronological ordering, detecting KK speaker splits, and mapping section boundaries. Processing without them is possible but significantly harder and error-prone.
- A single real person may be assigned **multiple speaker numbers** within the same transcript. The software sometimes splits one person into two or more speaker IDs, especially if there's a pause or change in audio quality.
- Chanted prayers (which are spoken in unison by the group) typically get assigned to a single speaker number, but the content is communal.
- The transcript captures **everything** the microphone picks up â€” pre-class chatter, break-time socializing, post-class goodbyes, and all sorts of ambient conversation. Much of this needs to be filtered out.

---

## Speaker Identification

### The Teacher: Kadam Kyle (KK)

Kadam Kyle is the primary teacher. Identifying KK's speaker number is the **first and most critical step** for each transcript. KK's segments will be:

- **The longest segments** in the transcript (often 5-15+ minutes of continuous teaching)
- **The most substantive content** â€” Dharma teachings, text readings, meditation instructions, class logistics
- Present in **both sessions** of the class

**How to identify KK:**

1. Look at the speaker number that appears most frequently with long durations.
2. Check for teaching-style content: reading from Meaningful to Behold, giving meditation instructions, referencing "Geshe-la" or "Shantideva," explaining Buddhist concepts.
3. Look for class management language: "we're going to begin," "let's take a look at the book," "we'll take a break," "let's dedicate here."

**Important:** KK's speaker number **changes from transcript to transcript.** In one file KK might be Speaker 1, in another Speaker 5. Never assume.

### KK Split Across Multiple Speaker Numbers

This is one of the most common issues you'll encounter. The diarization software frequently assigns KK **two or more different speaker numbers** within the same transcript. This happens because:

- KK's voice sounds different when teaching (projecting, formal tone) vs. reading from the text vs. having a casual exchange with a student
- Audio quality shifts (moving closer to or farther from the mic, turning to address different parts of the room)
- Pauses between segments cause the software to "forget" the previous speaker identity
- The software may interpret KK reading a quote in a different cadence as a new speaker

**How to detect this:** After your initial speaker count, if you see two or three speaker numbers that all have high segment counts and long durations, and both contain teaching-style content, they're probably both KK. Verify by checking:

1. **Content continuity** â€” Does Speaker 1 start explaining a concept and then Speaker 5 continues the exact same thought? That's one person.
2. **Timestamp adjacency** â€” If Speaker 1 ends at 45:30 and Speaker 5 starts at 45:31 with no natural speaker change, they're the same person.
3. **Teaching voice vs. reading voice** â€” KK reading aloud from Meaningful to Behold may get a different number than KK giving his own commentary on what he just read.
4. **No student-style content** â€” If both speaker numbers only contain teaching, commentary, and class management language (never questions or practice shares), they're almost certainly both KK.

**How to handle it:** When building the transcript, combine all KK speaker numbers into a single speaker attribution. The content should flow as one continuous teaching, ordered by timestamp. Don't create separate sections for "KK as Speaker 1" and "KK as Speaker 5" â€” merge them into the natural chronological flow of the class.

```bash
# Example: Check if two speakers are both KK by looking at their content
# If both contain teaching-style content, they're likely the same person
grep -A3 "\[Speaker 1\]" TTP_MMDDYY.txt | head -20
grep -A3 "\[Speaker 5\]" TTP_MMDDYY.txt | head -20
```

### The Prayer Chanter

Chanted prayers are led by one person but recited by the whole group. In the transcript, this typically shows up as a single speaker number with a long block of prayer text. The prayer chanter:

- Usually gets a **different speaker number from KK** (the diarization software hears the group voice differently than KK's solo teaching voice)
- Has been observed as Speaker 2, Speaker 3, and other numbers across different transcripts
- Can be identified by the distinctive prayer content (see [Prayers](#prayers) section)

### Students

Students appear in practice-sharing / "data share" segments and occasional questions. Some students appear by name in discussions. The transcript may assign several speaker numbers to students â€” some of whom are actually the same person split by the software.

For the output, student names are identified where possible (from context â€” KK sometimes addresses them by name, or they introduce themselves). Where names aren't clear, use "Student" or "Class member."

**Known recurring students** (names may appear across multiple transcripts):

- **Anne** â€” There are actually two Annes in the group: Anne K and Anne P. Typically only one speaks in a given class, so just "Anne" is fine. If KK says "Anne K" or "Anne P," use the full distinction. Otherwise, default to "Anne."
- **Mary Ann** — Correct spelling (not "Marianne"). TurboScribe sometimes renders her name as "Marianne" — always correct to "Mary Ann."
- **Ben** — A regular student who speaks rarely.
- Other recurring names include Sumit, Fran, Dale, Mimi, Adriana, Jose, Ryan, Suzanne, Neil, Kristin, Grady, Byron, Alexis, Sharon, Margaret, Maura, Natalie.

---

## Class Structure & Two-Session Flow

### Standard Two-Session Format

A typical TTP class has **two sessions** separated by a dinner break. This is the norm, not the exception. Here is the full flow:

```
â•”â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•—
â•‘          PRE-CLASS (exclude)             â•‘
â•‘  Casual chatter as people arrive         â•‘
â• â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•£
â•‘                                          â•‘
â•‘  SESSION 1 (approx. 4:30 PM - 5:30 PM)  â•‘
â•‘                                          â•‘
â•‘  1. [Optional] Pre-Prayers Introduction  â•‘
â•‘     KK may share a brief reading,        â•‘
â•‘     thought, or framing before prayers.  â•‘
â•‘     NOT always present.                  â•‘
â•‘                                          â•‘
â•‘  2. Opening Prayers (chanted)            â•‘
â•‘     - Heart Jewel / Prayers for          â•‘
â•‘       Meditation                         â•‘
â•‘     - Includes refuge, mandala offering, â•‘
â•‘       Lamrim prayers                     â•‘
â•‘     - Led by prayer chanter, joined      â•‘
â•‘       by group                           â•‘
â•‘                                          â•‘
â•‘  3. Guided Meditation                    â•‘
â•‘     KK leads a meditation related to     â•‘
â•‘     the current topic. Ends with:        â•‘
â•‘     "in our own time, we can gradually   â•‘
â•‘      arise from our practice"            â•‘
â•‘                                          â•‘
â•‘  4. Session 1 Teaching                   â•‘
â•‘     Could be any combination of:         â•‘
â•‘     - Text reading & commentary          â•‘
â•‘     - Practice sharing / Data shares     â•‘
â•‘     - Discussion of the week's practice  â•‘
â•‘     - Topical teaching                   â•‘
â•‘     The content varies by class.         â•‘
â•‘                                          â•‘
â•‘  5. Session 1 Dedication                 â•‘
â•‘     Brief dedication of merit:           â•‘
â•‘     "through the virtues we've collected â•‘
â•‘      through practicing, meditating,     â•‘
â•‘      discussing, may all living beings   â•‘
â•‘      find lasting peace of mind,         â•‘
â•‘      enlightenment"                      â•‘
â•‘                                          â•‘
â• â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•£
â•‘        DINNER BREAK (exclude)            â•‘
â•‘  ~15-30 min of socializing, chatter      â•‘
â• â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•£
â•‘                                          â•‘
â•‘  SESSION 2 (approx. 6:00 PM - 7:30 PM)  â•‘
â•‘                                          â•‘
â•‘  6. Session 2 Opening Prayers            â•‘
â•‘     Shorter than Session 1. Usually:     â•‘
â•‘     - Prayers for Meditation             â•‘
â•‘     - Refuge & bodhisattva vows retaken  â•‘
â•‘     Often does NOT include the full      â•‘
â•‘     mandala offering or Lamrim prayers   â•‘
â•‘                                          â•‘
â•‘  7. Brief Meditation                     â•‘
â•‘     Shorter meditation connecting to     â•‘
â•‘     the vows or topic                    â•‘
â•‘                                          â•‘
â•‘  8. Session 2 Teaching                   â•‘
â•‘     Usually the main text study:         â•‘
â•‘     - Reading from Meaningful to Behold  â•‘
â•‘     - Discussion of Shantideva's verses  â•‘
â•‘     - KK's commentary and examples       â•‘
â•‘     But could also be data shares or     â•‘
â•‘     continued discussion from Session 1  â•‘
â•‘                                          â•‘
â•‘  9. Agreed Practice for the Week         â•‘
â•‘     KK and group discuss what to         â•‘
â•‘     practice between now and next class  â•‘
â•‘                                          â•‘
â•‘  10. Closing Dedication                  â•‘
â•‘      Brief dedication, sometimes with    â•‘
â•‘      the "nine-line prayer" or similar   â•‘
â•‘                                          â•‘
â•šâ•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
â•‘         POST-CLASS (exclude)             â•‘
â•‘  Goodbyes, casual chat                   â•‘
â•šâ•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
```

### Variations to Watch For

- **Pre-Prayers Introduction:** Sometimes KK begins with a short reading or thought *before* the opening prayers. This is class content and should be included. Not every class has this â€” check whether KK is speaking substantively before the prayers start. Some transcripts begin directly with prayers.
- **Single-Session Classes:** Occasionally a class may only have one session. This is the exception. You can tell because there won't be a mid-class dedication, break chatter, or second set of opening prayers.
- **Session Content Swaps:** The teaching and data shares don't always fall in the same session. Sometimes Session 1 is teaching and Session 2 is data shares; sometimes it's reversed. Follow the actual content, not assumptions about order.
- **Announcements:** KK sometimes makes announcements about upcoming courses or events, usually near the end of Session 1 or beginning of Session 2. These are generally included in the transcript as they're part of the class.

### Paired Discussion (Session 2) â€” Always Excluded

Session 2 typically includes a **paired discussion** segment where KK assigns students to talk in pairs or small groups. This is **always excluded** from the transcript â€” it's a structural rule, not a quality judgment. Even if the audio were perfectly clear, this content is private peer discussion, not class teaching.

**Start marker:** KK says something like "let's have a little time for discussion now" and then announces the pairings (e.g., "let's have Anne P and Anne K, Dale and Jose, Ryan and Sumit...").

**End marker:** KK reconvenes the group with something like "what should we practice this week," "what should we break on," or "all right, thanks everyone" followed by the practice-for-the-week discussion.

Everything between these two markers is excluded. The paired discussion is distinct from the **data shares / practice reports** in Session 1, which *are* included â€” those are students reporting to the whole group, not private side conversations.

### Key Transition Phrases

These phrases help you identify section boundaries:

| Phrase | Signals |
|--------|---------|
| "we're going to begin" / "let's begin" | Class starting (after optional pre-prayers intro) |
| "O Blessed One Shakyamuni Buddha..." | Opening prayers beginning |
| "in our own time, we can gradually arise from our practice" | End of meditation |
| "Welcome back everyone" / "Okay, welcome back" | Post-meditation transition to teaching |
| "let's take a look at the book" / "let's open to page..." | Text study beginning |
| "let's dedicate here" / "we can think through the virtues..." | End of a session |
| "we'll come back at [time]" / "we'll take a break" | Break between sessions |
| "O Blessed One Shakyamuni Buddha..." (second occurrence) | Session 2 prayers beginning |
| "let's have a little time for discussion" / assigns pairs | Paired discussion starting (Session 2 â€” EXCLUDE everything until reconvene) |
| "what should we work on this week" / "what should we break on" | Practice-for-the-week discussion (also marks END of paired discussion) |
| "we can make any personal prayers or dedications" | Final closing â€” class is over |

---

## Prayers

### Where Prayer Texts Live

The authoritative prayer texts are in **`../texts/prayers-for-meditation.json`** â€” this is the clean, published version of all prayers used in TTP classes. (A human-readable `.txt` version, `../texts/Prayers_for_Meditation.txt`, is also available for reference.)

The raw transcripts also contain the prayers as captured by the audio diarization, but these transcribed versions are **not reliable.** The software's attempt at transcribing chanted group recitation produces garbled words, mishearings, run-together lines, and mangled Dharma terms. The transcribed prayers should **never** be used as-is.

### Critical Rule: Verbatim Replacement from Source Texts

**Prayers and Shantideva verses must be replaced with the exact published text, not cleaned-up versions of the transcript.**

This applies to two categories:

1. **Prayers** â€” Replace transcribed prayer content with the exact text from `../texts/prayers-for-meditation.json`. The diarization software cannot accurately capture group chanting, so every prayer section should be swapped wholesale with the published version.

2. **Shantideva verses** â€” When KK reads Shantideva verses aloud, replace the transcribed version with the exact text from `../texts/shantideva.json`. Match by verse number (format: `(15)`) and verify the content.

**What about Meaningful to Behold?** Leave MTB passages as the transcript has them. KK frequently stops mid-paragraph to insert his own commentary, students ask questions mid-reading, and the boundary between "KK reading the text" and "KK riffing on the text" is often blurry. Attempting verbatim replacement would require surgically splicing published text around these interjections, which isn't worth the effort or risk. Clean up encoding issues and obvious Dharma term misspellings in MTB readings, but don't try to replace them wholesale. (This may be revisited later.) Keep every reading in the transcript, in the place where he read it: the Texts page (`texts.html`) finds his readings by matching his words against the book, and ties each commentary point to the reading that came before it.

**Why prayers and Shantideva are different:** Prayers are chanted as complete, uninterrupted blocks â€” there's a clear start and end with no commentary mixed in. Shantideva verses are similarly discrete units that KK reads as standalone passages. Both have clean boundaries that make wholesale replacement straightforward and reliable.

### Opening Prayers (Session 1) â€” Full Practice

The Session 1 opening is a longer practice that typically includes all of the following in order:

1. **Prayers for Meditation** â€” begins with "O Blessed One Shakyamuni Buddha, Precious Treasury of Compassion..."
2. **Refuge and Bodhichitta** â€” "I and all sentient beings, until we achieve enlightenment, go for refuge to Buddha, Dharma, and Sangha... Through the virtues I collect by giving and other perfections, may I become a Buddha for the benefit of all" (recited 3x)
3. **Four Immeasurables** â€” "May everyone be happy, may everyone be free from misery, may no one ever be separated from their happiness, may everyone have equanimity, free from hatred and attachment"
4. **Seven-Limb Prayer** â€” "In the space before me is the living Buddha Shakyamuni, surrounded by all the Buddhas and Bodhisattvas..."
5. **Mandala Offering** â€” "The ground sprinkled with perfume and spread with flowers..." (short mandala) followed by a longer mandala offering
6. **Lamrim Prayer (Je Tsongkhapa's)** â€” "The path begins with strong reliance on my kind teacher..." through to "...gain the state of Vajradhara"
7. **Receiving Blessings** â€” "From the hearts of all the holy beings, streams of light and nectar flow down..."

### Session 2 Opening Prayers â€” Abbreviated Practice

Session 2 typically uses a shorter version:

1. **Prayers for Meditation** (same as above)
2. **Retaking Bodhisattva Vows** â€” "Please listen to what I now say. From this time forth, until I attain enlightenment, I go for refuge to the Three Jewels..."
3. **Retaking Tantric Vows** â€” "I go for refuge to the Guru and Three Jewels. Holding Vajra and Bell, I generate as the deity and make offerings..."
4. Brief meditation connecting to the vows

### Closing Dedications

Dedications are typically brief and spoken (not chanted). The standard formula is:

> "Through the virtues we've collected through practicing, meditating, discussing â€” may all living beings find lasting peace of mind, enlightenment."

Sometimes followed by "we can make any personal prayers or dedications."

Occasionally the closing uses the **"nine-line Migtsema prayer"** or another short dedication prayer.

### Labeling Prayers in the Transcript

When marking up the transcript, prayers should be labeled consistently:

- Session 1 prayers: label as **"Opening Prayers"** or **"Session 1 Prayers"**
- Session 2 prayers: label as **"Session 2 Prayers"** or **"Session 2 Opening Prayers"**
- Keep the labeling convention consistent across all class files

---

## Jibber-Jabber: What to Exclude

The raw transcripts capture everything the microphone hears. A significant amount of this is **not class content** and must be excluded. Here's where to look and what to cut:

### 1. Before Class Starts

The recording often begins before class formally starts. You'll see casual conversation about:

- People arriving, finding seats, setting up
- Chit-chat about personal lives, the weather, weekend plans
- Comments about the physical space (temperature, seating, candles)
- Fragments of overlapping casual conversations

**How to identify:** This is everything before KK's first substantive remark (either the pre-prayers introduction or the call to begin prayers). The content will feel distinctly casual and unrelated to Dharma.

**Example of pre-class chatter to exclude:**
```
[Speaker 3] (0:22 - 0:55)
I'm annoyed at myself. I had so many packages to bring today
that I left my book bag on...

I had a bag of protein powder for you. Oh, I've been very excited.
```

### 2. Between Sessions (Dinner Break)

After the Session 1 dedication and before Session 2 prayers, there's a break period. This shows up as:

- Casual conversation between students
- Fragments of unclear or garbled speech
- Sometimes literal `...` or ellipses where the software couldn't transcribe
- Short, disconnected utterances
- Talk about food, work, personal matters

**How to identify:** Look for the Session 1 dedication phrase, then skip forward until you find the Session 2 prayers beginning. Everything between those two markers is break chatter.

**Example of break chatter to exclude:**
```
[Speaker 3] (1:59:54 - 2:00:11)
... ... ...

[Speaker 6] (2:00:11 - 2:00:14)
... ... ...

[Speaker 3] (2:00:17 - 2:00:50)
... So I think that, I mean, we can't say that we're tired,
but that's what we would sort of say to our own group...
```

### 3. During Group Discussion / Data Shares

The data share segments contain **mostly good content** but can also include:

- Cross-talk where multiple people speak at once (shows up as garbled fragments)
- Brief social exchanges that aren't about the practice topic
- Laughter or reactions that the software tries to transcribe as words
- Very short interjections that don't carry meaningful content

**Use judgment here.** If a student is sharing a genuine reflection on their practice, keep it. If it's just "yeah, yeah, yeah" or "that's cool," it can be trimmed.

### 4. After Class Ends

After the final dedication ("we can make any personal prayers or dedications, thank you all"), some transcripts continue recording:

- Goodbyes
- People packing up
- Casual post-class conversation
- Plans for the next week unrelated to practice

**Everything after the final dedication is excluded.**

### 5. Paired Discussion (Session 2)

Session 2 includes a paired discussion where students talk in assigned pairs or small groups. This is **always excluded** regardless of audio quality â€” it's private peer conversation, not teaching content. See [Paired Discussion (Session 2) â€” Always Excluded](#paired-discussion-session-2--always-excluded) in the Class Structure section above for the exact start/end markers.

Note: This is different from the **data shares / practice reports** in Session 1, where individual students report to the whole group. Data shares are included; paired discussions are not.

### 6. Garbled / Nonsensical Text

The transcription software sometimes produces nonsensical output, especially when:

- Multiple people speak simultaneously
- Audio quality is poor
- The software mishears Dharma-specific terminology
- Background noise interferes

If a segment is genuinely unintelligible and clearly doesn't represent real class content, exclude it. If it's *mostly* intelligible with some errors, keep it and clean it up.

---

## Special Character & Encoding Cleanup

### Common Encoding Issues

The raw transcripts and HTML files can contain mangled Unicode characters. These are typically UTF-8 sequences that were misinterpreted or double-encoded. Common patterns:

| What You See | What It Should Be | Notes |
|---|---|---|
| `Ã¢â‚¬â„¢` | `'` (right single quote / apostrophe) | Most common issue |
| `Ã¢â‚¬Å“` | `"` (left double quote) | |
| `Ã¢â‚¬` or `Ã¢â‚¬\x9D` | `"` (right double quote) | |
| `Ã¢â‚¬"` | `â€”` (em dash) | |
| `Ã¢â‚¬"` | `â€“` (en dash) | |
| `ÃƒÂ©` | `Ã©` | Accented characters (e.g., in "Geshe") |
| `ÃƒÂ¶` | `Ã¶` | |
| `ÃƒÂ¼` | `Ã¼` | |
| `Ã‚Â·` | `Â·` (middle dot) | Used as a separator |
| `ÃƒÂ§` | `Ã§` | |
| `Ã°Å¸"Ëœ` | ðŸ“˜ (emoji, book) | Emoji encoding issues |
| `Ã°Å¸"Å“` | ðŸ“œ (emoji, scroll) | |
| `Ã°Å¸â„¢` | ðŸ™ (emoji, prayer hands) | |
| `ChÃƒÂ¶gyam` | `ChÃ¶gyam` | Specific to ChÃ¶gyam Trungpa Rinpoche |

### Dharma-Specific Terms to Watch For

The transcription software often mangles Buddhist/Sanskrit/Tibetan terms. Common corrections:

| Transcription Error | Correct Term |
|---|---|
| "Bodhicitta" / "bodhicitta" | "bodhichitta" (preferred Kadampa spelling) |
| "Shantidiva" | "Shantideva" |
| "Geshe-la" | "Geshe-la" (this is correct) |
| "Lamrim" / "Lam Rim" | "Lamrim" (one word, preferred) |
| "Pratimoksha" | "Pratimoksha" (this is correct) |
| "samsara" | "samsara" (this is correct) |
| "nirvana" | "nirvana" (this is correct) |
| Various garbled mantras | Cross-reference with prayer texts |

### Cleaning Process

When processing transcripts:

1. **First pass â€” Source text replacement:** Identify all prayer sections and Shantideva verse readings. Replace these wholesale with the exact published text from `../texts/prayers-for-meditation.json` and `../texts/shantideva.json`. Do not attempt to "fix" the transcription â€” just swap it out entirely. (MTB passages are left as-is from the transcript â€” see note above.)
2. **Second pass â€” Encoding cleanup:** Search for known mangled patterns (`Ã¢â‚¬`, `Ãƒ`, `Ã‚`) in KK's teaching content and MTB readings, and replace with correct characters.
3. **Third pass â€” Dharma terminology:** Read through for Dharma-specific terms in KK's commentary and correct mistranscriptions.
4. **Verification:** Spot-check that replaced prayer text matches the correct prayer sequence for that session (Session 1 = full practice, Session 2 = abbreviated).

---

## Transcript JSON Output Structure

The transcript JSON has a **specific key structure** that the companion app depends on. Using wrong key names will break rendering — sections will appear blank or show the wrong content.

### Fidelity Target

The transcript should retain **95%+ of the class content** (excluding break chatter, paired discussion cross-talk, and post-class conversation). This is a transcript, not a summary — capture what was said near-verbatim, with only light cleanup (removing filler words, fixing grammar for readability, replacing source text with published versions).

### Top-Level Keys

```json
{
  "classId": "YYYY-MM-DD",
  "date": "Month DD, YYYY",
  "teacher": "Kadam Kyle",
  "speakerMap": { "Speaker N": "Name", ... },
  "notes": "Processing notes — speaker merges, disambiguation, attendance, etc.",
  "session1": { ... },
  "session2": { ... }
}
```

`classId` is the class date, the same as in the file name (`2026-12-06`, not `dec06`).

### Session 1 Keys (in order)

**Every key below is in every transcript, in this order.** When the class had no such part, or it wasn't captured, the value is `null`. Don't leave a key out and don't invent new ones: the app shows a section only if it knows the key.

| Key | Type | Description |
|-----|------|-------------|
| `classIntro` | array or null | KK's remarks *before* chanted prayers (if any). Not every class has this. |
| `chantedPrayers` | `{text, time}` or null | Opening prayers — always carried forward from prior week's published text. |
| `guidedMeditation` | array or null | KK's meditation instructions. Ends at "arise from our practice." |
| `postMeditation` | array or null | KK's post-meditation transition — "welcome back," topic framing, daily-life observations. |
| `shantidevaReading` | `{time, reader, chapter, startVerse, endVerse, text}` or null | The Shantideva verse reading. Lowercase `d` (not `shantiDevaReading`), and `reader` (not `readBy`). Transcripts before June 2026 hold an array of entries here instead; the app shows both. |
| `postReading` | array or null | KK's brief transition after the reading before asking for practice reports. |
| `practiceReports` | array or null | **Student practice reports and KK's responses.** Do NOT use `dataShares` — that key is for the class file, not the transcript. |
| `mainTeaching` | array or null | KK's prepared MTB-based teaching. Do NOT use `teaching` for Session 1 — that key is for Session 2. |
| `announcements` | array or null | Upcoming events, course info, etc. |
| `dedication` | array or null | Session 1 closing dedication. An array with one entry, never a bare string. |

### Session 2 Keys (in order)

| Key | Type | Description |
|-----|------|-------------|
| `chantedPrayers` | `{text, time}` or null | Abbreviated opening prayers. |
| `guidedMeditation` | array | **Only when Session 2 had its own guided meditation.** Otherwise leave this key out. |
| `teaching` | array or null | Session 2 teaching, including any student data shares/questions that arise during teaching. Session 2 uses `teaching`, not `mainTeaching`. |
| `pairedDiscussion` | `{status, time, note}` or null | Always `"status": "removed"`. Include the pair assignments in the `note`. The app shows only a "Paired Discussion" line with the time; the note is for the record. |
| `practiceDiscussion` | array or null | End-of-class discussion about what to practice. |
| `conclusion` | array or null | Final remarks and closing dedication. |
| `closingPrayer` | `{text, time}` | **Only when a closing prayer was chanted** (e.g. the Prayer of the Virtuous Tradition). Otherwise leave this key out. |

### Where Things Without Their Own Key Go

Session 2 has no `announcements`, `dedication` or `questionAndAnswer` key. Put that material, in time order, into the section it happened in:

- Announcements at the start of Session 2 → the first entries of `teaching`.
- Announcements, a last question, or the dedication after the practice discussion → `conclusion`.
- A small-group discussion is a `pairedDiscussion`. An "agreed practice" exchange is the `practiceDiscussion`.

A short `note` on the first such entry ("Announcements", "Dedication") keeps track of what it is.

### When Something Wasn't Recorded or Transcribed

- **A whole session wasn't recorded:** give the session a `status` and a `note` ahead of its sections, and make every section `null`:

  ```json
  "session1": {
    "status": "not recorded",
    "note": "Session 1 was not recorded. This class's commentary was written up from notes taken in class.",
    "classIntro": null,
    "chantedPrayers": null
  }
  ```

  (and so on through `dedication`). The app shows the `note` to readers, so write it for them; who read and who reported belongs in the top-level `notes`.
- **One part is missing:** use `null` for that key and say why in the top-level `notes`.
- **Never leave a pointer in place of the words** (for example an entry whose text is "STATUS: content is in the Whale transcript, lines 351-486"). Readers see it as the teaching. Transcribe the part, or use `null`.
- Every entry in an array has real `text`. No stub entries like `{"status": "not recorded"}`.

### Entry Format

Each entry in the arrays is an object:

```json
{
  "speaker": "Kadam Kyle",
  "time": "1:12:00",
  "text": "Full text of what was said...",
  "note": "Optional context note (mainly for teaching entries)"
}
```

`speaker` and `text` are required. Leave `time` out only when it can't be worked out.

### What the App Shows

| Key | Shown as |
|-----|----------|
| `session1.classIntro` | Class Introduction |
| `session1.chantedPrayers`, `session2.chantedPrayers` | Chanted Prayers |
| `session1.guidedMeditation`, `session2.guidedMeditation` | Guided Meditation |
| `session1.postMeditation` | Post-Meditation |
| `session1.shantidevaReading` | Shantideva Reading |
| `session1.postReading` | Class Overview |
| `session1.practiceReports` | Practice Reports |
| `session1.mainTeaching` | Session 1 Teaching |
| `session1.announcements` | Announcements |
| `session1.dedication` | Dedication |
| `session2.teaching` | Teaching & Discussion |
| `session2.pairedDiscussion` | Paired Discussion (a one-line marker) |
| `session2.practiceDiscussion` | Practice Discussion |
| `session2.conclusion` | Conclusion & Dedication |
| `session2.closingPrayer` | Closing Prayer |

The search page searches KK's words in `guidedMeditation`, `postReading`, `practiceReports`, `mainTeaching`, `teaching`, `practiceDiscussion` and `conclusion`.

### Check Before Publishing

From the repo root:

```bash
python3 .github/scripts/check_transcripts.py
```

It lists anything that doesn't match this structure: a wrong or missing key, sections out of order, a plain object where an array belongs, an entry with no text. The same check runs on GitHub whenever a transcript is pushed and opens an issue if it fails.

If the structure ever changes, change it in four places together: this guide, `.github/scripts/check_transcripts.py`, `loadTranscript()` in `index.html`, and `TRANSCRIPT_PARTS` in `search.html`.

### Critical Key Name Rules

- **`practiceReports`** — not `dataShares`. A section saved as `dataShares` is not shown.
- **`mainTeaching`** — not `teaching` (for Session 1). Session 2 uses `teaching`.
- **`shantidevaReading`** — lowercase `d`. Not `shantiDevaReading`.
- **`postMeditation`** and **`postReading`** — separate sections, not merged into `guidedMeditation` or `shantidevaReading`.
- **Arrays or `null`** for every section made of entries — never a plain object or a string.

### Key Name Distinction: Transcript vs. Class File

The transcript and class file are **separate files with different schemas**:

| Concept | Transcript key | Class file key |
|---------|---------------|----------------|
| Student practice reports | `practiceReports` (array of speaker entries) | `dataShares` (array of summary strings) |
| KK's MTB teaching | `mainTeaching` (Session 1) / `teaching` (Session 2) | `commentary` (array of teaching point objects) |

Do not mix these up. The transcript captures near-verbatim dialogue; the class file captures curated summaries.

---

## Transcript Quality Control Checklist

Before considering a transcript "clean" and ready for class file assembly:

### Speaker Identification

- [ ] KK's speaker number(s) identified â€” all KK segments attributed correctly
- [ ] If KK was split across multiple speaker numbers, they've been merged
- [ ] Prayer chanter identified and labeled
- [ ] Student speakers identified by name where possible

### Structure Mapping

- [ ] Both sessions accounted for (unless confirmed single-session class)
- [ ] Session 1 and Session 2 boundaries clearly marked
- [ ] Pre-prayers introduction identified (if present)
- [ ] Prayers correctly identified and labeled for both sessions
- [ ] Meditation start/end marked
- [ ] Teaching segments identified
- [ ] Data share / practice sharing segments identified
- [ ] Practice discussion (final 10-15 min) identified

### Content Filtering

- [ ] Pre-class chatter removed
- [ ] Dinner break chatter removed
- [ ] Post-class chatter removed
- [ ] Garbled / nonsensical segments removed or flagged
- [ ] Cross-talk during discussions cleaned up

### Chronological Ordering

- [ ] Sections appear in the order they occurred â€” verified against timestamps
- [ ] "Class Introduction" content correctly placed (check actual timestamps, not section labels)
- [ ] Timestamps increase monotonically within each session

### Encoding & Terminology

- [ ] No mangled Unicode characters (`Ã¢â‚¬`, `Ãƒ`, `Ã‚`, `Ã°Å¸` patterns)
- [ ] Dharma terms spelled correctly (especially "bodhichitta")
- [ ] **Prayer sections replaced verbatim** from `../texts/prayers-for-meditation.json` (not cleaned-up transcript versions)
- [ ] **Shantideva verses replaced verbatim** from `../texts/shantideva.json`
- [ ] MTB readings cleaned for encoding and Dharma term errors (but left as transcribed, not replaced verbatim)

---

## Technical Tools & Commands

### Useful grep/sed Patterns

```bash
# Find all unique speaker numbers in a transcript
grep -o "\[Speaker [0-9]*\]" TTP_MMDDYY.txt | sort -u

# Count appearances per speaker (helps identify KK â€” usually the most frequent)
grep -o "\[Speaker [0-9]*\]" TTP_MMDDYY.txt | sort | uniq -c | sort -rn

# Find where prayers begin (look for the distinctive opening)
grep -n "Shakyamuni Buddha\|treasury of compassion" TTP_MMDDYY.txt

# Find session transitions
grep -n "gradually arise\|let's take a look\|take a break\|come back\|welcome back\|let's dedicate" TTP_MMDDYY.txt

# Find encoding issues
grep -n "Ã¢â‚¬\|Ãƒ\|Ã‚\|Ã°Å¸" TTP_MMDDYY.txt

# Find likely pre-class or break chatter (look for ... ellipsis patterns)
grep -n "\.\.\." TTP_MMDDYY.txt

# Check which speaker leads prayers
grep -B2 "Shakyamuni Buddha" TTP_MMDDYY.txt | grep "Speaker"

# Search for specific verse references
grep -n "verse\|([0-9]*)" TTP_MMDDYY.txt | head -20

# Find references to Meaningful to Behold page numbers
grep -n "page [0-9]\|page Roman\|turn to page" TTP_MMDDYY.txt
```

### Workflow Summary

1. **Identify speakers** â€” Run the grep commands above to figure out who's who
2. **Map the structure** â€” Find the prayer starts, meditation endings, dedications, and break to map out the two-session skeleton
3. **Trim jibber-jabber** â€” Identify and mark pre-class, break, and post-class content for exclusion
4. **Extract teaching content** â€” Pull out KK's teaching, text readings, and student shares
5. **Replace source texts verbatim** â€” Swap all prayers and Shantideva verse readings with exact published text from `../texts/prayers-for-meditation.json` and `../texts/shantideva.json`
6. **Clean encoding** â€” Fix mangled characters and Dharma term misspellings in KK's commentary and MTB readings
7. **Verify chronology** â€” Make sure everything is in timestamp order
8. **Quality control** â€” Run through the checklist above
9. **Hand off to class file assembly** â€” The clean transcript is now ready for the next stage (see `../classes/CLASS_FILE_GUIDE.md`)

---

## Appendix: Class Dates for This Series

| Class # | Date | File |
|---------|------|------|
| 1 | November 2, 2025 | `TTP_110225.txt` |
| 2 | November 9, 2025 | `TTP_110925.txt` |
| 3 | November 16, 2025 | `TTP_111625.txt` |
| 4 | November 30, 2025 | `TTP_113025.txt` |
| 5 | December 7, 2025 | `TTP_120725.txt` |
| 6 | December 14, 2025 | `TTP_121425.txt` |
| 7 | January 4, 2026 | `TTP_010426.txt` |
| 8 | January 11, 2026 | `TTP_011126.txt` |
| 9 | January 18, 2026 | `TTP_011826.txt` |
| 10 | February 1, 2026 | `TTP_020126.txt` |

---

*Last updated: December 9, 2026*

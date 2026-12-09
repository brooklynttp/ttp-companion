#!/usr/bin/env python3
"""Builds texts/text-links.json, which the Texts page (texts.html) reads.

It works out three things from the files already in this repository:

1. Which paragraphs of Meaningful to Behold explain each verse of Shantideva's Guide.
   MTB marks this itself with verse numbers in square brackets, e.g. "[23] Now that we have found...".

2. Which paragraphs Kadam Kyle read aloud in each class, and when. The transcripts keep his
   readings as he spoke them, so they are found by matching his words against the book.

3. For each commentary point in a class file, what he had read just before he taught it.
   Each point is located in the transcript by its wording, and is tied to the reading that
   came before that place.

Run it from the top of the repository:   python3 .github/scripts/build_text_links.py
Add --report to print what was matched, class by class.

It only uses the Python standard library. The GitHub workflow build-text-links.yml runs it
whenever a class file, a transcript or a text changes, so nobody has to run it by hand.
"""
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'texts', 'text-links.json')

# Transcript sections in the order they happen (prayers and the verse recitation hold no teaching)
SESSION1 = ['classIntro', 'guidedMeditation', 'postMeditation', 'postReading', 'practiceReports',
            'mainTeaching', 'announcements', 'dedication']
SESSION2 = ['guidedMeditation', 'teaching', 'practiceDiscussion', 'conclusion', 'closingPrayer']
TEACHING = {'mainTeaching', 'teaching'}
TEACHER = 'Kadam Kyle'

NGRAM = 4            # words in a row that must match for a hit between transcript and book
MIN_WORDS = 14       # paragraphs shorter than this are too short to recognise on their own
RUN_GAP = 150        # up to this many of his own words between paragraphs still counts as one reading
BEFORE, AFTER = 12, 8  # how far outside the class file's paragraph range a reading is accepted easily
LEAD_IN = 400        # opening remarks this short, before the first reading of a session, introduce that reading
STRONG_PART = 6      # one paragraph of a commentary point scoring this much ties the point to a second reading
WEAK_POINT = 10      # below this score a commentary point has not really been found in the transcript

# British spellings in the book against the American spellings of the transcripts
SPELLING = {
    'practise': 'practice', 'practised': 'practiced', 'practising': 'practicing', 'practises': 'practices',
    'fulfil': 'fulfill', 'skilful': 'skillful', 'unskilful': 'unskillful', 'honour': 'honor',
    'favour': 'favor', 'colour': 'color', 'neighbour': 'neighbor', 'behaviour': 'behavior',
    'labour': 'labor', 'centre': 'center', 'towards': 'toward', 'travelling': 'traveling',
    'traveller': 'traveler', 'aeon': 'eon', 'aeons': 'eons', 'judgement': 'judgment',
    'defence': 'defense', 'realise': 'realize', 'recognise': 'recognize', 'ourself': 'ourselves',
    'amongst': 'among', 'whilst': 'while', 'wilful': 'willful', 'grey': 'gray',
}
SNIPPET_WORDS = 75   # about how much of what he said after a reading is shown on the Texts page
# Class members named in his words but never labelled as a speaker (the same list as in search.html).
# Sentences that name a class member are left out of the snippets.
EXTRA_NAMES = ['Ann', 'Mary', 'Maryann', 'Maura', 'Mora', 'Brady', 'Kay', 'Emily', 'Brian', 'Angie',
               'Juliana', 'Giuliana', 'Guerrero', 'Smit', 'Simit', 'Sumi', 'Adriano', 'Amini', 'Akini']
HOUSEKEEPING = re.compile(r'\b(mic|microphone|people online|on zoom|volume|can you hear|yell|page \d+)\b', re.I)
NOT_PEOPLE = {'Student', 'Unknown reader', 'Reader', 'Class member', TEACHER}

COMMON = set('''the a an and or but of to in on at for with as is are was were be been it its this that these
those we you i he she they them our your my me us so if then than not no do does did have has had can will
would should could just like really kind sort very also there here what which who how when where why about
into from by up out all any some more most one two thing things going know think right yeah okay'''.split())


# ---------- words ----------

def words_at(text):
    """The words of a text, normalised, each with the place it starts."""
    text = text.replace('’', "'").replace('‘', "'")
    text = re.sub(r'\[[^\]]{0,12}\]', lambda m: ' ' * len(m.group(0)), text)   # verse markers, [...]
    found = []
    for m in re.finditer(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", text):
        w = m.group(0).lower().replace("'", '')
        found.append((SPELLING.get(w, w), m.start()))
    return found


def words(text):
    return [w for w, _ in words_at(text)]


# ---------- Meaningful to Behold ----------

def load_mtb():
    data = json.load(open(os.path.join(ROOT, 'texts', 'mtb-sections.json'), encoding='utf-8-sig'))
    seen = {}
    for slug in data['sectionOrder']:
        for p in data['sections'][slug]['paragraphs']:
            seen.setdefault(p['id'], {'id': p['id'], 'section': slug, 'text': p['text']})
    return [seen[k] for k in sorted(seen)]


def is_heading(text):
    letters = re.sub(r'[^A-Za-z]', '', text)
    return len(letters) > 3 and letters.isupper()


def is_structural(text):
    """Headings, numbered outline lines and 'This has three parts:' lines."""
    t = text.strip()
    if is_heading(t) or re.match(r'^\d+\t', t):
        return True
    if len(t.split()) <= 12 and not re.search(r'[.!?:;,"\'\u2019\u201d)]$', t) and not re.match(r'^\(?\d+\)?\s', t):
        return True                      # a sub-heading, a picture caption or a chapter title on its own line
    return len(t) < 120 and t.endswith(':')


def is_caption_like(text):
    t = text.strip()
    return (len(t.split()) <= 6 and not re.search(r'[.!?:;,]$', t) and not re.match(r'^\(?\d+\)?\s', t)
            and not is_heading(t))


def picture_captions(paras):
    """Lines that are not part of the commentary: the names under the book's pictures, and the chapter
    titles printed after them ("Atisha", then "Conscientiousness")."""
    skip = set()
    last_of_section = {}
    for p in paras:
        last_of_section[p['section']] = p['id']
    by_id = {p['id']: p for p in paras}
    for p in paras:
        if re.match(r"This concludes .{0,80}?, the \w+ chapter of the text", p['text']):
            nxt = p['id'] + 1
            while nxt in by_id and is_caption_like(by_id[nxt]['text']):
                skip.add(nxt)
                nxt += 1
        if is_caption_like(p['text']) and last_of_section[p['section']] == p['id']:
            skip.add(p['id'])
            before = p['id'] - 1
            if before in by_id and is_caption_like(by_id[before]['text']) and by_id[before]['section'] == p['section']:
                skip.add(before)
    return skip


VERSE_MARK = re.compile(r'\[([0-9l]+)([a-d]{0,4})(?:\s*[-–]\s*([0-9]+)([a-d]{0,4}))?\]')


def verse_marks(text):
    """The verse numbers marked in a paragraph, in order: [(first, last, offset), ...]."""
    out = []
    for m in VERSE_MARK.finditer(text):
        a = m.group(1).replace('l', '1')        # the book's "[lcd]" is "[1cd]"
        if not a.isdigit():
            continue
        first = int(a)
        last = first
        if m.group(3):
            b = m.group(3)
            last = int(b) if len(b) >= len(a) or int(b) > first else int(a[:len(a) - len(b)] + b)   # "[23-5]" is 23 to 25
            if last < first or last - first > 12:
                last = first
        out.append((first, last, m.start()))
    return out


def verses_to_paragraphs(paras, verse_counts):
    """{chapter: {verse: [paragraph ids]}} from the verse numbers the book prints in brackets."""
    ends = {}
    ordinals = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth']
    for p in paras:
        m = re.match(r"This concludes .{0,80}?, the (\w+) chapter of the text", p['text'])
        if m and m.group(1) in ordinals:
            ends[ordinals.index(m.group(1)) + 1] = p['id']
    if len(ends) != 10:
        raise SystemExit('Could not find where all ten chapters of Meaningful to Behold end.')

    captions = picture_captions(paras)
    result = {}
    start = paras[0]['id']
    for chapter in range(1, 11):
        end = ends[chapter] if chapter < 10 else max(p['id'] for p in paras if p['section'] != 'about-the-author'
                                                    and p['section'] != 'about-the-translators')
        chapter_paras = [p for p in paras if start <= p['id'] <= end]
        count = verse_counts[chapter]
        owner = {}                      # paragraph id -> list of verses
        current = None
        marked = {}                     # paragraph id -> first verses marked in it
        for p in chapter_paras:
            marks = [(a, b, off) for a, b, off in verse_marks(p['text']) if 1 <= a <= count + 6]
            if marks:
                here = []
                for a, b, _ in marks:
                    here.extend(range(a, b + 1))
                owner[p['id']] = sorted(set(here))
                marked[p['id']] = list(range(marks[0][0], marks[0][1] + 1))
                current = list(range(marks[-1][0], marks[-1][1] + 1))
            else:
                owner[p['id']] = list(current) if current else None
        # What leads up to a marked paragraph goes with it: the opening of its own section,
        # headings and outline lines before that, and a short unmarked section that only introduces it
        ids = [p['id'] for p in chapter_paras]
        text_of = {p['id']: p['text'] for p in chapter_paras}
        section_of = {p['id']: p['section'] for p in chapter_paras}
        members = collections.defaultdict(list)
        for pid in ids:
            members[section_of[pid]].append(pid)
        for pid in ids:
            if pid not in marked:
                continue
            i = ids.index(pid) - 1
            if not any(q in marked for q in members[section_of[pid]] if q < pid):
                while i >= 0 and section_of[ids[i]] == section_of[pid] and ids[i] not in marked:
                    owner[ids[i]] = list(marked[pid])
                    i -= 1
            while True:
                took = False
                while i >= 0 and ids[i] not in marked and is_structural(text_of[ids[i]]):
                    owner[ids[i]] = list(marked[pid])
                    i -= 1
                    took = True
                if i < 0 or not took or ids[i] in marked:
                    break
                rest = [q for q in members[section_of[ids[i]]] if q <= ids[i]]
                whole = members[section_of[ids[i]]]
                if section_of[ids[i + 1]] != section_of[ids[i]] or any(q in marked for q in whole) or len(rest) > 3:
                    break
                for q in rest:
                    owner[q] = list(marked[pid])
                i = ids.index(rest[0]) - 1
        # What comes before the first verse of a chapter: the book's introduction in chapter 1
        # (shown as "Introduction"), a lead-in to the first verse in the others
        first_marked = next((pid for pid in ids if pid in marked), None)
        for pid in ids:
            if owner[pid] is None:
                owner[pid] = [0] if chapter == 1 else (marked[first_marked] if first_marked else [1])
        by_verse = collections.defaultdict(list)
        for pid in ids:
            if pid in captions:
                continue
            for v in owner[pid]:
                by_verse[v].append(pid)
        result[chapter] = dict(by_verse)
        start = end + 1
    return result


def ranges(ids):
    """[3,4,5,9] -> [[3,5],[9,9]]"""
    out = []
    for i in sorted(set(ids)):
        if out and i == out[-1][1] + 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


# ---------- classes ----------

def transcript_entries(tr):
    out = []
    for session, keys in (('session1', SESSION1), ('session2', SESSION2)):
        part = tr.get(session) or {}
        for key in keys:
            value = part.get(key)
            if not isinstance(value, list):
                continue
            for e in value:
                if isinstance(e, dict) and e.get('text'):
                    out.append({'session': 1 if session == 'session1' else 2, 'key': key,
                                'speaker': e.get('speaker') or '', 'time': e.get('time') or '',
                                'text': e['text']})
    return out


class Book:
    def __init__(self, paras):
        self.paras = paras
        self.text = {p['id']: p['text'] for p in paras}
        self.words = {p['id']: words(p['text']) for p in paras}
        self.structural = {p['id'] for p in paras if is_structural(p['text'])}
        self.grams = collections.defaultdict(set)
        self.short_grams = collections.defaultdict(set)     # list items such as "(3) Not to abandon any living being"
        for pid, w in self.words.items():
            if pid in self.structural:
                continue
            if len(w) >= MIN_WORDS:
                for i in range(len(w) - NGRAM + 1):
                    self.grams[tuple(w[i:i + NGRAM])].add(pid)
            elif len(w) >= 6:
                for i in range(len(w) - 2):
                    self.short_grams[tuple(w[i:i + 3])].add(pid)


def find_readings(book, stream):
    """Paragraphs of the book that were read aloud: {paragraph id: (how much matched, from, to)}."""
    spoken = [w for w, _, _ in stream]
    hits = collections.defaultdict(list)
    for i in range(len(spoken) - NGRAM + 1):
        owners = book.grams.get(tuple(spoken[i:i + NGRAM]))
        if owners and len(owners) <= 3:
            for pid in owners:
                hits[pid].append(i)
    found = {}
    for pid, places in hits.items():
        length = len(book.words[pid])
        possible = max(1, length - NGRAM + 1)
        places.sort()
        best = (0, 0, 0)
        j = 0
        for i in range(len(places)):        # the densest stretch about as long as the paragraph
            while places[i] - places[j] > 1.6 * length + 20:
                j += 1
            if i - j + 1 > best[0]:
                best = (i - j + 1, places[j], places[i])
        share = min(1.0, best[0] / possible)
        if best[0] >= 5 and share >= 0.22:
            found[pid] = (share, best[1], best[2] + NGRAM, length)
    # short list items need nearly all of their words, close together
    hits = collections.defaultdict(list)
    for i in range(len(spoken) - 2):
        owners = book.short_grams.get(tuple(spoken[i:i + 3]))
        if owners and len(owners) == 1:
            hits[next(iter(owners))].append(i)
    for pid, places in hits.items():
        length = len(book.words[pid])
        places.sort()
        best = (0, 0, 0)
        j = 0
        for i in range(len(places)):
            while places[i] - places[j] > length + 6:
                j += 1
            if i - j + 1 > best[0]:
                best = (i - j + 1, places[j], places[i])
        if best[0] >= max(3, 0.6 * (length - 2)):
            found[pid] = (0.5, best[1], best[2] + 3, length)     # counted only near the class's own pages
    return found


def strongest_block_votes(weight, run_at):
    """Add up a point's matches by the reading they follow, counting only where they are thickest."""
    if not weight:
        return {}
    block = collections.defaultdict(float)
    for at, x in weight.items():
        block[at // 120] += x
    smooth = {k: block[k] + 0.5 * block.get(k - 1, 0) + 0.5 * block.get(k + 1, 0) for k in block}
    peak = max(smooth.values())
    keep = {k for k, v in smooth.items() if v >= 0.35 * peak}
    votes = collections.defaultdict(float)
    for at, x in weight.items():
        if at // 120 in keep:
            votes[run_at[at]] += x
    return dict(votes)


def split_sentences(text, base):
    """Sentences of a stretch of text, each with the place it starts (base is where the stretch starts)."""
    out = []
    for m in re.finditer(r'[^\n]+', text):
        line, at = m.group(0), m.start()
        start = 0
        for end in [x.end() for x in re.finditer(r'[.!?]["\u201d\u2019\')]*(?=\s|$)', line)] + [len(line)]:
            piece = line[start:end]
            if len(piece.split()) > 60:              # a stretch with no punctuation: take it 25 words at a time
                spots = [w.start() for w in re.finditer(r'\S+', piece)]
                for i in range(0, len(spots), 25):
                    chunk = piece[spots[i]:spots[i + 25] if i + 25 < len(spots) else len(piece)]
                    out.append((chunk.strip(), base + at + start + spots[i]))
            elif piece.strip():
                lead = len(piece) - len(piece.lstrip())
                out.append((piece.strip(), base + at + start + lead))
            start = end
    return out


def words_after_reading(book, run, limit, entries, stream, names):
    """The first things he said once he stopped reading: {'text', 'time', 'find'} or None."""
    if run['end'] >= len(stream):
        return None
    last_entry = stream[run['end'] - 1][1]
    section = (entries[last_entry]['session'], entries[last_entry]['key'])
    read_grams = set()
    for pid in range(min(run['paras']) - 2, max(run['paras']) + 7):   # he may read on a little past what was matched
        w = book.words.get(pid, [])
        read_grams.update(tuple(w[i:i + 3]) for i in range(len(w) - 2))
    limit_entry, limit_at = (stream[limit][1], stream[limit][2]) if limit < len(stream) else (len(entries), 0)

    sentences = []                                   # (sentence, entry index, where it starts)
    for ei in range(last_entry, min(limit_entry, len(entries) - 1) + 1):
        e = entries[ei]
        if (e['session'], e['key']) != section:
            break
        if e['speaker'] != TEACHER:
            continue
        start = 0
        if ei == last_entry:
            if stream[run['end']][1] != ei:
                continue                             # the reading ran to the end of this entry
            start = stream[run['end']][2]
            # the reading is found by groups of four words, so step back to where that sentence began
            back = max(e['text'].rfind('. ', 0, start), e['text'].rfind('? ', 0, start), e['text'].rfind('\n', 0, start))
            if start - back <= 200:
                start = back + 1
        end = limit_at if ei == limit_entry else len(e['text'])
        for sentence, at in split_sentences(e['text'][start:end], start):
            sentences.append((sentence, ei, at))
        if sum(len(x[0].split()) for x in sentences) > 4 * SNIPPET_WORDS:
            break

    def is_reading(sentence):
        w = words(sentence)
        grams = [tuple(w[i:i + 3]) for i in range(len(w) - 2)]
        return bool(grams) and sum(g in read_grams for g in grams) >= 0.5 * len(grams)

    kept, count = [], 0
    for sentence, ei, at in sentences:
        n = len(sentence.split())
        if names.search(sentence) or HOUSEKEEPING.search(sentence):
            if kept:
                break                                # stop before a class member is named, or the room is discussed
            continue
        if not kept and (n < 4 or is_reading(sentence)):
            continue                                 # the tail of the reading, or just "Okay."
        if kept and kept[-1][1] != ei and count >= 30:
            break
        kept.append((sentence, ei, at))
        count += n
        if count >= SNIPPET_WORDS:
            break
    if count < 25:
        return None
    text = ' '.join(k[0] for k in kept)
    if count > SNIPPET_WORDS + 45:                   # an unpunctuated stretch: cut it at a word
        text = ' '.join(text.split()[:SNIPPET_WORDS + 15]) + ' \u2026'
    first, ei, at = kept[0]
    find = entries[ei]['text'][at:at + 70].split('\n')[0]
    if len(find) == 70 and ' ' in find:
        find = find[:find.rfind(' ')]
    return {'text': text, 'time': entries[ei]['time'], 'find': find}


def align_class(book, cls, tr, names):
    """What was read in one class, and which reading each commentary point followed."""
    entries = transcript_entries(tr) if tr else []
    stream = []                                   # (word, entry index, place in that entry's text)
    for ei, e in enumerate(entries):
        for w, at in words_at(e['text']):
            stream.append((w, ei, at))
    found = find_readings(book, stream) if stream else {}

    mtb = cls.get('mtb') or {}
    lo, hi = mtb.get('startParagraph'), mtb.get('endParagraph')
    if not isinstance(lo, int) or not isinstance(hi, int):
        # An early class file gives the reading as text; take the range from what was read
        solid = sorted(pid for pid, f in found.items() if f[0] >= 0.3)
        best = []
        for pid in solid:
            group = [q for q in solid if pid <= q <= pid + 20]
            if len(group) > len(best):
                best = group
        lo, hi = (best[0], best[-1]) if len(best) >= 3 else (None, None)

    events, weak = [], []
    for pid, (share, start, end, length) in found.items():
        near = lo is not None and lo - BEFORE <= pid <= hi + AFTER
        if entries[stream[start][1]]['speaker'] != TEACHER:
            continue                      # a student reciting from the book is not the class reading
        if length < MIN_WORDS:
            if near:
                weak.append((start, end, pid))
        elif near or (share >= 0.6 and length >= 30):
            events.append((start, end, pid))
    # a short list item counts only when it was read next to something else that was read
    changed = True
    while changed and weak:
        changed = False
        events.sort()
        for item in list(weak):
            start, end, pid = item
            before = [e for e in events if e[0] <= start]
            after = [e for e in events if e[0] > start]
            follows = before and 1 <= pid - before[-1][2] <= 2 and start - before[-1][1] <= RUN_GAP
            leads = after and 1 <= after[0][2] - pid <= 2 and after[0][0] - end <= RUN_GAP
            if follows or leads:
                events.append(item)
                weak.remove(item)
                changed = True
    events.sort()

    runs = []
    for start, end, pid in events:
        last = runs[-1] if runs else None
        if last and start - last['end'] <= RUN_GAP and -1 <= pid - last['pids'][-1] <= 8 \
                and entries[stream[start][1]]['key'] == last['key']:
            last['end'] = max(last['end'], end)
            last['pids'].append(pid)
        else:
            e = entries[stream[start][1]]
            runs.append({'start': start, 'end': end, 'pids': [pid], 'key': e['key'], 'session': e['session']})
    for run in runs:
        # short lines between two paragraphs that were read (headings, "Shantideva says:") were read too
        read = sorted(set(run['pids']))
        full = set(read)
        for a, b in zip(read, read[1:]):
            between = range(a + 1, b)
            if all(q in book.structural or len(book.words.get(q, [])) < MIN_WORDS for q in between):
                full.update(q for q in between if q in book.text)
        first = min(read) - 1
        while first in book.structural and first not in found:
            full.add(first)
            first -= 1
        run['paras'] = sorted(full)
        run['meditation'] = run['key'] == 'guidedMeditation'
        e = entries[stream[run['start']][1]]
        at = stream[run['start']][2]
        snippet = e['text'][at:at + 70].split('\n')[0]
        run['time'] = e['time']
        run['find'] = snippet[:snippet.rfind(' ')] if len(snippet) == 70 and ' ' in snippet else snippet

    # For every spoken word: the reading it belongs to, or the last reading before it
    run_at = [-1] * len(stream)
    starts = {run['start']: i for i, run in enumerate(runs)}
    current, teaching_run, previous_key = -1, -1, None
    section_start, first_in_section = 0, True
    for i in range(len(stream)):
        e = entries[stream[i][1]]
        key = (e['session'], e['key'])
        if key != previous_key:
            # teaching picks up from the last thing read in teaching, even across the break;
            # practice reports, meditations and closing remarks start with nothing read
            current = teaching_run if e['key'] in TEACHING else -1
            previous_key = key
            section_start = i
            first_in_section = True
        if i in starts:
            current = starts[i]
            run = runs[current]
            in_range = lo is not None and all(lo <= p <= hi for p in run['pids'])
            if not run['meditation'] or in_range:
                teaching_run = current
            if first_in_section and e['key'] in TEACHING and i - section_start <= LEAD_IN:
                for j in range(section_start, i):      # "we're on page 157, now some teachings on death..."
                    run_at[j] = current
            first_in_section = False
        run_at[i] = current

    spoken = [w for w, _, _ in stream]
    places = collections.defaultdict(list)
    for i in range(len(spoken) - 2):
        places[tuple(spoken[i:i + 3])].append(i)

    has_teaching_readings = any(not r['meditation'] for r in runs)
    recited = cls.get('shantideva') or {}
    points = []
    for index, point in enumerate(cls.get('commentary') or []):
        body = ' '.join(point.get('content') or [])
        parts = [(words(text), 1.0) for text in (point.get('content') or [])]
        if point.get('quote'):
            parts.append((words(point['quote']), 2.0))
        weight = collections.defaultdict(float)       # where in the transcript the whole point matches
        part_votes = []                               # the same, one paragraph of the point at a time
        for source, strength in parts:
            own = collections.defaultdict(float)
            seen = set()
            for i in range(len(source) - 2):
                gram = tuple(source[i:i + 3])
                if gram in seen or all(w in COMMON for w in gram):
                    continue
                seen.add(gram)
                where = places.get(gram, ())
                if 0 < len(where) <= 4:               # phrases he used once or twice, not all day
                    for at in where:
                        own[at] += strength / len(where)
                        weight[at] += strength / len(where)
            part_votes.append(strongest_block_votes(own, run_at))
        entry = {'i': index, 'title': point.get('title') or '', 'kind': 'other'}
        located_key = None
        if weight:
            block = collections.defaultdict(float)
            for at, x in weight.items():
                block[at // 120] += x
            smooth = {k: block[k] + 0.5 * block.get(k - 1, 0) + 0.5 * block.get(k + 1, 0) for k in block}
            peak = max(smooth.values())
            keep = {k for k, v in smooth.items() if v >= 0.35 * peak}
            votes = strongest_block_votes(weight, run_at)
            total = sum(votes.values())
            first = min(at for at in weight if at // 120 in keep)
            e = entries[stream[first][1]]
            if total >= WEAK_POINT:
                located_key = e['key']
                entry['time'] = e['time']
                entry['session'] = e['session']
                winner = max(votes, key=votes.get)
                tied = [winner] if winner >= 0 else []
                for pv in part_votes:                 # a paragraph that clearly belongs after another reading
                    if not pv:
                        continue
                    top = max(pv, key=pv.get)
                    enough = STRONG_PART if winner >= 0 else max(STRONG_PART, 0.25 * total)
                    if top >= 0 and top not in tied and pv[top] >= enough and pv[top] >= 0.6 * sum(pv.values()):
                        tied.append(top)
                if tied:
                    entry['kind'] = 'read'
                    entry['reads'] = tied
                    entry['sure'] = round(votes.get(tied[0], 0) / total, 2)
        if entry['kind'] == 'other':
            if located_key == 'postReading' and recited.get('chapter'):
                # said right after the verses were recited: tie it to any verse it names
                named = [int(n) for n in re.findall(r'\bverses? (\d+)', body + ' ' + (point.get('quote') or ''), re.I)]
                named = [n for n in named if recited['startVerse'] <= n <= recited['endVerse']]
                if named:
                    entry['kind'] = 'verse'
                    entry['verses'] = [recited['chapter'], sorted(set(named))]
            elif located_key in TEACHING or not has_teaching_readings:
                entry['kind'] = 'class'       # taught in the teaching, but not straight after a reading
        points.append(entry)

    used = {r for p in points if p['kind'] == 'read' for r in p['reads']}
    reads, renumber = [], {}
    for i, run in enumerate(runs):
        if run['meditation'] and i not in used and not (lo is not None and all(lo <= p <= hi for p in run['pids'])):
            continue                          # a meditation that revisited an earlier week's passage
        renumber[i] = len(reads)
        read = {'paras': ranges(run['paras']), 'session': run['session'], 'part': run['key'],
                'time': run['time'], 'find': run['find']}
        limit = runs[i + 1]['start'] if i + 1 < len(runs) else len(stream)
        said = None if run['meditation'] else words_after_reading(book, run, limit, entries, stream, names)
        if said:
            read['said'] = said
        reads.append(read)
    for p in points:
        if p['kind'] == 'read':
            p['reads'] = [renumber[r] for r in p['reads']]
    return {'range': [lo, hi] if lo is not None else None, 'reads': reads, 'points': points}


def build(report=False):
    paras = load_mtb()
    book = Book(paras)
    guide = json.load(open(os.path.join(ROOT, 'texts', 'shantideva.json'), encoding='utf-8-sig'))
    counts = {}
    for c, ch in guide['chapters'].items():
        counts[int(c)] = max(int(re.match(r'\d+', k).group()) for k in ch['verses'])
    by_verse = verses_to_paragraphs(paras, counts)

    verses = {}
    for chapter in range(1, 11):
        out = {}
        last = None
        for v in range(0 if chapter == 1 else 1, counts[chapter] + 1):
            ids = by_verse[chapter].get(v)
            if ids:
                out[str(v)] = ranges(ids)
                last = v
            elif last is not None and v > 0:
                out[str(v)] = {'with': last}      # the book explains it together with an earlier verse
        verses[str(chapter)] = out

    loaded = []
    people = set(EXTRA_NAMES)
    for path in sorted(glob.glob(os.path.join(ROOT, 'classes', '2*.json'))):
        cls = json.load(open(path, encoding='utf-8-sig'))
        tpath = os.path.join(ROOT, 'transcripts', 'transcript-%s.json' % cls['id'])
        tr = json.load(open(tpath, encoding='utf-8-sig')) if os.path.exists(tpath) else None
        loaded.append((cls, tr))
        for e in (transcript_entries(tr) if tr else []):
            if e['speaker'] and e['speaker'] not in NOT_PEOPLE:
                people.add(e['speaker'])
                people.add(e['speaker'].split()[0])
        reader = ((tr or {}).get('session1') or {}).get('shantidevaReading')
        if isinstance(reader, dict) and reader.get('reader') and reader['reader'] not in NOT_PEOPLE:
            people.add(reader['reader'].split()[0])
    names = re.compile(r'\b(?:%s)\b' % '|'.join(sorted((re.escape(n) for n in people if len(n) > 1), key=len, reverse=True)))

    classes = []
    for cls, tr in loaded:
        aligned = align_class(book, cls, tr, names)
        sh = cls.get('shantideva') or {}
        entry = {
            'id': cls['id'],
            'date': ('%s, %s' % (cls.get('date', ''), cls.get('year', ''))).strip(', '),
            'topic': cls.get('topic') or '',
            'practice': (cls.get('practice') or {}).get('title') or '',
            'range': aligned['range'],
            'recited': [sh['chapter'], sh['startVerse'], sh['endVerse']] if sh.get('chapter') else None,
            'reads': aligned['reads'],
            'points': aligned['points'],
        }
        classes.append(entry)
        if report:
            print('=====', entry['id'], entry['topic'], entry['range'])
            for i, r in enumerate(entry['reads']):
                print('   read %d  paragraphs %s  session %d %s %s  "%s"' % (
                    i, r['paras'], r['session'], r['part'], r['time'], r['find'][:40]))
                if r.get('said'):
                    print('           then said (%s): %s' % (r['said']['time'], r['said']['text']))
            for p in entry['points']:
                where = {'read': 'after read %s (%.0f%%)' % (p.get('reads'), 100 * p.get('sure', 0)),
                         'class': 'whole class', 'verse': 'verses %s' % (p.get('verses'),),
                         'other': '-'}[p['kind']]
                print('   point %-2d %-44s %s  %s' % (p['i'], p['title'][:44], where, p.get('time', '')))

    data = {
        'about': 'Made by .github/scripts/build_text_links.py. Do not edit by hand; it is rebuilt from the class files, transcripts and texts.',
        'verses': verses,
        'classes': classes,
    }
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    text = text.replace('},{"id":', '},\n{"id":').replace('"classes":[', '"classes":[\n').replace('"verses":{', '"verses":{\n')
    text = re.sub(r'\},"(\d+)":\{"', lambda m: '},\n"%s":{"' % m.group(1), text)
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else None
    if text + '\n' != old:
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    points = [p for c in classes for p in c['points']]
    kinds = collections.Counter(p['kind'] for p in points)
    print('%d classes, %d commentary points: %d tied to a reading, %d to a named verse, %d to the class as a whole, %d not tied to the text.' % (
        len(classes), len(points), kinds['read'], kinds['verse'], kinds['class'], kinds['other']))
    print('texts/text-links.json %s.' % ('is unchanged' if text + '\n' == old else 'was written'))
    return data


if __name__ == '__main__':
    build(report='--report' in sys.argv)

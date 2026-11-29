#!/usr/bin/env python3
"""Reference reader for WHOM.md, version 0.1. Standard library only.

    python3 whom.py lint [--kept] FILE...   check files against the spec
    python3 whom.py json FILE               print the JSON view of a record
    python3 whom.py serve FILE              print what may be handed to a program: no private notes
    python3 whom.py trim FILE --budget N    print the record cut to fit N characters
    python3 whom.py merge KEPT FRESH        refresh a kept file without touching what its holder wrote
    python3 whom.py match "STATEMENT" DATE  print a Mutual entry's match code

This file is the executable form of SPEC.md. Where the two disagree, that is a
bug in one of them: please report it.
"""
import hashlib
import json
import re
import sys

VERSION = "0.1"
SECTIONS = ["Who", "History", "Owed", "Mutual"]
IDENTITY = {"confirmed", "probable", "ambiguous", "unknown"}
TIERS = {"derived", "quoted"}
OWED_STATUS = {"open", "done", "dropped"}
MUTUAL_STATUS = {"proposed", "attested", "disputed", "superseded"}
MUTUAL_KEYS = {"why", "instead of", "mine", "theirs", "produced", "supersedes", "superseded by", "match"}
LIST_KEYS = {"emails", "phones", "handles", "candidates", "omitted"}
# Front-matter keys the format defines. Any other key in a kept file is the holder's own.
DEFINED_KEYS = ("whom", "holder", "as_of", "known", "identity", "tier", "name", "emails", "phones", "handles",
                "org", "title", "uid", "query", "candidates", "budget", "omitted", "purpose")
# Of those, the ones a program rewrites when it refreshes a kept file.
PROGRAM_KEYS = ("whom", "holder", "as_of", "known", "identity", "tier", "name", "emails", "phones", "handles",
                "org", "title", "purpose")
HEADER_FLOOR = ("whom", "holder", "as_of", "known", "identity", "tier", "name", "query", "candidates", "budget",
                "omitted")

DATE = r"\d{4}-\d{2}-\d{2}"
TAG = re.compile(r"\[([^\[\]]+?) (%s)\]" % DATE)
TAGS_AT_END = re.compile(r"((?:\s*\[[^\[\]]+\])+)\s*$")
OWED = re.compile(r"^(O\d+) (I owe|They owe): (.+?) \(([^()]*)\)$")
MUTUAL = re.compile(r"^(M\d+) (\w+) (%s): (.+)$" % DATE)
DATED = re.compile(r"^(%s)(?: (\d{2}:\d{2}))?: (.+)$" % DATE)
QUOTE = re.compile(r'"([^"]*)"')
LABEL = re.compile(r"^([A-Z][A-Za-z]*(?: [A-Za-z]+){0,2}): (.+)$")


class WhomError(ValueError):
    """The text is not a WHOM.md record at all (as opposed to a lint finding)."""


# ---------------------------------------------------------------- parsing

def _scalar(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    if text in ("true", "false"):
        return text == "true"
    if re.fullmatch(r"\d+", text):
        return int(text)
    return text


def _inline_list(text):
    """Split "[a, "b, c", d]" on commas that are outside quotes."""
    items, current, quote = [], "", None
    for ch in text.strip()[1:-1]:
        if quote:
            current += ch
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            current += ch
        elif ch == ",":
            items.append(current)
            current = ""
        else:
            current += ch
    if current.strip():
        items.append(current)
    return [str(_scalar(i)) for i in items]


def _split(text):
    """Return (front-matter lines, body lines). Raises WhomError if there is no front matter."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise WhomError("a record starts with a front-matter block between --- lines")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], lines[i + 1:]
    raise WhomError("front matter is not closed with ---")


def _front_matter(lines):
    meta = {}
    for number, line in enumerate(lines, 2):
        if not line.strip():
            continue
        if ":" not in line:
            raise WhomError("front matter line %d is not `key: value`" % number)
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = _inline_list(value)
        elif key in LIST_KEYS:
            meta[key] = [str(_scalar(value))] if value else []
        else:
            meta[key] = _scalar(value)
    return meta


def _body(text):
    """Everything after the front matter, as one string."""
    try:
        return "\n".join(_split(text)[1])
    except WhomError:
        return ""


def _split_sources(text):
    """Return (text without trailing source tags, [{label, date}, ...])."""
    match = TAGS_AT_END.search(text)
    if not match:
        return text.strip(), []
    sources = [{"label": label.strip(), "date": date} for label, date in TAG.findall(match.group(1))]
    if not sources:
        return text.strip(), []
    return text[: match.start()].strip(), sources


def parse(text):
    """Parse a record into a plain dict. Raises WhomError if it has no usable shape.

    `sections` holds the four sections the format defines. Any other `## `
    section is the holder's private notes: its name is listed in `private`
    and its content is not interpreted.
    """
    front, body = _split(text)
    record = {"meta": _front_matter(front), "title": None, "sections": {}, "order": [], "private": [], "notes": []}
    section, item, private = None, None, False
    for raw in body:
        if raw.startswith("## "):
            section = raw[3:].strip()
            record["order"].append(section)
            private = section not in SECTIONS
            if private:
                record["private"].append(section)
            else:
                record["sections"][section] = []
            item = None
            continue
        if private or not raw.strip():
            continue
        if raw.startswith("# "):
            record["title"] = raw[2:].strip()
        elif raw.startswith("- ") and section:
            item = {"line": raw[2:].strip(), "sub": []}
            record["sections"][section].append(item)
        elif re.match(r"^\s+- ", raw) and item is not None:
            item["sub"].append(raw.strip()[2:].strip())
        else:
            record["notes"].append(raw.strip())
    return record


# ---------------------------------------------------------------- reading items

def read_claim(item):
    text, sources = _split_sources(item["line"])
    return {"text": text, "sources": sources}


def read_who(item):
    """A Who item: a claim, which may begin with a label (`Family: Two children.`). Any label is allowed."""
    text, sources = _split_sources(item["line"])
    match = LABEL.match(text)
    if match:
        return {"label": match.group(1), "text": match.group(2), "sources": sources}
    return {"label": None, "text": text, "sources": sources}


def read_owed(item):
    text, sources = _split_sources(item["line"])
    match = OWED.match(text)
    if not match:
        return None
    ident, who, what, detail = match.groups()
    out = {"id": ident, "owes": "me" if who == "I owe" else "them", "text": what,
           "status": None, "confirmed": True, "due": None, "from": None, "sources": sources}
    for part in [p.strip() for p in detail.split(",") if p.strip()]:
        if part in OWED_STATUS:
            out["status"] = part
        elif part == "unconfirmed":
            # Found by a program; the holder has not said it is real.
            out["confirmed"] = False
        elif part.startswith("due "):
            out["due"] = part[4:].strip()
        elif part.startswith("from "):
            out["from"] = part[5:].strip()
        else:
            out.setdefault("unknown", []).append(part)
    return out


def read_mutual(item):
    match = MUTUAL.match(item["line"])
    if not match:
        return None
    ident, status, date, statement = match.groups()
    out = {"id": ident, "status": status, "date": date, "statement": statement.strip(), "fields": {}}
    for sub in item["sub"]:
        if ":" not in sub:
            out.setdefault("unknown", []).append(sub)
            continue
        key, value = sub.split(":", 1)
        out["fields"][key.strip().lower()] = value.strip()
    return out


def read_entry(item):
    """A History item: a claim, which may begin with a date (`2026-12-03 10:00: Contract review call.`)."""
    text, sources = _split_sources(item["line"])
    match = DATED.match(text)
    if match:
        return {"date": match.group(1), "time": match.group(2), "text": match.group(3), "sources": sources}
    return {"date": None, "time": None, "text": text, "sources": sources}


def _evidence(value):
    """A `mine:` / `theirs:` value: optional words, optional quote, source tags."""
    text, sources = _split_sources(value)
    quote = QUOTE.search(text)
    return {"text": text, "quote": quote.group(1) if quote else None, "sources": sources}


def match_code(statement, date):
    """The same for two people who recorded the same Mutual entry on the same date."""
    canonical = " ".join(statement.lower().split()).rstrip(".") + "|" + date
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- lint

def lint(text, kept=False):
    """Return a list of problems. An empty list means the record conforms.

    A record handed to a program has only the four sections. A kept file
    (`kept=True`) may also hold the holder's private sections.
    """
    try:
        record = parse(text)
    except WhomError as error:
        return [str(error)]
    meta, problems = record["meta"], []
    say = problems.append

    if str(meta.get("whom")) != VERSION:
        say("front matter: `whom` must be %s" % VERSION)
    for key in ("holder", "as_of", "identity", "tier"):
        if not meta.get(key) and meta.get(key) is not False:
            say("front matter: `%s` is required" % key)
    if "known" not in meta or not isinstance(meta["known"], bool):
        say("front matter: `known` must be true or false")
    if meta.get("as_of") and not re.fullmatch(DATE, str(meta["as_of"])):
        say("front matter: `as_of` must be a date, YYYY-MM-DD")
    if meta.get("identity") and meta["identity"] not in IDENTITY:
        say("front matter: `identity` must be one of %s" % ", ".join(sorted(IDENTITY)))
    if meta.get("tier") and meta["tier"] not in TIERS:
        say("front matter: `tier` must be derived or quoted")
    if not record["title"]:
        say("the body must start with a `# ` title")

    known = meta.get("known") is True
    if known:
        if not meta.get("name"):
            say("front matter: a known person needs `name`")
        if meta.get("identity") in ("ambiguous", "unknown"):
            say("front matter: a known person cannot have identity `%s`" % meta["identity"])
    else:
        if meta.get("identity") not in ("ambiguous", "unknown"):
            say("front matter: when `known` is false, identity must be unknown or ambiguous")
        if meta.get("identity") == "ambiguous" and len(meta.get("candidates") or []) < 2:
            say("front matter: an ambiguous answer lists at least two `candidates`")
        if record["sections"]:
            say("a record for an unknown or ambiguous person has no sections")

    if not kept:
        for name in record["private"]:
            say("`## %s` is not one of %s. Private sections belong in a kept file and are removed before a record "
                "is handed to a program (`whom.py serve`)" % (name, ", ".join(SECTIONS)))
        for key in meta:
            if key not in DEFINED_KEYS:
                say("front matter: `%s` is not a key the format defines. The holder's own keys stay in the kept file" % key)
    seen = [s for s in record["order"] if s in SECTIONS]
    if seen != sorted(seen, key=SECTIONS.index) or len(seen) != len(set(seen)):
        say("the sections %s must appear at most once each and in that order" % ", ".join(SECTIONS))
    for name in meta.get("omitted") or []:
        if name.capitalize() not in SECTIONS:
            say("front matter: `omitted` names an unknown section `%s`" % name)
        elif name.capitalize() in record["sections"]:
            say("front matter: `omitted` lists `%s`, but that section is present" % name)

    def need_sources(where, sources):
        if not sources:
            say("%s: every claim ends with a source and a date, like [mail 2026-11-17]" % where)

    for section in ("Who", "History"):
        for n, item in enumerate(record["sections"].get(section, []), 1):
            need_sources("%s line %d" % (section, n), read_claim(item)["sources"])

    owed_ids, mutual_ids = set(), set()
    owed = [read_owed(i) for i in record["sections"].get("Owed", [])]
    mutual = [read_mutual(i) for i in record["sections"].get("Mutual", [])]
    for n, entry in enumerate(owed, 1):
        if entry is None:
            say("Owed line %d: expected `O1 I owe: what. (open, due 2026-11-30, from M1) [source date]`" % n)
            continue
        if entry["id"] in owed_ids:
            say("Owed: %s is used twice" % entry["id"])
        owed_ids.add(entry["id"])
        if entry["status"] not in OWED_STATUS:
            say("Owed %s: state one of open, done, dropped" % entry["id"])
        if entry["due"] and not re.fullmatch(DATE, entry["due"]):
            say("Owed %s: `due` must be a date" % entry["id"])
        if entry.get("unknown"):
            say("Owed %s: did not understand `%s`" % (entry["id"], "`, `".join(entry["unknown"])))
        need_sources("Owed %s" % entry["id"], entry["sources"])

    for n, entry in enumerate(mutual, 1):
        if entry is None:
            say("Mutual line %d: expected `M1 attested 2026-11-17: the statement both people made.`" % n)
            continue
        ident, fields = entry["id"], entry["fields"]
        if ident in mutual_ids:
            say("Mutual: %s is used twice" % ident)
        mutual_ids.add(ident)
        if entry["status"] not in MUTUAL_STATUS:
            say("Mutual %s: status must be one of %s" % (ident, ", ".join(sorted(MUTUAL_STATUS))))
        for key in fields:
            if key not in MUTUAL_KEYS:
                say("Mutual %s: unknown line `%s:`" % (ident, key))
        for line in entry.get("unknown", []):
            say("Mutual %s: did not understand `%s`" % (ident, line))
        sides = {side: _evidence(fields[side]) for side in ("mine", "theirs") if side in fields}
        for side, evidence in sides.items():
            need_sources("Mutual %s `%s`" % (ident, side), evidence["sources"])
        # Agreement is never inferred from one side.
        if entry["status"] in ("attested", "superseded") and len(sides) < 2:
            say("Mutual %s: `%s` needs evidence from both people (`mine:` and `theirs:`); with one it is `proposed`"
                % (ident, entry["status"]))
        if entry["status"] == "proposed" and not sides:
            say("Mutual %s: a proposal needs `mine:` or `theirs:`" % ident)
        if entry["status"] == "superseded" and "superseded by" not in fields:
            say("Mutual %s: a superseded entry names its successor with `superseded by:`" % ident)
        if "match" in fields and fields["match"] != match_code(entry["statement"], entry["date"]):
            say("Mutual %s: `match` is not the code for this statement and date" % ident)

    omitted = {name.lower() for name in meta.get("omitted") or []}
    trimmed = bool(meta.get("budget"))
    for entry in [d for d in mutual if d]:
        for key in ("supersedes", "superseded by"):
            target = entry["fields"].get(key)
            if target and target not in mutual_ids and not trimmed:
                say("Mutual %s: `%s: %s` points at a Mutual entry that is not in the record" % (entry["id"], key, target))
        for target in [p.strip() for p in entry["fields"].get("produced", "").split(",") if p.strip()]:
            if target not in owed_ids and "owed" not in omitted and not trimmed:
                say("Mutual %s: `produced: %s` points at an Owed entry that is not in the record" % (entry["id"], target))
    for entry in [c for c in owed if c]:
        if entry["from"] and entry["from"] not in mutual_ids and "mutual" not in omitted and not trimmed:
            say("Owed %s: `from %s` points at a Mutual entry that is not in the record" % (entry["id"], entry["from"]))

    served = text if not (kept and (record["private"] or record["notes"])) else serve(text)
    if meta.get("tier") == "derived" and '"' in _body(served):
        say("tier is `derived`, but the record contains quoted text; use tier `quoted` or remove the quotes")
    # A header with every section left out is the floor: it may exceed a budget too small to hold it.
    if isinstance(meta.get("budget"), int) and len(text) > meta["budget"] and record["sections"]:
        say("the record is %d characters, over its stated budget of %d" % (len(text), meta["budget"]))
    return problems


# ---------------------------------------------------------------- JSON view

def to_json(text):
    """The JSON view of a record. Holds everything the format defines, and nothing private."""
    record = parse(text)
    meta, sections = record["meta"], record["sections"]
    subject_keys = ("name", "emails", "phones", "handles", "org", "title", "uid")
    out = {
        "whom": str(meta.get("whom")),
        "holder": meta.get("holder"),
        "as_of": meta.get("as_of"),
        "known": meta.get("known"),
        "identity": meta.get("identity"),
        "tier": meta.get("tier"),
        "subject": {k: meta[k] for k in subject_keys if k in meta},
    }
    for key in ("query", "candidates", "budget", "omitted", "purpose"):
        if key in meta:
            out[key] = meta[key]
    if not meta.get("known"):
        return out
    out["who"] = [read_who(i) for i in sections.get("Who", [])]
    out["history"] = [read_entry(i) for i in sections.get("History", [])]
    out["owed"] = [c for c in (read_owed(i) for i in sections.get("Owed", [])) if c]
    out["mutual"] = []
    for entry in (read_mutual(i) for i in sections.get("Mutual", [])):
        if not entry:
            continue
        fields = entry.pop("fields")
        entry["why"] = fields.get("why")
        entry["instead_of"] = [p.strip().rstrip(".") for p in fields.get("instead of", "").split(";") if p.strip()]
        for side in ("mine", "theirs"):
            entry[side] = _evidence(fields[side]) if side in fields else None
        entry["produced"] = [p.strip() for p in fields.get("produced", "").split(",") if p.strip()]
        entry["supersedes"] = fields.get("supersedes")
        entry["superseded_by"] = fields.get("superseded by")
        entry["match"] = fields.get("match") or match_code(entry["statement"], entry["date"])
        out["mutual"].append(entry)
    return out


# ---------------------------------------------------------------- writing

def _meta_line(key, value):
    if isinstance(value, bool):
        value = "true" if value else "false"
    elif isinstance(value, list):
        value = "[" + ", ".join('"%s"' % v if re.search(r"[,<>\[\]:]|^\+|^@", v) else v for v in value) + "]"
    elif isinstance(value, str) and _scalar(value) != value:
        # A string that would read back as something else (digits, true, a quoted string) is quoted.
        value = '"%s"' % value
    return "%s: %s" % (key, value)


def render(record):
    """Write a parsed record (the dict `parse` returns) as WHOM.md text: the four sections, in order."""
    return _render(record)


def body(text):
    """Everything after the front matter, as one string."""
    return _body(text)


def _render(record):
    """Write a record with the four sections only, in order."""
    lines = ["---"] + [_meta_line(k, v) for k, v in record["meta"].items()] + ["---", "", "# %s" % record["title"]]
    for note in record["notes"]:
        lines += ["", note]
    for name in SECTIONS:
        items = record["sections"].get(name)
        if not items:
            continue
        lines += ["", "## %s" % name]
        for item in items:
            lines.append("- " + item["line"])
            lines += ["  - " + sub for sub in item["sub"]]
    return "\n".join(lines) + "\n"


def serve(text):
    """What may be handed to a program: the four sections and the defined keys.

    The holder's private sections, their own front-matter keys, and any loose
    text outside list items are left behind.
    """
    record = parse(text)
    record["meta"] = {k: v for k, v in record["meta"].items() if k in DEFINED_KEYS}
    if record["meta"].get("known"):
        record["notes"] = []
    return _render(record)


# ---------------------------------------------------------------- budget

def trim(text, budget):
    """Cut a record to at most `budget` characters, least important first.

    The order is fixed by the spec so two producers trim the same way. Whatever
    is dropped whole is named in `omitted`, so a reader can tell "left out"
    from "nothing known". Private content is removed first: trimming is for
    records about to be handed to a program.
    """
    record = parse(serve(text))
    meta, sections = record["meta"], record["sections"]
    meta["budget"] = budget
    omitted = list(meta.get("omitted") or [])

    def fits():
        if omitted:
            meta["omitted"] = omitted
        return len(_render(record)) <= budget

    def drop_section(name):
        if sections.pop(name, None):
            if name.lower() not in omitted:
                omitted.append(name.lower())

    def mutual():
        return [(item, read_mutual(item)) for item in sections.get("Mutual", [])]

    def strip_sub(prefixes):
        for item, entry in mutual():
            if entry:
                item["sub"] = [s for s in item["sub"] if not s.lower().startswith(prefixes)]

    def unquote():
        # Keep the pointer to the evidence, drop the words.
        for item, _ in mutual():
            kept = []
            for sub in item["sub"]:
                key = sub.split(":", 1)[0].strip().lower()
                if key in ("mine", "theirs"):
                    _, sources = _split_sources(sub.split(":", 1)[1])
                    sub = "%s: %s" % (key, " ".join("[%s %s]" % (s["label"], s["date"]) for s in sources))
                kept.append(sub)
            item["sub"] = kept
        if '"' not in _body(_render(record)):
            meta["tier"] = "derived"

    def shrink_header():
        # The floor: who the record is about and that everything else was left out.
        for key in [k for k in meta if k not in HEADER_FLOOR]:
            del meta[key]

    as_of = str(meta.get("as_of") or "")

    def upcoming(item):
        # A dated History entry later than the record's own date: something scheduled.
        entry = read_entry(item)
        return bool(entry["date"]) and entry["date"] > as_of

    def keep(name, predicate, reader):
        if name in sections:
            sections[name] = [i for i in sections[name] if predicate(reader(i))]
            if not sections[name]:
                drop_section(name)

    steps = [
        lambda: keep("History", upcoming, lambda item: item),
        lambda: keep("Owed", lambda c: c is None or c["status"] == "open", read_owed),
        lambda: keep("Mutual", lambda d: d is None or d["status"] != "superseded", read_mutual),
        lambda: strip_sub(("instead of",)),
        lambda: strip_sub(("why", "match")),
        lambda: sections.__setitem__("Who", sections["Who"][:1]) if "Who" in sections else None,
        unquote,
        lambda: keep("Mutual", lambda d: d is None or d["status"] == "attested", read_mutual),
        lambda: keep("Owed", lambda c: c is None or c["confirmed"], read_owed),
        lambda: drop_section("Who"),
        lambda: drop_section("History"),
        lambda: drop_section("Mutual"),
        lambda: drop_section("Owed"),
        shrink_header,
    ]
    if fits():
        return _render(record)
    for step in steps:
        step()
        if fits():
            break
    return _render(record)


# ---------------------------------------------------------------- keeping a file

def _segments(body):
    """Split body lines into [[heading or None, lines], ...], keeping every line."""
    segments = [[None, []]]
    for line in body:
        if line.startswith("## "):
            segments.append([line[3:].strip(), []])
        else:
            segments[-1][1].append(line)
    return segments


def _items(lines):
    """Group a section's lines into (first line, [continuation lines]) per list item; other lines stand alone."""
    out = []
    for line in lines:
        if re.match(r"^\s+- ", line) and out and out[-1][0].startswith("- "):
            out[-1][1].append(line)
        else:
            out.append((line, []))
    return out


def _content(lines):
    """A section's lines without the blank lines that only separate it from the next heading."""
    lines = list(lines)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def merge(kept, fresh):
    """Refresh a kept file with newly produced facts, in place.

    The holder's content is never touched: the Who section, confirmed Owed
    entries, every Mutual entry, private sections, their own front-matter keys,
    and any loose text. The program's content is replaced: the defined
    front-matter keys, History, and unconfirmed Owed entries. Every line
    that is not replaced comes back exactly as it was written.
    """
    new = parse(fresh)
    if not new["meta"].get("known"):
        return kept  # the producer no longer recognises the person; the holder's file stands
    parse(kept)  # raises if the kept file is not a record at all
    front, body = _split(kept)
    fresh_sections = {name: _content(lines) for name, lines in _segments(_split(fresh)[1]) if name in SECTIONS}
    segments = _segments(body)
    by_name = {name: lines for name, lines in segments if name in SECTIONS}

    def has_items(name):
        return any(line.startswith("- ") for line in by_name.get(name, []))

    # --- Mutual: the holder's entries stay; a program may only add proposals.
    held = [read_mutual({"line": first[2:].strip(), "sub": []}) for first, _ in _items(by_name.get("Mutual", []))
            if first.startswith("- ")]
    codes = {match_code(d["statement"], d["date"]) for d in held if d}
    d_number = max([int(d["id"][1:]) for d in held if d], default=0)
    renamed, proposals = {}, []
    for first, rest in _items(fresh_sections.get("Mutual", [])):
        entry = read_mutual({"line": first[2:].strip(), "sub": []}) if first.startswith("- ") else None
        if entry is None or entry["status"] != "proposed" or match_code(entry["statement"], entry["date"]) in codes:
            continue
        d_number += 1
        renamed[entry["id"]] = "M%d" % d_number
        proposals += [re.sub(r"^- M\d+", "- " + renamed[entry["id"]], first)] + rest

    # --- Owed: the holder's entries stay; what the program found before is replaced by what it finds now.
    confirmed_lines, settled, used = [], set(), []
    for first, rest in _items(by_name.get("Owed", [])):
        entry = read_owed({"line": first[2:].strip(), "sub": []}) if first.startswith("- ") else None
        if entry is not None and not entry["confirmed"]:
            continue
        confirmed_lines += [first] + rest
        if entry is not None:
            settled.add(" ".join(entry["text"].lower().split()))
            used.append(int(entry["id"][1:]))
    c_number = max(used, default=0)
    found = []
    for first, rest in _items(fresh_sections.get("Owed", [])):
        entry = read_owed({"line": first[2:].strip(), "sub": []}) if first.startswith("- ") else None
        if entry is None or entry["confirmed"]:
            continue  # a program does not confirm on the holder's behalf
        if " ".join(entry["text"].lower().split()) in settled:
            continue  # the holder already has this one, in whatever state they left it
        c_number += 1
        line = re.sub(r"^- O\d+", "- O%d" % c_number, first)
        if entry["from"]:
            # Point at the Mutual entry's new id, or drop the pointer if that entry was not kept.
            target = renamed.get(entry["from"])
            line = line.replace("from %s" % entry["from"], "from %s" % target) if target else re.sub(r",? ?from M\d+", "", line)
        found.append(line)

    replacement = {
        "Who": by_name["Who"] if has_items("Who") else fresh_sections.get("Who"),
        "History": fresh_sections.get("History"),
        "Owed": (_content(confirmed_lines) + found) or None,
        "Mutual": (_content(by_name.get("Mutual", [])) + proposals) or None,
    }

    out, placed = [], set()
    for name, lines in segments:
        if name is None:
            out.append((None, lines))
        elif name not in SECTIONS:
            out.append((name, lines))  # private: exactly as written
        elif name == "Who" and has_items("Who"):
            out.append((name, lines))
            placed.add(name)
        elif replacement.get(name):
            out.append((name, _content(replacement[name]) + [""]))
            placed.add(name)
        # else: a program-owned section with nothing in it now is removed
    for name in SECTIONS:
        if name in placed or not replacement.get(name):
            continue
        later = SECTIONS[SECTIONS.index(name) + 1:]
        position = next((i for i, (n, _) in enumerate(out) if n in later), None)
        if position is None:
            last = [i for i, (n, _) in enumerate(out) if n in SECTIONS]
            # After the last section of the format; with none yet, before the first private section.
            position = last[-1] + 1 if last else next((i for i, (n, _) in enumerate(out) if n is not None), len(out))
        if position > 0 and out[position - 1][1] and out[position - 1][1][-1].strip():
            out[position - 1] = (out[position - 1][0], out[position - 1][1] + [""])
        out.insert(position, (name, _content(replacement[name]) + [""]))

    body_out = []
    for name, lines in out:
        if name is not None:
            body_out.append("## %s" % name)
        body_out += lines

    # --- front matter: the program's keys are rewritten in place; the holder's lines are left as typed.
    fresh_meta = {k: v for k, v in new["meta"].items() if k in PROGRAM_KEYS}
    front_out, seen = [], set()
    for line in front:
        key = line.split(":", 1)[0].strip() if ":" in line else None
        if key in ("budget", "omitted", "query", "candidates"):
            continue
        if key in PROGRAM_KEYS:
            if key in fresh_meta:
                front_out.append(_meta_line(key, fresh_meta[key]))
            seen.add(key)
        else:
            front_out.append(line)
    front_out += [_meta_line(k, v) for k, v in fresh_meta.items() if k not in seen]

    result = "\n".join(["---"] + front_out + ["---"] + body_out)
    if '"' in _body(serve(result)):
        result = re.sub(r"(?m)^tier: .*$", "tier: quoted", result, count=1)
    return result if result.endswith("\n") else result + "\n"


# ---------------------------------------------------------------- command line

def _slurp(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main(argv):
    if len(argv) < 2 or argv[1] not in ("lint", "json", "serve", "trim", "merge", "match"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    command, args = argv[1], argv[2:]
    if command == "match":
        if len(args) != 2:
            print('usage: whom.py match "STATEMENT" DATE', file=sys.stderr)
            return 2
        print(match_code(args[0], args[1]))
        return 0
    if command == "lint":
        kept = "--kept" in args
        paths = [a for a in args if a != "--kept"]
        failed = False
        for path in paths:
            problems = lint(_slurp(path), kept=kept)
            print("%s: %s" % (path, "ok" if not problems else "%d problem(s)" % len(problems)))
            for problem in problems:
                print("  - " + problem)
            failed = failed or bool(problems)
        return 1 if failed or not paths else 0
    if command == "json":
        print(json.dumps(to_json(_slurp(args[0])), indent=2, ensure_ascii=False))
        return 0
    if command == "serve":
        sys.stdout.write(serve(_slurp(args[0])))
        return 0
    if command == "merge":
        if len(args) != 2:
            print("usage: whom.py merge KEPT FRESH", file=sys.stderr)
            return 2
        sys.stdout.write(merge(_slurp(args[0]), _slurp(args[1])))
        return 0
    if command == "trim":
        if len(args) != 3 or args[1] != "--budget" or not args[2].isdigit():
            print("usage: whom.py trim FILE --budget N", file=sys.stderr)
            return 2
        sys.stdout.write(trim(_slurp(args[0]), int(args[2])))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

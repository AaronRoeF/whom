#!/usr/bin/env python3
"""Reference reader for WHOM.md, version 0.1. Standard library only.

    python3 whom.py lint FILE...            check files against the spec
    python3 whom.py json FILE               print the JSON view of a record
    python3 whom.py trim FILE --budget N    print the record cut to fit N characters
    python3 whom.py merge KEPT FRESH        refresh a kept record without losing the holder's judgement
    python3 whom.py half "STATEMENT" DATE   print a tally's matching half

This file is the executable form of SPEC.md. Where the two disagree, that is a
bug in one of them: please report it.
"""
import hashlib
import json
import re
import sys

VERSION = "0.1"
SECTIONS = ["Who", "History", "Owed", "Mutual", "Next"]
IDENTITY = {"confirmed", "probable", "ambiguous", "unknown"}
TIERS = {"derived", "quoted"}
OWED_STATUS = {"open", "done", "dropped"}
TALLY_STATUS = {"proposed", "attested", "disputed", "superseded"}
TALLY_KEYS = {"why", "instead of", "mine", "theirs", "produced", "supersedes", "superseded by", "half"}
LIST_KEYS = {"emails", "phones", "handles", "candidates", "omitted"}
HEADER_FLOOR = ("whom", "holder", "as_of", "known", "identity", "tier", "name", "query", "budget", "omitted")

DATE = r"\d{4}-\d{2}-\d{2}"
TAG = re.compile(r"\[([^\[\]]+?) (%s)\]" % DATE)
TAGS_AT_END = re.compile(r"((?:\s*\[[^\[\]]+\])+)\s*$")
OWED = re.compile(r"^(O\d+) (I owe|They owe): (.+?) \(([^()]*)\)$")
TALLY = re.compile(r"^(T\d+) (\w+) (%s): (.+)$" % DATE)
SCHEDULED = re.compile(r"^(%s)(?: (\d{2}:\d{2}))?: (.+)$" % DATE)
QUOTE = re.compile(r'"([^"]*)"')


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


def _front_matter(lines):
    if not lines or lines[0].strip() != "---":
        raise WhomError("a record starts with a front-matter block between --- lines")
    meta, i = {}, 1
    while i < len(lines) and lines[i].strip() != "---":
        line = lines[i]
        i += 1
        if not line.strip():
            continue
        if ":" not in line:
            raise WhomError("front matter line %d is not `key: value`" % i)
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = _inline_list(value)
        elif key in LIST_KEYS:
            meta[key] = [str(_scalar(value))] if value else []
        else:
            meta[key] = _scalar(value)
    if i >= len(lines):
        raise WhomError("front matter is not closed with ---")
    return meta, i + 1


def _split_sources(text):
    """Return (text without trailing source tags, [{label, date}, ...])."""
    match = TAGS_AT_END.search(text)
    if not match:
        return text.strip(), []
    sources = [{"label": label.strip(), "date": date} for label, date in TAG.findall(match.group(1))]
    if not sources:
        return text.strip(), []
    return text[: match.start()].strip(), sources


def _body(text):
    """Everything after the front matter."""
    parts = text.replace("\r\n", "\n").split("\n---\n", 1)
    return parts[1] if len(parts) == 2 else ""


def parse(text):
    """Parse a record into a plain dict. Raises WhomError if it has no usable shape."""
    lines = text.replace("\r\n", "\n").split("\n")
    meta, start = _front_matter(lines)
    record = {"meta": meta, "title": None, "sections": {}, "order": [], "notes": []}
    section, item = None, None
    for raw in lines[start:]:
        if not raw.strip():
            continue
        if raw.startswith("# "):
            record["title"] = raw[2:].strip()
        elif raw.startswith("## "):
            section = raw[3:].strip()
            record["sections"][section] = []
            record["order"].append(section)
            item = None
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


def read_tally(item):
    match = TALLY.match(item["line"])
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


def read_next(item):
    text, sources = _split_sources(item["line"])
    if text.startswith("Suggested:"):
        return {"suggested": True, "date": None, "time": None, "text": text[len("Suggested:"):].strip(), "sources": sources}
    match = SCHEDULED.match(text)
    if match:
        return {"suggested": False, "date": match.group(1), "time": match.group(2), "text": match.group(3), "sources": sources}
    return None


def _evidence(value):
    """A `mine:` / `theirs:` value: optional words, optional quote, source tags."""
    text, sources = _split_sources(value)
    quote = QUOTE.search(text)
    return {"text": text, "quote": quote.group(1) if quote else None, "sources": sources}


def half(statement, date):
    """The matching half of a tally: equal for two holders who recorded the same thing."""
    canonical = " ".join(statement.lower().split()).rstrip(".") + "|" + date
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- lint

def lint(text):
    """Return a list of problems. An empty list means the record conforms."""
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

    seen = [s for s in record["order"] if s in SECTIONS]
    for name in record["order"]:
        if name not in SECTIONS:
            say("unknown section `## %s` (allowed, in order: %s)" % (name, ", ".join(SECTIONS)))
    if seen != sorted(seen, key=SECTIONS.index) or len(seen) != len(set(seen)):
        say("sections must appear once each and in the order %s" % ", ".join(SECTIONS))
    for name in meta.get("omitted") or []:
        if name.capitalize() not in SECTIONS:
            say("front matter: `omitted` names an unknown section `%s`" % name)
        elif name.capitalize() in record["sections"]:
            say("front matter: `omitted` lists `%s`, but that section is present" % name)

    quoted = False

    def need_sources(where, sources):
        if not sources:
            say("%s: every claim ends with a source and a date, like [mail 2026-11-17]" % where)

    for section in ("Who", "History"):
        for n, item in enumerate(record["sections"].get(section, []), 1):
            claim = read_claim(item)
            need_sources("%s line %d" % (section, n), claim["sources"])
            quoted = quoted or bool(QUOTE.search(claim["text"]))

    owed_ids, tally_ids = set(), set()
    owed = [read_owed(i) for i in record["sections"].get("Owed", [])]
    tallies = [read_tally(i) for i in record["sections"].get("Mutual", [])]
    for n, entry in enumerate(owed, 1):
        if entry is None:
            say("Owed line %d: expected `O1 I owe: what. (open, due 2026-11-30, from T1) [source date]`" % n)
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

    for n, tally in enumerate(tallies, 1):
        if tally is None:
            say("Mutual line %d: expected `T1 attested 2026-11-17: what was agreed.`" % n)
            continue
        ident, fields = tally["id"], tally["fields"]
        if ident in tally_ids:
            say("Mutual: %s is used twice" % ident)
        tally_ids.add(ident)
        if tally["status"] not in TALLY_STATUS:
            say("Mutual %s: status must be one of %s" % (ident, ", ".join(sorted(TALLY_STATUS))))
        for key in fields:
            if key not in TALLY_KEYS:
                say("Mutual %s: unknown line `%s:`" % (ident, key))
        for line in tally.get("unknown", []):
            say("Mutual %s: did not understand `%s`" % (ident, line))
        sides = {side: _evidence(fields[side]) for side in ("mine", "theirs") if side in fields}
        for side, evidence in sides.items():
            need_sources("Mutual %s `%s`" % (ident, side), evidence["sources"])
            quoted = quoted or (side == "theirs" and evidence["quote"] is not None)
        # The rule the format exists for: agreement is never inferred from one side.
        if tally["status"] in ("attested", "superseded") and len(sides) < 2:
            say("Mutual %s: `%s` needs evidence from both sides (`mine:` and `theirs:`); with one side it is `proposed`"
                % (ident, tally["status"]))
        if tally["status"] == "proposed" and not sides:
            say("Mutual %s: a proposal needs `mine:` or `theirs:`" % ident)
        if tally["status"] == "superseded" and "superseded by" not in fields:
            say("Mutual %s: a superseded tally names its successor with `superseded by:`" % ident)
        if "half" in fields and fields["half"] != half(tally["statement"], tally["date"]):
            say("Mutual %s: `half` does not match the statement and date" % ident)

    omitted = {name.lower() for name in meta.get("omitted") or []}
    for tally in [t for t in tallies if t]:
        for key in ("supersedes", "superseded by"):
            target = tally["fields"].get(key)
            if target and target not in tally_ids and not meta.get("budget"):
                say("Mutual %s: `%s: %s` points at a tally that is not in the record" % (tally["id"], key, target))
        for target in [p.strip() for p in tally["fields"].get("produced", "").split(",") if p.strip()]:
            if target not in owed_ids and "owed" not in omitted and not meta.get("budget"):
                say("Mutual %s: `produced: %s` points at a commitment that is not in the record" % (tally["id"], target))
    for entry in [o for o in owed if o]:
        if entry["from"] and entry["from"] not in tally_ids and "mutual" not in omitted and not meta.get("budget"):
            say("Owed %s: `from %s` points at a tally that is not in the record" % (entry["id"], entry["from"]))

    for n, item in enumerate(record["sections"].get("Next", []), 1):
        entry = read_next(item)
        if entry is None:
            say("Next line %d: expected `2026-12-03: what. [source date]` or `Suggested: what. [suggested date]`" % n)
            continue
        need_sources("Next line %d" % n, entry["sources"])
        if entry["suggested"] and not any(s["label"] == "suggested" for s in entry["sources"]):
            say("Next line %d: a suggestion is tagged [suggested DATE], so nobody mistakes it for a fact" % n)

    if meta.get("tier") == "derived" and (quoted or '"' in _body(text)):
        say("tier is `derived`, but the record contains quoted text; use tier `quoted` or remove the quotes")
    # A header with every section left out is the floor: it may exceed a budget too small to hold it.
    if isinstance(meta.get("budget"), int) and len(text) > meta["budget"] and record["sections"]:
        say("the record is %d characters, over its stated budget of %d" % (len(text), meta["budget"]))
    return problems


# ---------------------------------------------------------------- JSON view

def to_json(text):
    """The JSON view of a record. Lossless for everything the spec defines."""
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
    out["who"] = [read_claim(i) for i in sections.get("Who", [])]
    out["history"] = [read_claim(i) for i in sections.get("History", [])]
    out["owed"] = [o for o in (read_owed(i) for i in sections.get("Owed", [])) if o]
    out["mutual"] = []
    for tally in (read_tally(i) for i in sections.get("Mutual", [])):
        if not tally:
            continue
        fields = tally.pop("fields")
        tally["why"] = fields.get("why")
        tally["instead_of"] = [p.strip().rstrip(".") for p in fields.get("instead of", "").split(";") if p.strip()]
        for side in ("mine", "theirs"):
            tally[side] = _evidence(fields[side]) if side in fields else None
        tally["produced"] = [p.strip() for p in fields.get("produced", "").split(",") if p.strip()]
        tally["supersedes"] = fields.get("supersedes")
        tally["superseded_by"] = fields.get("superseded by")
        tally["half"] = fields.get("half") or half(tally["statement"], tally["date"])
        out["mutual"].append(tally)
    out["next"] = [n for n in (read_next(i) for i in sections.get("Next", [])) if n]
    return out


# ---------------------------------------------------------------- budget

def _render(record):
    meta = record["meta"]
    lines = ["---"]
    for key, value in meta.items():
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, list):
            value = "[" + ", ".join('"%s"' % v if re.search(r"[,<>\[\]:]|^\+", v) else v for v in value) + "]"
        lines.append("%s: %s" % (key, value))
    lines += ["---", "", "# %s" % record["title"]]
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


def trim(text, budget):
    """Cut a record to at most `budget` characters, least important first.

    The order is fixed by the spec so two producers trim the same way:
    history, then what is settled, then the reasons, then background, and only
    at the very end open commitments and attested tallies. Whatever is dropped
    whole is named in `omitted`, so a reader can tell "left out" from "nothing".
    """
    record = parse(text)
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

    def tallies():
        return [(item, read_tally(item)) for item in sections.get("Mutual", [])]

    def strip_sub(prefixes, statuses=None):
        for item, tally in tallies():
            if tally and (statuses is None or tally["status"] in statuses):
                item["sub"] = [s for s in item["sub"] if not s.lower().startswith(prefixes)]

    def unquote():
        # Keep the pointer to the evidence, drop the words.
        for item, _ in tallies():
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

    def keep(name, predicate, reader):
        if name in sections:
            sections[name] = [i for i in sections[name] if predicate(reader(i))]
            if not sections[name]:
                drop_section(name)

    steps = [
        lambda: drop_section("History"),
        lambda: keep("Owed", lambda o: o is None or o["status"] == "open", read_owed),
        lambda: keep("Mutual", lambda t: t is None or t["status"] != "superseded", read_tally),
        lambda: strip_sub(("instead of",)),
        lambda: strip_sub(("why", "half")),
        lambda: keep("Next", lambda n: n is None or not n["suggested"], read_next),
        lambda: sections.__setitem__("Who", sections["Who"][:1]) if "Who" in sections else None,
        unquote,
        lambda: keep("Mutual", lambda t: t is None or t["status"] == "attested", read_tally),
        lambda: keep("Owed", lambda o: o is None or o["confirmed"], read_owed),
        lambda: drop_section("Who"),
        lambda: drop_section("Next"),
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


# ---------------------------------------------------------------- keeping a record

def merge(kept, fresh):
    """Refresh a kept record with newly produced facts.

    A kept record holds two kinds of thing. What the holder wrote or confirmed
    is theirs: the Who section, confirmed commitments, and every tally. What a
    program derives is replaceable: the header, History, Next, and unconfirmed
    commitments. A refresh renews the second kind and never touches the first.
    """
    old, new = parse(kept), parse(fresh)
    if not new["meta"].get("known"):
        return kept  # the producer no longer recognises the person; keep what the holder has
    meta, sections = new["meta"], new["sections"]
    for key in ("budget", "omitted"):
        meta.pop(key, None)
    if "uid" in old["meta"] and "uid" not in meta:
        meta["uid"] = old["meta"]["uid"]

    if old["sections"].get("Who"):
        sections["Who"] = old["sections"]["Who"]

    # Tallies: the holder's stay; a program may only add proposals, never an attested decision.
    held = list(old["sections"].get("Mutual", []))
    halves = {half(t["statement"], t["date"]) for t in (read_tally(i) for i in held) if t}
    t_number = max([int(t["id"][1:]) for t in (read_tally(i) for i in held) if t], default=0)
    renamed = {}
    for item in sections.get("Mutual", []):
        tally = read_tally(item)
        if tally is None or tally["status"] != "proposed" or half(tally["statement"], tally["date"]) in halves:
            continue
        t_number += 1
        renamed[tally["id"]] = "T%d" % t_number
        held.append({"line": re.sub(r"^T\d+", renamed[tally["id"]], item["line"]), "sub": item["sub"]})
    if held:
        sections["Mutual"] = held
    else:
        sections.pop("Mutual", None)

    confirmed = [i for i in old["sections"].get("Owed", []) if (read_owed(i) or {"confirmed": True})["confirmed"]]
    settled = {" ".join(o["text"].lower().split()) for o in (read_owed(i) for i in confirmed) if o}
    used = [int(o["id"][1:]) for o in (read_owed(i) for i in confirmed) if o]
    number = max(used, default=0)
    found = []
    for item in sections.get("Owed", []):
        entry = read_owed(item)
        if entry is None or entry["confirmed"]:
            continue  # a program does not confirm on the holder's behalf
        if " ".join(entry["text"].lower().split()) in settled:
            continue  # the holder already has this one, in whatever state they left it
        number += 1
        line = re.sub(r"^O\d+", "O%d" % number, item["line"])
        if entry["from"]:
            # Point at the tally's new name, or drop the pointer if that tally was not kept.
            target = renamed.get(entry["from"])
            line = line.replace("from %s" % entry["from"], "from %s" % target) if target else re.sub(r",? ?from T\d+", "", line)
        found.append({"line": line, "sub": item["sub"]})
    if confirmed or found:
        sections["Owed"] = confirmed + found
    else:
        sections.pop("Owed", None)

    if '"' in _body(_render(new)):
        meta["tier"] = "quoted"
    return _render(new)


# ---------------------------------------------------------------- command line

def _slurp(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main(argv):
    if len(argv) < 2 or argv[1] not in ("lint", "json", "trim", "merge", "half"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    command, args = argv[1], argv[2:]
    if command == "half":
        if len(args) != 2:
            print('usage: whom.py half "STATEMENT" DATE', file=sys.stderr)
            return 2
        print(half(args[0], args[1]))
        return 0
    if command == "lint":
        failed = False
        for path in args:
            problems = lint(_slurp(path))
            print("%s: %s" % (path, "ok" if not problems else "%d problem(s)" % len(problems)))
            for problem in problems:
                print("  - " + problem)
            failed = failed or bool(problems)
        return 1 if failed or not args else 0
    if command == "json":
        print(json.dumps(to_json(_slurp(args[0])), indent=2, ensure_ascii=False))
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

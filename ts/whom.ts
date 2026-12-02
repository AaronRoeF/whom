#!/usr/bin/env node
// A reader for WHOM.md, version 0.2, in TypeScript; it also reads 0.1. No dependencies.
//
// This file follows whom.py, the reference reader, function for function, so the two can be read side by
// side: `_split_sources` there is `splitSources` here. A few names differ because the Python one is taken
// in JavaScript: `_text` is `asText`, `_split` is `splitDocument`, `_private` is `isPrivate`.
//
// A file is the whole file its owner keeps, Private section included. A record is what a program is handed:
// the four sections and nothing private.
//
// Where this file and whom.py disagree, whom.py and SPEC.md are right, and this file has a bug.
import { createHash } from "node:crypto";
import { readFileSync, realpathSync } from "node:fs";
import { pathToFileURL } from "node:url";

const USAGE = `Reader for WHOM.md, version 0.2, in TypeScript; it also reads 0.1. No dependencies.

    node whom.ts json FILE                 print the JSON view of a record
    node whom.ts match "STATEMENT" DATE    print a Mutual entry's match code

Not in this reader yet: lint, serve and trim. Never in it: merge, which whom.py does.

A file is the whole file its owner keeps, Private section included. A record
is what a program is handed: the four sections and nothing private.`;

const COMMANDS = ["lint", "json", "serve", "trim", "merge", "match"];
const SECTIONS = ["Who", "History", "Open", "Mutual"];
const KNOWN = new Set(["confirmed", "probable"]); // the identities that mean a known person
const OPEN_MARKS = new Set(["done", "dropped"]);
const LIST_KEYS = new Set(["emails", "phones", "handles", "candidates", "omitted", "pinned"]);
// The person keys: the ones that describe the person. One a file holds is the owner's.
const PERSON_KEYS = ["name", "emails", "phones", "handles", "org", "title", "uid"];
const LABELED_KEYS = ["emails", "phones", "handles"]; // the list keys whose items may carry a label
const PRIVATE_CHANGE = "Changed private notes"; // a change to the Private section is logged as these words and a period

// ---------------------------------------------------------------- Python's text, in JavaScript
//
// whom.py is the authority, so each pattern below reads text as Python's `re` does, not as JavaScript does:
// white space is what `str.isspace` says (JavaScript's `\s` also takes U+FEFF and leaves out U+001C to U+001F
// and U+0085), a digit is any decimal digit of Unicode (`\d` in JavaScript is 0 to 9 only), and `.` is every
// character but a line feed (in JavaScript it also stops at U+000D, U+2028 and U+2029). Every pattern has the
// `u` flag, so it reads code points, as Python does, and never half of a character outside the first plane.

const WS = String.raw`\t\n\v\f\r\x1c-\x1f \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000`;
const S = `[${WS}]`; // Python's \s
const NOT_S = `[^${WS}]`; // Python's \S
const D = String.raw`\p{Nd}`; // Python's \d
const ANY = String.raw`[^\n]`; // Python's .
const WORD = String.raw`\p{L}\p{N}_`; // inside a class, Python's \w

function re(source: string, flags = ""): RegExp {
  return new RegExp(source, flags + "u");
}

const DIGIT = re(D);
const UNPRINTABLE = re(String.raw`[\p{C}\p{Z}]`); // what Python's repr writes as an escape, the space apart
const LEFT = re(`^${S}+`);
const RIGHT = re(`${S}+$`);
const GAP = re(`${S}+`);

/** Python's `str.strip()`. */
function strip(text: string): string {
  return text.replace(LEFT, "").replace(RIGHT, "");
}

/** Python's `str.rstrip()`. */
function rstrip(text: string): string {
  return text.replace(RIGHT, "");
}

/** Python's `str.split()`: the words between runs of white space. */
function words(text: string): string[] {
  const inner = strip(text);
  return inner ? inner.split(GAP) : [];
}

/** Python's `str.split(sep, 1)` for a line that holds `sep`: the text before the first one and the text after. */
function splitOnce(text: string, sep: string): [string, string] {
  const at = text.indexOf(sep);
  return [text.slice(0, at), text.slice(at + sep.length)];
}

/** Python's `int()` of a run of decimal digits. Any digit of Unicode counts, and a number of any size is exact. */
function toInt(text: string): number | bigint {
  if ([...text].length > 4300) {
    throw new RangeError("a number of more than 4300 digits is not read"); // Python refuses it too (3.11 and later)
  }
  let digits = "";
  for (const ch of text) {
    // The decimal digits of a script are ten code points in a row, zero first, so a digit's value is its
    // place in the run of digits it stands in.
    let at = ch.codePointAt(0)!, below = 0;
    while (at >= 0x80 && DIGIT.test(String.fromCodePoint(at - below - 1))) below++;
    digits += at < 0x80 ? ch : String(below % 10);
  }
  const value = BigInt(digits);
  return value <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(value) : value;
}

/** Python's `repr()` of a string. */
function repr(text: string): string {
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  const hex = (code: number, width: number) => code.toString(16).padStart(width, "0");
  let out = "";
  for (const ch of text) {
    const code = ch.codePointAt(0)!;
    if (ch === quote || ch === "\\") out += "\\" + ch;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (ch === " " || !UNPRINTABLE.test(ch)) out += ch;
    else out += code <= 0xff ? "\\x" + hex(code, 2) : code <= 0xffff ? "\\u" + hex(code, 4) : "\\U" + hex(code, 8);
  }
  return quote + out + quote;
}

/** Python's `str()` of a front-matter value, or of None when the key is not there. */
function str(value: MetaValue | null): string {
  if (value === null) return "None";
  if (typeof value === "boolean") return value ? "True" : "False";
  if (Array.isArray(value)) return "[" + value.map(repr).join(", ") + "]";
  return String(value);
}

/** A Python dict with keys of any text: it keeps the order the keys were first written in, which an object
 * in JavaScript does not for a key that reads as a whole number (`5550142`). */
class Dict<V> extends Map<string, V> {
  toJSON(): Record<string, V> {
    return Object.fromEntries(this);
  }
}

/** Python's `json.dumps(value, indent=2, ensure_ascii=False)`, byte for byte. */
function dumps(value: unknown, indent = ""): string {
  if (value === null || value === undefined) return "null";
  if (typeof value === "string") return JSON.stringify(value); // the same escapes as Python's, for text that is valid Unicode
  if (typeof value !== "object") return String(value); // true, false, and a number of any size
  const inner = indent + "  ";
  const close = "\n" + indent;
  if (Array.isArray(value)) {
    return value.length ? "[\n" + value.map((one) => inner + dumps(one, inner)).join(",\n") + close + "]" : "[]";
  }
  const pairs: [string, unknown][] = value instanceof Map ? [...value] : Object.entries(value);
  if (!pairs.length) return "{}";
  return "{\n" + pairs.map(([key, one]) => inner + JSON.stringify(key) + ": " + dumps(one, inner)).join(",\n") + close + "}";
}

const DATE = `${D}{4}-${D}{2}-${D}{2}`;
const TAG = String.raw`\[([^\[\]]+?) (${DATE})\]`;
const TAG_ALONE = re(`^${TAG}$`);
const TAG_EACH = re(TAG, "g");
const TAG_LAST = re(String.raw`${S}*\[[^\[\]]+\]$`); // a bracketed group at the end, and the white space before it
const OPEN = re(String.raw`^(O${D}+) (I will|They will): (${ANY}+?)(?: \(([^()]*)\))?$`);
const MUTUAL = re(String.raw`^(M${D}+)(?: ([A-Za-z]+))? (${DATE}): (${ANY}+)$`);
const DATED = re(String.raw`^(${DATE})(?: (${D}{2}:${D}{2}))?: (${ANY}+)$`);
const QUOTE_MARKS = '"\u201c\u201d'; // a straight or a curly double quotation mark, defined once
const QUOTE = re(`[${QUOTE_MARKS}]([^${QUOTE_MARKS}]*)[${QUOTE_MARKS}]`);
const LABEL = re(String.raw`^([A-Z][A-Za-z]*(?: [A-Za-z]+){0,2}): (${ANY}+)$`);
const UNCONFIRMED = re(String.raw`${S}*\(unconfirmed\)$`);
const LIST_LABEL = re(String.raw`^(${ANY}*${NOT_S}) \(([a-z][a-z -]{0,19})\)$`); // `+1 555 0142 (mobile)`: a value and its label
// In any capitals, Python's `i` is also the dotted capital I (U+0130) and the dotless small i (U+0131), which
// JavaScript's `i` flag does not take for one. They are written out.
const I = "[i\u0130\u0131]";
const PRIVATE_ENTRY = re(`^${S}*changed${S}+pr${I}vate${S}+notes`, "i"); // what lint takes for an attempt at a private change entry
// A line Markdown shows as a heading: one to six `#` and then white space or the end of the line, however far
// the line is indented. A line that starts `##` with no space after is taken for one too, so a slip of the hand
// never puts the notes under it into a record.
const HEADING = re(String.raw`^[ \t]*(?:#{1,6}(?=[ \t]|$)|##)`);
const UNDERLINE = re(String.raw`^ {0,3}(?:=+|-+)[ \t]*$`); // under a line of text, it makes that line a heading
const LIST_ITEM = re(String.raw`^[ \t]*(?:[-*+]|${D}+[.)])(?:[ \t]|$)`);
const OTHER_BULLET = re(String.raw`^[ \t]*(?:[*+]|${D}+[.)])[ \t]`); // a list item Markdown accepts and this format does not
const NAMED = new Set([...SECTIONS.map((name) => name.toLowerCase()), "private"]); // the names a heading must be written exactly to carry
// A line that is the word Private made to look like a heading, with emphasis or a colon. It starts no section.
const STAND_IN = re("^[ \\t]*(?:[-*+][ \\t]+)?[*_`~ \\t]*pr" + I + "vate[*_`~ \\t]*:?[*_`~ \\t]*$", "i");
const EXACT = re(`^## ${NOT_S}`); // a heading written exactly: `## ` and a name
const SUB_ITEM = re(`^${S}+- `);
const HASHES_AFTER = re(String.raw`[ \t]+#+[ \t]*$`); // the `#` Markdown lets close a heading
const NAMES_PRIVATE = re(`^private(?![${WORD}])`); // Python's `private\b`
const BEFORE_NAME = re(String.raw`^[^\p{L}\p{N}]+`); // Python's `^[\W_]+`: what is no letter and no digit
const WHOLE_NUMBER = re(`^${D}+$`);
const DATE_AND_COLON = re(String.raw`^${DATE}(?: ${D}{2}:${D}{2})?:${S}*`);

/** The text is not a WHOM.md document at all (as opposed to a lint finding). */
export class WhomError extends Error {}

/** A front-matter value: text, a whole number, a truth value, or a list of text. */
export type MetaValue = string | number | bigint | boolean | string[];
export type Meta = Map<string, MetaValue>;
/** A list item of a section: its first line without the `- `, and the lines under it. */
export type Item = { line: string; sub: string[] };
export type Source = { label: string; date: string };
/** What a body line is, when it is no ordinary line (`outline`). */
type Mark = ["title", string] | ["section", string] | ["owner", string, string] | ["under", null];
/** A parsed document, as `parse` returns it. */
export type Doc = {
  meta: Meta;
  title: string | null;
  sections: Map<string, Item[]>;
  order: string[];
  private: string[];
  notes: string[];
  headings: [string, string][];
  bullets: [string, string][];
  standIns: string[];
  front: [string, string][];
};
export type Who = { label: string | null; text: string; confirmed: boolean; sources: Source[] };
export type Change = { key: string | null; kind: string; old: string | null; new: string | null };
export type Entry = {
  label: string | null;
  date: string | null;
  time: string | null;
  text: string;
  confirmed: boolean;
  sources: Source[];
  change?: Change;
};
export type Open = {
  id: string;
  by: "me" | "them";
  text: string;
  state: string;
  confirmed: boolean;
  due: string | null;
  from: string | null;
  sources: Source[];
  marks: string[];
  unknown: string[];
};
export type Mutual = {
  id: string;
  status: string;
  date: string;
  statement: string;
  word: string | null;
  fields: Map<string, string>;
  unknown: string[];
};
export type Evidence = { text: string; quote: string | null; sources: Source[] };

// ---------------------------------------------------------------- parsing

/** A front-matter value as text: the quotes around it come off, and it is never a number or a truth value. */
function asText(value: string): string {
  const text = strip(value);
  // `length` counts UTF-16 units here, which is safe: the first and the last unit are compared with a quotation mark.
  if (text.length >= 2 && text[0] === text.at(-1) && (text[0] === '"' || text[0] === "'")) {
    return text.slice(1, -1);
  }
  return text;
}

function scalar(value: string): string | number | bigint | boolean {
  const text = strip(value);
  if (text.length >= 2 && text[0] === text.at(-1) && (text[0] === '"' || text[0] === "'")) {
    return text.slice(1, -1);
  }
  if (text === "true" || text === "false") return text === "true";
  if (WHOLE_NUMBER.test(text)) return toInt(text);
  return text;
}

/** Split `[a, "b, c", d]` on commas that are outside quotes. Every item is text.
 *
 * A quotation mark opens a quoted item only at the start of an item. Anywhere
 * else it is text: `[o'brien@acme.example, pat@acme.example]` is two items.
 */
function inlineList(value: string): string[] {
  const items: string[] = [];
  let current = "", quote: string | null = null;
  for (const ch of strip(value).slice(1, -1)) {
    if (quote) {
      current += ch;
      if (ch === quote) quote = null;
    } else if ((ch === '"' || ch === "'") && !strip(current)) {
      quote = ch;
      current += ch;
    } else if (ch === ",") {
      items.push(current);
      current = "";
    } else {
      current += ch;
    }
  }
  if (strip(current)) items.push(current);
  return items.map(asText);
}

/** Split a list item into [value, label]: `dana@acme.example (work)` is the value with the label `work`.
 *
 * A label is a trailing ` (label)` in lowercase, at most 20 characters, as a
 * contact card has it. The label is null when there is none.
 */
export function splitLabel(item: string): [string, string | null] {
  const match = LIST_LABEL.exec(item);
  return match ? [match[1]!, match[2]!] : [item, null];
}

/** Return [front-matter lines, body lines]. Throws WhomError if there is no front matter. */
function splitDocument(text: string): [string[], string[]] {
  const lines = text.replace(/^\ufeff+/u, "").replaceAll("\r\n", "\n").split("\n");
  while (lines.length && !strip(lines[0]!)) {
    lines.shift(); // blank lines before the front matter are skipped (SPEC section 2)
  }
  if (!lines.length || strip(lines[0]!) !== "---") {
    throw new WhomError("a WHOM.md document starts with a front-matter block between --- lines");
  }
  for (let i = 1; i < lines.length; i++) {
    if (strip(lines[i]!) === "---") return [lines.slice(1, i), lines.slice(i + 1)];
  }
  throw new WhomError("front matter is not closed with ---");
}

function frontMatter(lines: string[]): Meta {
  const meta: Meta = new Map();
  lines.forEach((line, n) => {
    if (!strip(line)) return;
    if (!line.includes(":")) {
      throw new WhomError(`front matter line ${n + 2} is not \`key: value\``);
    }
    const [key, value] = splitOnce(line, ":").map(strip) as [string, string];
    if (value.startsWith("[") && value.endsWith("]")) {
      meta.set(key, inlineList(value));
    } else if (LIST_KEYS.has(key)) {
      meta.set(key, value ? [asText(value)] : []);
    } else if (PERSON_KEYS.includes(key)) {
      meta.set(key, asText(value)); // a person key is text: `uid: 007` is those three characters (SPEC section 3)
    } else {
      meta.set(key, scalar(value));
    }
  });
  return meta;
}

/** [where it starts, the tags] for the run of real source tags at the end of text, or null. A
 * bracketed group that is not a [label date] tag is not one, and ends the run. */
function tagRun(text: string): [number, string] | null {
  const end = rstrip(text).length;
  let start = end;
  for (;;) {
    const match = TAG_LAST.exec(text.slice(0, start));
    if (!match || !TAG_ALONE.test(strip(match[0]))) break;
    start = match.index;
  }
  return start < end ? [start, text.slice(start, end)] : null;
}

/** Return [text without trailing source tags, [{label, date}, ...]]. */
function splitSources(text: string): [string, Source[]] {
  const run = tagRun(text);
  if (!run) return [strip(text), []];
  const sources = [...run[1].matchAll(TAG_EACH)].map((found) => ({ label: strip(found[1]!), date: found[2]! }));
  return [strip(text.slice(0, run[0])), sources];
}

/** The words of a heading line: without the `#` before them, and without the `#` Markdown lets close it. */
function headingName(line: string): string {
  return strip(strip(line).replace(/^#+/u, "").replace(HASHES_AFTER, ""));
}

/** What each body line is: null for an ordinary line, else [kind, name] (SPEC section 2).
 *
 * The kinds are `title` (the first `# ` line, before any section), `section`
 * (exactly `## ` and one of the four names), `owner` (any other line that
 * Markdown shows as a heading, or that starts `##`), and `under` (the
 * underline that makes the line above it a heading). Every `owner`
 * heading starts a section of the owner's, whose lines no record holds. So
 * a heading that is nearly right, like `### Private`, hides what is under
 * it: the reader fails closed. An `owner` mark also holds the heading's
 * words as written, which may be the name of one of the four sections.
 */
function outline(body: string[]): (Mark | null)[] {
  const marks: (Mark | null)[] = body.map(() => null);
  let titled = false, started = false;
  body.forEach((line, n) => {
    if (line.startsWith("## ") && SECTIONS.includes(strip(line.slice(3)))) {
      marks[n] = ["section", strip(line.slice(3))];
      started = true;
    } else if (line.startsWith("# ") && !titled && !started) {
      marks[n] = ["title", strip(line.slice(2))];
      titled = true;
    } else if (HEADING.test(line)) {
      const name = headingName(line);
      marks[n] = ["owner", SECTIONS.includes(name) ? strip(line) : name, name];
      started = true;
    } else if (UNDERLINE.test(line) && n && strip(body[n - 1]!) && marks[n - 1] === null && !LIST_ITEM.test(body[n - 1]!)) {
      const name = strip(body[n - 1]!);
      marks[n - 1] = ["owner", SECTIONS.includes(name) ? name + " " + strip(line) : name, name];
      marks[n] = ["under", null];
      started = true;
    }
  });
  return marks;
}

/** Parse a document. Throws WhomError if it has no usable shape.
 *
 * `sections` holds the four sections the format defines. Any other heading
 * starts a section of the owner's: its name is listed in `private` and its
 * content is not interpreted (`outline`). `headings` lists the headings
 * lint reports, each as [line, why]: one that names a section of the format
 * or Private and is not written exactly, and one that is not `## ` and a
 * name inside one of the four sections, which it ends. A heading of the
 * owner's inside a section of the owner's is theirs and is not listed.
 * `standIns` lists the served lines that are the word Private and no
 * heading. `bullets` lists the list items under a
 * section that do not start with `- `, and `front` each front-matter line
 * as [key, value as written]; lint reports from them.
 */
export function parse(text: string): Doc {
  const [front, body] = splitDocument(text);
  const record: Doc = {
    meta: frontMatter(front), title: null, sections: new Map(), order: [], private: [], notes: [],
    headings: [], bullets: [], standIns: [],
    front: front.filter((line) => line.includes(":")).map((line) => splitOnce(line, ":").map(strip) as [string, string]),
  };
  let section: string | null = null, item: Item | null = null, owners = false;
  const marks = outline(body);
  for (let n = 0; n < body.length; n++) {
    const raw = body[n]!, mark = marks[n] ?? null;
    if (mark && mark[0] === "title") {
      record.title = mark[1];
      continue;
    }
    if (mark && mark[0] === "under") continue;
    if (mark) {
      const inside = owners ? null : section; // the served section this heading ends, if any
      section = mark[1];
      owners = mark[0] === "owner";
      record.order.push(section);
      if (mark[0] === "owner") {
        record.private.push(section);
        const exact = EXACT.test(raw);
        if (NAMED.has(mark[2].toLowerCase()) && !(exact && mark[2].toLowerCase() === "private")) {
          record.headings.push([strip(raw), "name"]);
        } else if (inside && !exact) {
          record.headings.push([strip(raw), inside]);
        }
      } else {
        record.sections.set(section, []);
      }
      item = null;
      continue;
    }
    if (owners || !strip(raw)) continue;
    if (STAND_IN.test(raw)) record.standIns.push(strip(raw));
    if (raw.startsWith("- ") && section) {
      item = { line: strip(raw.slice(2)), sub: [] };
      record.sections.get(section)!.push(item);
    } else if (SUB_ITEM.test(raw) && item !== null) {
      item.sub.push(strip(strip(raw).slice(2)));
    } else {
      if (section && OTHER_BULLET.test(raw)) record.bullets.push([section, strip(raw)]);
      record.notes.push(strip(raw));
    }
  }
  return record;
}

// ---------------------------------------------------------------- reading items

/** A Who or History line as [text, confirmed, sources]. `(unconfirmed)` comes last, before the source tags. */
function claim(line: string): [string, boolean, Source[]] {
  const [text, sources] = splitSources(line);
  const marked = UNCONFIRMED.exec(text);
  if (marked) return [strip(text.slice(0, marked.index)), false, sources];
  return [text, true, sources];
}

/** Split `Label: text` into [label, text]. Any label is allowed. The label is null when there is none. */
function label(text: string): [string | null, string] {
  const match = LABEL.exec(text);
  return match ? [match[1]!, match[2]!] : [null, text];
}

/** A Who line: a claim, which may begin with a label (`Family: Two children.`). */
export function readWho(item: Item): Who {
  const [said, confirmed, sources] = claim(item.line);
  const [name, text] = label(said);
  return { label: name, text, confirmed, sources };
}

/** A History line. One of three kinds, told apart by how the line begins:
 *
 * a dated entry (`2026-12-03 10:00: Contract review call.`), a labeled line
 * (`Next: Send the deck.`), or a summary line (anything else).
 */
export function readEntry(item: Item): Entry {
  const [text, confirmed, sources] = claim(item.line);
  const out: Entry = { label: null, date: null, time: null, text, confirmed, sources };
  const match = DATED.exec(text);
  if (match) {
    [out.date, out.time, out.text] = [match[1]!, match[2] ?? null, match[3]!];
  } else {
    [out.label, out.text] = label(text);
  }
  return out;
}

// A change entry: a dated History entry whose text is one of five fixed sentences. The key is a person key, so
// `Set`, `Added` and `Removed` split one way only. In `Changed`, the old value ends at the first ` to `; an old value
// that holds ` to ` is written between backticks.
const KEY = `(?<key>${PERSON_KEYS.join("|")})`;
const CHANGE_FORMS: [string, RegExp][] = [
  ["changed", re("^Changed " + KEY + " from `(?<old>" + ANY + "+?)` to (?<new>" + ANY + "+)\\.$")],
  ["changed", re(String.raw`^Changed ${KEY} from (?<old>${ANY}+?) to (?<new>${ANY}+)\.$`)],
  ["set", re(String.raw`^Set ${KEY} to (?<new>${ANY}+)\.$`)],
  ["added", re(String.raw`^Added (?<new>${ANY}+) to ${KEY}\.$`)],
  ["removed", re(String.raw`^Removed (?<old>${ANY}+) from ${KEY}\.$`)],
];

/** The change a History entry records, or null when the entry is not a change entry.
 *
 * Takes what `readEntry` returns. Gives `{key, kind, old, new}`; `kind` is `changed`, `set`, `added`,
 * `removed` or `private`. A value the form does not have is null; a Private change has no key and no values.
 * The key is a person key. `old` and `new` are text, as the value of a person key is in the front matter
 * (`uid: 12345` is five characters). The entry may be marked `unconfirmed` or dated after `as_of`.
 */
export function readChange(entry: Entry | null): Change | null {
  if (!entry || !entry.date) return null;
  if (entry.text === PRIVATE_CHANGE + ".") {
    return { key: null, kind: "private", old: null, new: null };
  }
  for (const [kind, form] of CHANGE_FORMS) {
    const found = form.exec(entry.text)?.groups;
    if (found) {
      return { key: found.key!, kind, old: found.old ?? null, new: found.new ?? null };
    }
  }
  return null;
}

/** An Open line: `O1 I will: what. (due 2026-11-30, from M2)`. The parentheses are optional. */
export function readOpen(item: Item): Open | null {
  const [text, sources] = splitSources(item.line);
  const match = OPEN.exec(text);
  if (!match) return null;
  const [ident, who, what, detail] = [match[1]!, match[2]!, match[3]!, match[4] ?? ""];
  const out: Open = {
    id: ident, by: who === "I will" ? "me" : "them", text: what, state: "open",
    confirmed: true, due: null, from: null, sources, marks: [], unknown: [],
  };
  for (const part of detail.split(",").map(strip).filter(Boolean)) {
    if (OPEN_MARKS.has(part)) {
      out.marks.push(part);
    } else if (part === "unconfirmed") {
      // A program wrote the line; the owner has not said it is real.
      out.confirmed = false;
    } else if (part.startsWith("due ")) {
      out.due = strip(part.slice(4));
    } else if (part.startsWith("from ")) {
      out.from = strip(part.slice(5));
    } else {
      out.unknown.push(part);
    }
  }
  if (new Set(out.marks).size === 1) out.state = out.marks[0]!;
  return out;
}

/** A Mutual entry. With no status word on its first line the entry is agreed. */
export function readMutual(item: Item): Mutual | null {
  const match = MUTUAL.exec(item.line);
  if (!match) return null;
  const [ident, word, date, statement] = [match[1]!, match[2] ?? null, match[3]!, match[4]!];
  const out: Mutual = {
    id: ident, status: word || "agreed", date, statement: strip(statement),
    word, fields: new Map(), unknown: [],
  };
  for (const sub of item.sub) {
    if (!sub.includes(":")) {
      out.unknown.push(sub);
      continue;
    }
    const [key, value] = splitOnce(sub, ":");
    out.fields.set(strip(key).toLowerCase(), strip(value));
  }
  return out;
}

/** A `mine:` / `theirs:` value: optional words, optional quote, source tags. */
function evidence(value: string): Evidence {
  const [text, sources] = splitSources(value);
  const quote = QUOTE.exec(text);
  return { text, quote: quote ? quote[1]! : null, sources };
}

/** A short hash of an agreed statement and its date. Two people who recorded the same thing get the same code. */
export function matchCode(statement: string, date: string): string {
  const canonical = words(statement.toLowerCase()).join(" ").replace(/\.+$/u, "") + "|" + date;
  return createHash("sha256").update(canonical, "utf8").digest("hex").slice(0, 16);
}

/** Whether the record made from this document says `private: yes` (SPEC section 3).
 *
 * It does when the Private section holds a line that is not blank, or when
 * the document already says so. A mark once written stays: a wrong one costs
 * little, and a lost one hides that the record is partial.
 *
 * The Private section runs from a heading that names Private to the next
 * heading written exactly, `## ` and a name. The heading names Private in
 * any capitals, at any level, with words or punctuation after the word:
 * `### Private`, `## Private notes`, `## *Private*`. Every line in between
 * that is not blank counts, a sub-heading too (`### Family`): `outline`
 * starts a section of the owner's there, and the notes under it are still
 * private notes.
 */
function isPrivate(text: string, meta: Meta): boolean {
  if (meta.get("private") === "yes") return true;
  const body = splitDocument(text)[1], marks = outline(body);
  let inside = false;
  for (let n = 0; n < body.length; n++) {
    const line = body[n]!, mark = marks[n] ?? null;
    const named = mark !== null && mark[0] === "owner" && NAMES_PRIVATE.test(mark[2].replace(BEFORE_NAME, "").toLowerCase());
    if (named || (mark && (mark[0] === "section" || (mark[0] === "owner" && EXACT.test(line))))) {
      inside = named;
    } else if (inside && strip(line)) {
      return true;
    }
  }
  return false;
}

/** Whether a History item tries to be a private change entry and is not exactly one (SPEC section 11.1).
 *
 * It begins with the words `changed private notes` in any capitals and
 * spacing, with a date before them or none, whatever white space follows
 * the date's colon. And it is not the entry itself: it has no date, or it
 * holds something besides the sentence and one-word source labels (more
 * text, a line under it, a label of several words). Any of those may carry
 * what the private notes say, so lint reports the item and no record
 * holds it (`withoutLeaks`).
 */
function privateLeak(item: Item): boolean {
  const entry = readEntry(item);
  const said = claim(item.line)[0].replace(DATE_AND_COLON, "");
  return PRIVATE_ENTRY.test(said) && (
    !entry.date || entry.text !== PRIVATE_CHANGE + "." || item.sub.length > 0
    || entry.sources.some((source) => words(source.label).length !== 1));
}

/** Drop from a parsed document every History item `privateLeak` finds. A section left empty goes too. */
function withoutLeaks(record: Doc): Doc {
  const history = record.sections.get("History");
  if (history && history.length) {
    const kept = history.filter((item) => !privateLeak(item));
    if (kept.length) record.sections.set("History", kept);
    else record.sections.delete("History");
  }
  return record;
}

/** What a record holds that a 0.1 record may not (SPEC section 3). An empty list when there is nothing.
 *
 * `meta` is the record's front matter, and `hasPrivate` whether it holds
 * `private`. The things are `since`, `pinned`, `private` and a labeled
 * item in `emails`, `phones` or `handles`.
 */
function newIn02(meta: Meta, hasPrivate: boolean): string[] {
  const found = ["since", "pinned"].filter((key) => meta.has(key)).map((key) => "`" + key + "`");
  if (hasPrivate) found.push("`private`");
  if (LABELED_KEYS.some((key) => listOf(meta.get(key)).some((item) => splitLabel(item)[1]))) {
    found.push("a labeled list item");
  }
  return found;
}

/** The items of a list key. A list key always reads as a list (`frontMatter`); a key that is not there has none. */
function listOf(value: MetaValue | undefined): string[] {
  return Array.isArray(value) ? value : [];
}

/** The version a record says, given the version of the document it was made from (SPEC section 3).
 *
 * A record that holds something a 0.1 record may not (`newIn02`) says
 * 0.2. Any other record keeps the document's version.
 */
function recordVersion(version: MetaValue | null, meta: Meta, hasPrivate: boolean): MetaValue | null {
  return newIn02(meta, hasPrivate).length && str(version) === "0.1" ? "0.2" : version;
}

/** Whether `identity` says a known person. A list there stops the reader, as it stops whom.py: Python
 * cannot look a list up in a set. */
function known(identity: MetaValue | null): boolean {
  if (Array.isArray(identity)) throw new TypeError("`identity` is a list: unhashable type: 'list'");
  return typeof identity === "string" && KNOWN.has(identity);
}

// ---------------------------------------------------------------- JSON view

/** The JSON view of a record. Holds everything the format defines, and nothing private.
 *
 * `JSON.stringify` writes the value this returns. The command line writes it with `dumps`, which also keeps
 * the keys of each map of labels in the order whom.py has them.
 */
export function toJson(text: string): Record<string, unknown> {
  const record = withoutLeaks(parse(text)); // the view of a file is the view of the record made from it
  const { meta, sections } = record;
  const get = (key: string): MetaValue | null => meta.get(key) ?? null;
  const hasPrivate = isPrivate(text, meta);
  const person: Record<string, unknown> = {};
  for (const key of PERSON_KEYS) {
    if (meta.has(key)) person[key] = meta.get(key);
  }
  const out: Record<string, unknown> = {
    whom: str(recordVersion(get("whom"), meta, hasPrivate)),
    owner: get("owner"),
    as_of: get("as_of"),
    identity: get("identity"),
    quotes: get("quotes"),
    person,
  };
  // The values without their labels, so a consumer that matches an address still finds it. The labels go apart,
  // one map for each list: an address may be an email with one label and a handle with another.
  const labels = new Dict<Dict<string>>();
  for (const key of LABELED_KEYS.filter((k) => meta.has(k))) {
    const pairs = listOf(meta.get(key)).map(splitLabel);
    person[key] = pairs.map(([value]) => value);
    if (pairs.some(([, name]) => name)) {
      labels.set(key, new Dict(pairs.filter(([, name]) => name) as [string, string][]));
    }
  }
  if (labels.size) person.labels = labels;
  for (const key of ["since", "fresh_until", "query", "candidates", "max_chars", "omitted", "purpose", "pinned"]) {
    if (meta.has(key)) out[key] = meta.get(key);
  }
  if (hasPrivate) out.private = true;
  if (!known(get("identity"))) return out;
  out.who = (sections.get("Who") ?? []).map(readWho);
  out.history = (sections.get("History") ?? []).map((item) => {
    const entry = readEntry(item);
    const change = readChange(entry);
    if (change) entry.change = change;
    return entry;
  });
  out.open = (sections.get("Open") ?? []).map(readOpen).filter((entry) => entry !== null).map((entry) => {
    const { marks, unknown, ...rest } = entry;
    return rest;
  });
  out.mutual = (sections.get("Mutual") ?? []).map(readMutual).filter((entry) => entry !== null).map((entry) => {
    const { fields, word, unknown, ...rest } = entry;
    const done = fields.get("done");
    return {
      ...rest,
      why: fields.get("why") ?? null,
      instead_of: (fields.get("instead of") ?? "").split(";").filter(strip).map((part) => strip(part).replace(/\.+$/u, "")),
      mine: fields.has("mine") ? evidence(fields.get("mine")!) : null,
      theirs: fields.has("theirs") ? evidence(fields.get("theirs")!) : null,
      done: done === undefined ? null : { text: splitSources(done)[0], sources: splitSources(done)[1] },
      supersedes: fields.get("supersedes") ?? null,
      superseded_by: fields.get("superseded by") ?? null,
      match: fields.get("match") || matchCode(rest.statement, rest.date),
    };
  });
  return out;
}

// ---------------------------------------------------------------- command line

/** The text of a file, read as whom.py reads it: UTF-8 or an error, a byte-order mark kept for `splitDocument`
 * to take off, and every line ending (CRLF, or a lone CR) made a line feed. */
function slurp(path: string | undefined): string {
  if (path === undefined) throw new WhomError("no file named");
  return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(readFileSync(path)).replace(/\r\n?/gu, "\n");
}

/** Run one command. `argv` is the program's name and then its arguments. Returns the exit code. */
export function main(argv: string[]): number {
  const command = argv[1], args = argv.slice(2);
  if (command === undefined || !COMMANDS.includes(command)) {
    process.stderr.write(USAGE + "\n");
    return 2;
  }
  if (command === "match") {
    if (args.length !== 2) {
      process.stderr.write('usage: whom.ts match "STATEMENT" DATE\n');
      return 2;
    }
    process.stdout.write(matchCode(args[0]!, args[1]!) + "\n");
    return 0;
  }
  if (command === "json") {
    process.stdout.write(dumps(toJson(slurp(args[0]))) + "\n");
    return 0;
  }
  // Exit code 2, as for a command that is not known: whom.py exits 1 for a document it refuses, and a
  // command this reader lacks must never pass for that.
  process.stderr.write(command === "merge"
    ? "whom.ts merge: this reader does not refresh files; whom.py does\n"
    : `whom.ts ${command}: not in this reader yet\n`);
  return 2;
}

/** Whether this module is the program that was run, and not one that another module imports. */
function isMain(): boolean {
  if (import.meta.main !== undefined) return import.meta.main;
  try {
    return process.argv[1] !== undefined && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href;
  } catch {
    return false;
  }
}

if (isMain()) {
  try {
    process.exitCode = main(process.argv.slice(1));
  } catch (problem) {
    // whom.py stops here with a traceback and exit code 1, and prints nothing on standard output.
    process.stderr.write(`whom.ts ${process.argv[2]}: ${problem instanceof Error ? problem.message : String(problem)}\n`);
    process.exitCode = 1;
  }
}

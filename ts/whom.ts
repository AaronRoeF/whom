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

    node whom.ts lint [--file] FILE...     check records against the spec; with --file, check whole files
    node whom.ts json FILE                 print the JSON view of a record
    node whom.ts serve FILE                print the record a program may be handed: no private notes
    node whom.ts trim FILE --max-chars N   print the record cut to fit N characters
    node whom.ts match "STATEMENT" DATE    print a Mutual entry's match code

Not in this reader: merge. Refreshing a file stays with whom.py.

A file is the whole file its owner keeps, Private section included. A record
is what a program is handed: the four sections and nothing private.`;

const COMMANDS = ["lint", "json", "serve", "trim", "merge", "match"];
const VERSIONS = ["0.1", "0.2"]; // the versions a reader accepts, compared as text: 0.1 and 0.10 differ
const SECTIONS = ["Who", "History", "Open", "Mutual"];
const IDENTITY = new Set(["ambiguous", "confirmed", "probable", "unknown"]); // sorted, as lint lists them
const KNOWN = new Set(["confirmed", "probable"]); // the identities that mean a known person
const QUOTES = new Set(["no", "yes"]);
const OPEN_MARKS = new Set(["done", "dropped"]);
const MUTUAL_WORDS = new Set(["done", "proposed", "superseded"]); // an entry with none of these words is agreed; sorted, as lint lists them
const MUTUAL_KEYS = new Set(["why", "instead of", "mine", "theirs", "done", "supersedes", "superseded by", "match"]);
const LIST_KEYS = new Set(["emails", "phones", "handles", "candidates", "omitted", "pinned"]);
// Front-matter keys the format defines. Any other key in a file is the owner's own.
const DEFINED_KEYS = ["whom", "owner", "as_of", "since", "fresh_until", "identity", "quotes", "name", "emails", "phones",
  "handles", "org", "title", "uid", "query", "candidates", "max_chars", "omitted", "purpose", "pinned", "private"];
// The person keys: the ones that describe the person. One a file holds is the owner's.
const PERSON_KEYS = ["name", "emails", "phones", "handles", "org", "title", "uid"];
const LABELED_KEYS = ["emails", "phones", "handles"]; // the list keys whose items may carry a label
const PRIVATE_CHANGE = "Changed private notes"; // a change to the Private section is logged as these words and a period
// The keys the smallest record keeps (SPEC section 10, step 16).
const HEADER_FLOOR = ["whom", "owner", "as_of", "identity", "quotes", "name", "query", "candidates", "private", "max_chars", "omitted"];
// The keys that open the front matter, in the order the format lists them. `private` is written after `quotes`.
const HEADER_KEYS = ["whom", "owner", "as_of", "since", "fresh_until", "identity", "quotes"];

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

/** Python's `text.split(sep, 1)[0]`: the text before the first `sep`, or all of it when there is none. */
function before(text: string, sep: string): string {
  const at = text.indexOf(sep);
  return at < 0 ? text : text.slice(0, at);
}

/** Python's `len()` of a string: the number of code points, where `length` counts UTF-16 units. */
function size(text: string): number {
  let count = 0;
  for (const _ of text) count++;
  return count;
}

/** Python's `text[:count]`: the first `count` code points. */
function clip(text: string, count: number): string {
  return [...text].slice(0, count).join("");
}

/** How two strings are ordered in Python, by code point: below zero when `a < b`, zero when they are the same,
 * above zero when `a > b`. JavaScript's `<` compares UTF-16 units, which puts a character outside the first
 * plane before U+E000 to U+FFFF. */
function order(a: string, b: string): number {
  const left = [...a], right = [...b];
  for (let i = 0; i < left.length && i < right.length; i++) {
    const apart = left[i]!.codePointAt(0)! - right[i]!.codePointAt(0)!;
    if (apart) return apart;
  }
  return left.length - right.length;
}

/** Whether a front-matter value is true in a Python `if`: not None, not empty, not zero and not False. */
function truthy(value: MetaValue | null): boolean {
  if (value === null) return false;
  return Array.isArray(value) ? value.length > 0 : Boolean(value);
}

/** Python's `value in a_set`, for a set of text. A list there stops the reader, as it stops whom.py: Python
 * cannot look a list up in a set. */
function member(value: MetaValue | null, among: Set<string>): boolean {
  if (Array.isArray(value)) throw new TypeError("unhashable type: 'list'");
  return typeof value === "string" && among.has(value);
}

/** Python's `str.capitalize()`, as far as lint asks: whether the result is the name of a section. The first
 * character is made a capital and the rest lower case. (Python takes the title-case form of the first
 * character, which is another character only for a few letters that are no part of a section's name.) */
function capitalize(text: string): string {
  const first = clip(text, 1);
  return first.toUpperCase() + text.slice(first.length).toLowerCase(); // `length` is where the second character starts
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
    // This rests on Unicode keeping each script's ten digits together, as every version up to 17 does.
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
const DATE_PARTS = re(`^(${D}{4})-(${D}{2})-(${D}{2})$`);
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
// Python's `str.isdigit()`: the decimal digits, and the characters Unicode gives the numeric type Digit, such
// as a superscript two. `int()` reads only the first kind. JavaScript has no name for the second, so they are
// listed, from Unicode 17.
const OTHER_DIGITS = String.raw`\u00b2\u00b3\u00b9\u1369-\u1371\u19da\u2070\u2074-\u2079\u2080-\u2089\u2460-\u2468\u2474-\u247c`
  + String.raw`\u2488-\u2490\u24ea\u24f5-\u24fd\u24ff\u2776-\u277e\u2780-\u2788\u278a-\u2792`
  + String.raw`\u{10a40}-\u{10a43}\u{10e60}-\u{10e68}\u{11052}-\u{1105a}\u{1f100}-\u{1f10a}`;
const IS_DIGIT = re(`^[${D}${OTHER_DIGITS}]+$`);
const OPENS_LIST = re(String.raw`^[\["']`); // how a list value, or a quoted one, begins
const NEEDS_QUOTES = re(String.raw`[,:\[\]]`); // a text value that holds one of these is written between quotation marks
const ITEM_NEEDS_QUOTES = re(String.raw`[,<>\[\]:]|^[+@"']`);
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
function recordVersion<V extends MetaValue | null>(version: V, meta: Meta, hasPrivate: boolean): V | string {
  return newIn02(meta, hasPrivate).length && str(version) === "0.1" ? "0.2" : version;
}

/** True when the body holds quoted text: a straight or a curly double quotation mark. */
function quoted(body: string): boolean {
  return [...QUOTE_MARKS].some((mark) => body.includes(mark));
}

/** Everything after the front matter, as one string. */
function bodyOf(text: string): string {
  try {
    return splitDocument(text)[1].join("\n");
  } catch (error) {
    if (error instanceof WhomError) return "";
    throw error;
  }
}

/** The front matter with `private: yes` in its one place: the line after `quotes` (SPEC section 3).
 *
 * A fixed place makes a record cut twice the same as one cut once. With no
 * `quotes`, it follows the last of the keys that open the front matter.
 */
function placePrivate(meta: Meta): Meta {
  const rest = [...meta].filter(([key]) => key !== "private");
  const keys = rest.map(([key]) => key);
  const at = keys.includes("quotes")
    ? keys.indexOf("quotes") + 1
    : Math.max(0, ...HEADER_KEYS.filter((key) => keys.includes(key)).map((key) => keys.indexOf(key) + 1));
  return new Map([...rest.slice(0, at), ["private", "yes"], ...rest.slice(at)]);
}

/** The front-matter keys that are `pinned` in other capitals. One pins nothing, though its owner meant it to. */
function mistypedPin(meta: Meta): string[] {
  return [...meta.keys()].filter((key) => key !== "pinned" && key.toLowerCase() === "pinned");
}

/** True for a day of the calendar written YYYY-MM-DD. `2026-13-45` has the shape and is no day. */
function isDate(value: MetaValue | null): boolean {
  const found = DATE_PARTS.exec(str(value));
  if (!found) return false;
  const [year, month, day] = [Number(toInt(found[1]!)), Number(toInt(found[2]!)), Number(toInt(found[3]!))];
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  // Python's calendar starts with the year 1.
  return year >= 1 && month >= 1 && month <= 12 && day >= 1 && day <= days[month - 1]!;
}

// ---------------------------------------------------------------- lint

/** Return a list of problems. An empty list means the text conforms.
 *
 * A record is what a program is handed: the four sections and the defined
 * keys only. A file (`file` true) is the whole file its owner keeps, and
 * may also hold a Private section and anything else of the owner's.
 */
export function lint(text: string, file = false): string[] {
  let record: Doc;
  try {
    record = parse(text);
  } catch (error) {
    if (error instanceof WhomError) return [error.message];
    throw error;
  }
  const { meta } = record, problems: string[] = [];
  const say = (problem: string): void => {
    problems.push(problem);
  };
  const get = (key: string): MetaValue | null => meta.get(key) ?? null;

  if (!VERSIONS.includes(str(get("whom")))) {
    say(`front matter: \`whom\` must be ${VERSIONS.join(" or ")}`);
  }
  for (const key of ["owner", "as_of", "identity", "quotes"]) {
    if (!meta.has(key) || meta.get(key) === "") {
      say(`front matter: \`${key}\` is required`);
    }
  }
  for (const key of ["as_of", "since", "fresh_until"]) {
    if (truthy(get(key)) && !isDate(get(key))) {
      say(`front matter: \`${key}\` must be a date, YYYY-MM-DD`);
    }
  }
  if (isDate(get("since")) && isDate(get("as_of")) && order(str(get("since")), str(get("as_of"))) > 0) {
    say("front matter: `since` is later than `as_of`; the values are known from a date on or before it");
  }
  for (const key of mistypedPin(meta)) {
    say(`front matter: \`${key}\` is not \`pinned\`; the key is written in lower case, and this one pins nothing`);
  }
  const written = record.front.map(([key]) => key);
  for (const key of new Set(written)) { // a set in JavaScript keeps the order the keys were first written in
    const times = written.filter((one) => one === key).length;
    if (times > 1) {
      say(`front matter: \`${key}\` is there ${times} times; a key is written once`);
    }
  }
  for (const [key, value] of record.front) {
    if (LIST_KEYS.has(key) && value.startsWith("[") && !value.endsWith("]")) {
      say(`front matter: \`${key}\` opens a list with \`[\` and does not close it with \`]\``);
    } else if (LIST_KEYS.has(key) && value.includes(",") && !OPENS_LIST.test(value)) {
      say(`front matter: \`${key}\` holds a comma and no brackets; a list is written \`[a, b]\``);
    }
  }
  if (truthy(get("identity")) && !member(get("identity"), IDENTITY)) {
    say(`front matter: \`identity\` must be one of ${[...IDENTITY].join(", ")}`);
  }
  if ((meta.get("quotes") ?? "") !== "" && !member(get("quotes"), QUOTES)) {
    say("front matter: `quotes` must be no or yes");
  }
  if (meta.has("private") && meta.get("private") !== "yes") {
    say("front matter: `private` must be yes, or left out");
  }
  for (const key of listOf(meta.get("pinned"))) {
    if (!PERSON_KEYS.includes(strip(key).toLowerCase())) { // in any capitals, as a refresh reads a pin
      say(`front matter: \`pinned\` lists \`${key}\`, which is not a person key (${PERSON_KEYS.join(", ")})`);
    }
  }
  if (!record.title) {
    say("the body must start with a `# ` title");
  }
  for (const [line, why] of record.headings) {
    if (why === "name") {
      say(`the heading \`${words(line).join(" ")}\` names a section and is not written exactly, as \`## Name\`. What is under it is kept `
        + "out of every record; write `## Private` for private notes");
    } else {
      say(`the heading \`${words(line).join(" ")}\` ends the ${why} section: what follows it is not served. Only \`## \` and a name starts `
        + "a section");
    }
  }
  for (const line of record.standIns) {
    say(`the line \`${line}\` is not a heading, so what follows it is served. Private notes go under \`## Private\``);
  }
  for (const [section, line] of record.bullets) {
    say(`${section}: a list item starts with \`- \`; \`${clip(line, 20)}\` starts another way and is not read`);
  }

  if (member(get("identity"), KNOWN)) {
    if (!truthy(get("name"))) {
      say("front matter: a known person needs `name`");
    }
  } else if (member(get("identity"), IDENTITY)) {
    if (meta.get("identity") === "ambiguous" && listOf(meta.get("candidates")).length < 2) {
      say("front matter: an ambiguous answer lists at least two `candidates`");
    }
    if (record.sections.size) {
      say("a record for an unknown or ambiguous person has no sections");
    }
  }

  if (!file && member(get("identity"), KNOWN) && record.notes.length) {
    say("a record for a known person holds no text outside its sections");
  }
  if (!file) {
    for (const name of record.private) {
      say(`\`## ${name}\` is not one of ${SECTIONS.join(", ")}. Private sections belong in the file and are removed before a record `
        + "is handed to a program (`whom.py serve`)");
    }
    for (const key of meta.keys()) {
      if (!DEFINED_KEYS.includes(key)) {
        say(`front matter: \`${key}\` is not a key the format defines. The owner's own keys stay in the file`);
      }
    }
    const newer = newIn02(meta, meta.has("private"));
    if (str(get("whom")) === "0.1" && newer.length) {
      say(`front matter: a 0.1 record may not hold ${newer.join(", ")}; a record that does says \`whom: 0.2\``);
    }
  }
  const seen = record.order.filter((name) => SECTIONS.includes(name));
  const sorted = [...seen].sort((a, b) => SECTIONS.indexOf(a) - SECTIONS.indexOf(b));
  if (seen.some((name, n) => name !== sorted[n]) || seen.length !== new Set(seen).size) {
    say(`the sections ${SECTIONS.join(", ")} must appear at most once each and in that order`);
  }
  for (const name of listOf(meta.get("omitted"))) {
    if (!SECTIONS.includes(capitalize(name))) {
      say(`front matter: \`omitted\` names an unknown section \`${name}\``);
    } else if (record.sections.has(capitalize(name))) {
      say(`front matter: \`omitted\` lists \`${name}\`, but that section is present`);
    }
  }

  const needSources = (where: string, sources: Source[]): void => {
    if (!sources.length) {
      say(`${where}: every claim ends with a source and a date, like [mail 2026-11-17]`);
    }
  };

  for (const section of ["Who", "History"]) {
    (record.sections.get(section) ?? []).forEach((item, n) => {
      needSources(`${section} line ${n + 1}`, claim(item.line)[2]);
    });
  }
  (record.sections.get("History") ?? []).forEach((item, n) => {
    const entry = readEntry(item);
    // A change to the Private section is logged as that sentence alone: nothing of the notes goes with it.
    if (privateLeak(item)) {
      say(`History line ${n + 1}: an entry for a change to the private notes reads \`${PRIVATE_CHANGE}.\`, has one-word source `
        + "labels and holds nothing else");
    }
    if (readChange(entry) && truthy(get("as_of")) && order(entry.date!, str(get("as_of"))) > 0) {
      say(`History line ${n + 1}: a change entry is dated after \`as_of\`; a change is logged once it is made`);
    }
  });

  const openIds = new Set<string>(), mutualIds = new Set<string>();
  const opens = (record.sections.get("Open") ?? []).map(readOpen);
  const mutual = (record.sections.get("Mutual") ?? []).map(readMutual);
  opens.forEach((entry, n) => {
    if (entry === null) {
      say(`Open line ${n + 1}: expected \`O1 I will: what. (due 2026-11-30, from M1) [source date]\``);
      return;
    }
    if (openIds.has(entry.id)) {
      say(`Open: ${entry.id} is used twice`);
    }
    openIds.add(entry.id);
    if (new Set(entry.marks).size > 1) {
      say(`Open ${entry.id}: a line is marked \`done\` or \`dropped\`, not both`);
    }
    if (entry.due && !isDate(entry.due)) {
      say(`Open ${entry.id}: \`due\` must be a date`);
    }
    if (entry.unknown.length) {
      say(`Open ${entry.id}: did not understand \`${entry.unknown.join("`, `")}\`. The parentheses hold \`due DATE\`, \`from M1\`, \`done\`, \`dropped\` `
        + "or `unconfirmed`");
    }
    needSources(`Open ${entry.id}`, entry.sources);
  });

  mutual.forEach((entry, n) => {
    if (entry === null) {
      say(`Mutual line ${n + 1}: expected \`M1 2026-11-17: the statement both people made.\``);
      return;
    }
    const { id: ident, fields, status } = entry;
    if (mutualIds.has(ident)) {
      say(`Mutual: ${ident} is used twice`);
    }
    mutualIds.add(ident);
    if (entry.word && !MUTUAL_WORDS.has(entry.word)) {
      say(`Mutual ${ident}: \`${entry.word}\` is not a status word. The words are ${[...MUTUAL_WORDS].join(", ")}; an agreed entry has none`);
    }
    for (const key of fields.keys()) {
      if (!MUTUAL_KEYS.has(key)) {
        say(`Mutual ${ident}: unknown line \`${key}:\``);
      }
    }
    for (const line of entry.unknown) {
      say(`Mutual ${ident}: did not understand \`${line}\``);
    }
    const sides = ["mine", "theirs"].filter((side) => fields.has(side));
    for (const side of sides) {
      needSources(`Mutual ${ident} \`${side}\``, evidence(fields.get(side)!).sources);
    }
    // Agreement is never inferred from one side.
    if (["agreed", "done", "superseded"].includes(status) && sides.length < 2) {
      const what = status === "agreed" ? "an entry with no status word" : "`" + status + "`";
      say(`Mutual ${ident}: ${what} needs evidence from both people (\`mine:\` and \`theirs:\`); with one it is \`proposed\``);
    }
    if (status === "proposed" && !sides.length) {
      say(`Mutual ${ident}: a proposed entry needs \`mine:\` or \`theirs:\``);
    }
    if (status === "superseded" && !fields.has("superseded by")) {
      say(`Mutual ${ident}: a superseded entry names its successor with \`superseded by:\``);
    }
    if (status === "done" && !splitSources(fields.get("done") ?? "")[1].length) {
      say(`Mutual ${ident}: a \`done\` entry says what happened on a \`done:\` line, with a source`);
    }
    if (status !== "done" && fields.has("done")) {
      say(`Mutual ${ident}: a \`done:\` line belongs on an entry marked \`done\``);
    }
    if (fields.has("match") && fields.get("match") !== matchCode(entry.statement, entry.date)) {
      say(`Mutual ${ident}: \`match\` is not the code for this statement and date`);
    }
  });

  const omitted = new Set(listOf(meta.get("omitted")).map((name) => name.toLowerCase()));
  const trimmed = truthy(get("max_chars"));
  for (const entry of mutual) {
    if (!entry) continue;
    for (const key of ["supersedes", "superseded by"]) {
      const target = entry.fields.get(key);
      if (target && !mutualIds.has(target) && !trimmed) {
        say(`Mutual ${entry.id}: \`${key}: ${target}\` points at a Mutual entry that is not here`);
      }
    }
  }
  for (const entry of opens) {
    if (!entry) continue;
    if (entry.from && !mutualIds.has(entry.from) && !omitted.has("mutual") && !trimmed) {
      say(`Open ${entry.id}: \`from ${entry.from}\` points at a Mutual entry that is not here`);
    }
  }

  // In a file, the rule about quotes covers the record a program would be handed, not the private notes.
  const handed = file && (record.private.length || record.notes.length) ? serve(text) : text;
  if (meta.get("quotes") === "no" && quoted(bodyOf(handed))) {
    say("`quotes` is no, but there is quoted text; set `quotes: yes` or remove the quotes");
  }
  // A header with every section left out is the floor: it may exceed a size limit too small to hold it.
  // In Python a truth value is a whole number too: `max_chars: true` is a limit of 1.
  const stated = meta.get("max_chars");
  const limit = typeof stated === "boolean" ? Number(stated) : stated;
  if ((typeof limit === "number" || typeof limit === "bigint") && size(text) > limit && record.sections.size) {
    say(`the record is ${size(text)} characters, over its stated max_chars of ${limit}`);
  }
  return problems;
}

// ---------------------------------------------------------------- JSON view

/** The JSON view of a record. Holds everything the format defines, and nothing private.
 *
 * The command line writes the value this returns with `dumps`, as whom.py writes it. `JSON.stringify` writes
 * it too, with two things to know. A map of labels (`person.labels.emails`) is a `Dict`, a `Map` that keeps
 * the keys in the order whom.py has them: `JSON.stringify` writes it as an object, and code reads a label
 * with `.get(value)`, not with brackets. A whole number past 2^53 (`max_chars: 9007199254740993`) is a
 * `bigint`, which `JSON.stringify` refuses with a TypeError; `dumps` writes it in full.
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
  if (!member(get("identity"), KNOWN)) return out;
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

// ---------------------------------------------------------------- writing

/** A list item as it is written (SPEC section 3): between quotation marks when it needs them.
 *
 * The mark is `"`, or `'` for an item that holds a `"` and no `'`, so the
 * item reads back whole. One that holds both marks and a comma has no
 * way to be written as one item: WhomError, and not a list that reads back
 * split in two.
 */
function listItem(item: string): string {
  if (!ITEM_NEEDS_QUOTES.test(item)) return item;
  if (item.includes('"') && item.includes("'") && item.includes(",")) {
    throw new WhomError(`a list item that holds both quotation marks and a comma cannot be written: ${item}`);
  }
  const mark = item.includes('"') && !item.includes("'") ? "'" : '"';
  return mark + item + mark;
}

function metaLine(key: string, value: MetaValue): string {
  let written: string;
  if (typeof value === "boolean") {
    written = value ? "true" : "false";
  } else if (Array.isArray(value)) {
    written = "[" + value.map(listItem).join(", ") + "]";
  } else if (typeof value === "string" && (scalar(value) !== value || NEEDS_QUOTES.test(value))) {
    // Quoted: a string that would read back as something else (digits, true, a quoted string),
    // and one that holds a comma, a colon or a bracket (SPEC section 3).
    written = `"${value}"`;
  } else {
    written = String(value);
  }
  return `${key}: ${written}`;
}

/** Write a parsed document (what `parse` returns) as WHOM.md text: the four sections only, in order. */
export function render(record: Doc): string {
  // A document with no title is written `# None`, as whom.py writes it.
  const lines = ["---", ...[...record.meta].map(([key, value]) => metaLine(key, value)), "---", "", `# ${record.title ?? "None"}`];
  for (const note of record.notes) {
    lines.push("", note);
  }
  for (const name of SECTIONS) {
    const items = record.sections.get(name);
    if (!items || !items.length) continue;
    lines.push("", `## ${name}`);
    for (const item of items) {
      lines.push("- " + item.line, ...item.sub.map((sub) => "  - " + sub));
    }
  }
  return lines.join("\n") + "\n";
}

/** The record made from a file: what may be handed to a program.
 *
 * It holds the four sections and the defined keys. The owner's private
 * sections, their own front-matter keys, and any loose text outside list
 * items are left behind. When the Private section holds anything, or the
 * text already says `private: yes`, the record says `private: yes`, so a
 * consumer knows it is partial. A History entry that tries to log a change to
 * the private notes and holds more than the bare sentence is left behind too
 * (`privateLeak`): the file keeps it and lint reports it there. It keeps
 * the document's version, unless it holds something a 0.1 record may not;
 * then it says 0.2 (`recordVersion`).
 */
export function serve(text: string): string {
  const record = withoutLeaks(parse(text));
  const hasPrivate = isPrivate(text, record.meta);
  record.meta = new Map([...record.meta].filter(([key]) => DEFINED_KEYS.includes(key)));
  record.meta.delete("private"); // written only as `yes`, and in one place
  if (hasPrivate) {
    record.meta = placePrivate(record.meta);
  }
  if (record.meta.has("whom")) {
    record.meta.set("whom", recordVersion(record.meta.get("whom")!, record.meta, hasPrivate));
  }
  if (member(record.meta.get("identity") ?? null, KNOWN)) {
    record.notes = [];
  }
  return render(record);
}

// ---------------------------------------------------------------- size limit

/** Cut a record to at most `maxChars` characters, least important first.
 *
 * The order is fixed by the spec so two producers trim the same way. Whatever
 * is dropped whole is named in `omitted`, so a reader can tell "left out"
 * from "nothing known". Private content is removed first: trimming is for
 * records about to be handed to a program. The record keeps the version of
 * the text it was cut from, unless what is left needs 0.2 (`recordVersion`).
 * A character is a code point (SPEC section 10).
 */
export function trim(text: string, maxChars: number | bigint): string {
  const version = parse(text).meta.get("whom"); // serve may have raised it; the floor can drop the reason why
  const record = parse(serve(text));
  const { meta, sections } = record;
  meta.set("max_chars", maxChars);
  const omitted = [...listOf(meta.get("omitted"))];
  const hadQuotes = quoted(bodyOf(render(record)));
  const asOf = truthy(meta.get("as_of") ?? null) ? str(meta.get("as_of")!) : "";

  const fits = (): boolean => {
    if (omitted.length) {
      meta.set("omitted", omitted);
    }
    if (hadQuotes && !quoted(bodyOf(render(record)))) {
      meta.set("quotes", "no"); // trimming removed the last quoted text
    }
    return size(render(record)) <= maxChars;
  };

  const dropSection = (name: string): void => {
    if (sections.delete(name) && !omitted.includes(name.toLowerCase())) {
      omitted.push(name.toLowerCase());
    }
  };

  const keep = <T>(name: string, predicate: (read: T) => boolean, reader: (item: Item) => T): void => {
    const items = sections.get(name);
    if (items) {
      sections.set(name, items.filter((item) => predicate(reader(item))));
      if (!sections.get(name)!.length) dropSection(name);
    }
  };

  // A dated History entry later than the record's own date: on the calendar, not in the log.
  const scheduled = (entry: Entry): boolean => Boolean(entry.date) && order(entry.date!, asOf) > 0;

  const dropLog = (): void => {
    // One log entry at a time until the record fits or the log is gone: the change entries, oldest first,
    // then the interaction entries, oldest first. Oldest is by date; of two on one date, the lower in the
    // file is the older. A clock time never orders entries.
    while (!fits()) {
      const history = sections.get("History") ?? [];
      let first = -1, firstIsChange = false, firstDate = "";
      for (let n = 0; n < history.length; n++) {
        const entry = readEntry(history[n]!);
        if (!entry.date || scheduled(entry)) continue;
        const isChange = readChange(entry) !== null;
        // Goes before the one found so far: a change entry before any other, then the older date, then the lower line.
        if (first < 0 || (isChange !== firstIsChange ? isChange : order(entry.date, firstDate) <= 0)) {
          [first, firstIsChange, firstDate] = [n, isChange, entry.date];
        }
      }
      if (first < 0) return;
      history.splice(first, 1);
      if (!history.length) dropSection("History");
    }
  };

  const stripSub = (keys: string[]): void => {
    for (const item of sections.get("Mutual") ?? []) {
      item.sub = item.sub.filter((sub) => !keys.includes(strip(before(sub, ":")).toLowerCase()));
    }
  };

  const unquote = (): void => {
    // Keep the pointer to the evidence, drop the words.
    for (const item of sections.get("Mutual") ?? []) {
      item.sub = item.sub.map((sub) => {
        const key = strip(before(sub, ":")).toLowerCase();
        if (sub.includes(":") && (key === "mine" || key === "theirs")) {
          const sources = splitSources(splitOnce(sub, ":")[1])[1];
          return `${key}: ${sources.map((source) => `[${source.label} ${source.date}]`).join(" ")}`;
        }
        return sub;
      });
    }
  };

  const shrinkHeader = (): void => {
    // The floor: who the record is about and that everything else was left out.
    for (const key of [...meta.keys()]) {
      if (!HEADER_FLOOR.includes(key)) meta.delete(key);
    }
  };

  const steps: (() => void)[] = [
    dropLog,
    () => keep("History", (entry) => entry.label === "Next" || scheduled(entry), readEntry),
    () => keep("Open", (entry) => entry === null || entry.state === "open", readOpen),
    () => keep("Mutual", (entry) => entry === null || entry.status !== "superseded", readMutual),
    () => keep("Mutual", (entry) => entry === null || entry.status !== "done", readMutual),
    () => stripSub(["instead of"]),
    () => stripSub(["why", "match"]),
    () => {
      if (sections.has("Who")) sections.set("Who", sections.get("Who")!.slice(0, 1));
    },
    unquote,
    () => keep("Mutual", (entry) => entry === null || entry.status !== "proposed", readMutual),
    () => keep("Open", (entry) => entry === null || entry.confirmed, readOpen),
    () => dropSection("Who"),
    () => dropSection("History"),
    () => dropSection("Mutual"),
    () => dropSection("Open"),
    shrinkHeader,
  ];
  if (!fits()) {
    for (const step of steps) {
      step();
      if (fits()) break;
    }
  }
  if (meta.has("whom") && version !== undefined) { // the record holds `whom` only when the text does
    meta.set("whom", recordVersion(version, meta, meta.get("private") === "yes"));
  }
  return render(record);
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
  if (command === "lint") {
    const wholeFile = args.includes("--file");
    const paths = args.filter((arg) => arg !== "--file");
    let failed = false;
    for (const path of paths) {
      const problems = lint(slurp(path), wholeFile);
      process.stdout.write(`${path}: ${problems.length ? `${problems.length} problem(s)` : "ok"}\n`);
      for (const problem of problems) {
        process.stdout.write("  - " + problem + "\n");
      }
      failed = failed || problems.length > 0;
    }
    return failed || !paths.length ? 1 : 0;
  }
  if (command === "json") {
    process.stdout.write(dumps(toJson(slurp(args[0]))) + "\n");
    return 0;
  }
  if (command === "serve") {
    process.stdout.write(serve(slurp(args[0])));
    return 0;
  }
  if (command === "trim") {
    if (args.length !== 3 || args[1] !== "--max-chars" || !IS_DIGIT.test(args[2]!)) {
      process.stderr.write("usage: whom.ts trim FILE --max-chars N\n");
      return 2;
    }
    const text = slurp(args[0]);
    // What `str.isdigit` passes and `int()` does not read (a superscript two) stops whom.py here, with exit code 1.
    if (!WHOLE_NUMBER.test(args[2]!)) throw new RangeError(`not a whole number: ${args[2]}`);
    process.stdout.write(trim(text, toInt(args[2]!)));
    return 0;
  }
  // Exit code 2, as for a command that is not known: whom.py exits 1 for a merge it refuses, and a
  // command this reader lacks must never pass for that.
  process.stderr.write("whom.ts merge: this reader does not refresh files; whom.py does\n");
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

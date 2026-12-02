# whom.ts: a second reader for WHOM.md

`whom.ts` is a reader for WHOM.md 0.2 written in TypeScript. It is here to show
that `SPEC.md` can be implemented twice: it follows `whom.py`, the reference
reader, function for function, and the conformance kit checks that the two give
the same output. Where they disagree, `whom.py` and `SPEC.md` are right.

The reader is one file, `whom.ts`, and it needs no package to run. Node 24 or
later runs it as it is, without a build step, because the file uses only
TypeScript syntax that Node can strip. The other files here are for checking
its types: `node.d.ts`, `tsconfig.json` and the two package files.

## What it does

```
node ts/whom.ts lint [--file] FILE...     check records against the spec; with --file, check whole files
node ts/whom.ts json FILE                 print the JSON view of a record
node ts/whom.ts serve FILE                print the record a program may be handed: no private notes
node ts/whom.ts trim FILE --max-chars N   print the record cut to fit N characters
node ts/whom.ts match "STATEMENT" DATE    print a Mutual entry's match code
```

For example, from the repository root:

```
node ts/whom.ts lint examples/maya-torres.whom.md
node ts/whom.ts lint --file examples/dana-okafor.file.whom.md
node ts/whom.ts json examples/maya-torres.whom.md
node ts/whom.ts serve examples/dana-okafor.file.whom.md
node ts/whom.ts trim examples/dana-okafor.whom.md --max-chars 900
node ts/whom.ts match "STATEMENT" 2026-01-01
```

Each command prints on standard output what `whom.py` prints for it, byte for
byte, and exits with the same code. The problems `lint` reports are those of
`whom.py` word for word, so one of them names `whom.py serve` even when
`whom.ts` prints it. A size is counted in Unicode code points, as `SPEC.md`
section 10 says, and not in the UTF-16 units that the `length` of a JavaScript
string counts.

`merge` is not in this reader and is not planned for it: refreshing a file
stays with `whom.py`. The command prints one line on standard error and exits 2.

The module also exports `parse`, `lint`, `toJson`, `render`, `serve`, `trim`,
`splitLabel`, `readWho`, `readEntry`, `readChange`, `readOpen`, `readMutual`
and `matchCode`, each with the meaning of the `whom.py` function of the same
name (`to_json` there is `toJson` here).

## Checking it

Run the conformance kit against it, from the repository root. The six operations
below are the ones a reader that only reads implements: `lint`, `lint-file`
(`lint --file`), `serve`, `json`, and `trim` at two sizes, 900 and 400
characters. `merge` is the seventh operation and is not covered here. Left out
with `--ops`, it shows in the summary as skipped checks, and the kit exits 0
when nothing that ran failed.

```
python3 conformance/run.py --reader "node ts/whom.ts" --ops lint,lint-file,serve,json,trim-900,trim-400
```

Check the types. This needs `typescript`, the one development dependency:

```
cd ts
npm ci
npm run check
```

`node.d.ts` declares the few parts of Node that `whom.ts` uses, so the check
needs no other package.

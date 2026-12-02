# whom.ts: a second reader for WHOM.md

`whom.ts` is a reader for WHOM.md 0.2 written in TypeScript. It is here to show
that `SPEC.md` can be implemented twice: it follows `whom.py`, the reference
reader, function for function, and the conformance kit checks that the two give
the same output. Where they disagree, `whom.py` and `SPEC.md` are right.

It is one file with no dependencies. Node 24 or later runs it as it is, without
a build step, because the file uses only TypeScript syntax that Node can strip.

## What it does today

```
node ts/whom.ts json FILE                 print the JSON view of a record
node ts/whom.ts match "STATEMENT" DATE    print a Mutual entry's match code
```

`lint`, `serve` and `trim` are not in this reader yet: each prints one line on
standard error and exits 2. `merge` is not planned for it: refreshing a file
stays with `whom.py`.

The module also exports `parse`, `toJson`, `splitLabel`, `readWho`,
`readEntry`, `readChange`, `readOpen`, `readMutual` and `matchCode`, each with
the meaning of the `whom.py` function of the same name.

## Checking it

Run the conformance kit against it, from the repository root:

```
python3 conformance/run.py --reader "node ts/whom.ts" --ops json
```

Check the types. This needs `typescript`, the one development dependency:

```
cd ts
npm ci
npm run check
```

`node.d.ts` declares the few parts of Node that `whom.ts` uses, so the check
needs no other package.

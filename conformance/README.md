# The WHOM.md conformance kit

This kit is for anyone writing a WHOM.md reader in another language. It holds
sample files and the exact output the reference reader, `whom.py`, gives for each
of them. If your reader gives the same output for every case, it agrees with the
reference reader.

## What a case holds

Each folder under `cases/` is one case:

- `input.whom.md`: the record or file the reader is given.
- `fresh.whom.md` (optional): a newly produced record. When it is there, the case
  also checks `merge`.
- `last_seen.json` (optional): passed to `merge` with `--last-seen`.
- `expected/`: one file per operation, holding exactly what the reader prints on
  standard output, plus `exit.json`, which maps each operation to its exit code.

The kit runs these operations from inside a temporary copy of the case folder,
which holds the case's inputs and not `expected/`. Each one's output is in
`expected/` under the operation's name, such as `expected/trim-400.out`.

| Operation   | Arguments the reader gets                                         |
|-------------|-------------------------------------------------------------------|
| `lint`      | `lint input.whom.md`                                              |
| `lint-file` | `lint --file input.whom.md`                                       |
| `serve`     | `serve input.whom.md`                                             |
| `json`      | `json input.whom.md`                                              |
| `trim-900`  | `trim input.whom.md --max-chars 900`                              |
| `trim-400`  | `trim input.whom.md --max-chars 400`                              |
| `merge`     | `merge input.whom.md fresh.whom.md`, plus `--last-seen last_seen.json` when that file is there |

Your reader needs the same command line as `whom.py`: the operation, then the
file names and options in the order above. Run `python3 whom.py` with no
arguments to see it.

## The cases

- `example-*`: every file in `examples/`, byte for byte.
- `r21-*` to `r29-*`: one or two cases for each of the requirements R21 to R29
  in the main README, the rules for a refresh, private notes, labeled addresses
  and trimming the log.
- `focus-*`: inputs that are easy to get wrong. The owner deletes a person key
  by hand; evidence dated the same day as the key's newest change; two change
  entries for one key on one date; a 0.1 file refreshed with a 0.2 record; an
  address with parentheses that are not a label.

## Running the kit against your reader

From the repository root:

```
python3 conformance/run.py --reader "node my-reader.js"
```

`--reader` is the command that starts your reader. The kit adds the operation
and file names to it and runs it with a copy of the case folder as the working
directory, so file names are relative and lint output names `input.whom.md` for
every reader. A path in the reader command is taken from the folder you run the
kit in; the word after `-m` is left as it is.

The reader runs inside the case folder and not in your project, so give the kit
a built entry file, such as `node dist/reader.js`, and not a tool that looks
things up from the working directory, such as `npm run` or `npx`.

The reader runs in a copy, so anything it writes there is thrown away and the
cases stay as they are.

What counts as a match:

- Standard output must match `expected/` byte for byte: UTF-8, with `\n` line
  endings.
- `json.out` is compared by value, so key order and spacing do not matter, and
  `1` equals `1.0`. Types do matter: `true` is not `1`. An object that names
  one key twice does not match. The JSON is UTF-8 with no byte-order mark.
- The exit code must match `exit.json`.
- Standard error is not checked.

The kit prints one line for each mismatch, naming the case and the operation,
then a summary: `N cases, M checks, K failed`. A check is one operation on one
case. An expected output that no operation checks, such as a `merge.out` in a
case with no `fresh.whom.md` or a key in `exit.json` that names no operation,
also counts as one failed check, and so does a `last_seen.json` in a case with
no `fresh.whom.md`. The exit codes in `exit.json` are integers.
The kit exits 0 when everything matches, 1 when anything does not, and 2 when
it cannot run: it cannot start your reader, cannot read the `--reader` command,
or finds no cases. To run a single case while you debug, add
`--case NAME`, where `NAME` is the case's folder name.

To check the reference reader itself:

```
python3 conformance/run.py --reader "python3 whom.py"
```

## Adding a case

1. Make a folder under `cases/` with a short name that says what it tests.
2. Put the input in it as `input.whom.md`, and `fresh.whom.md` and
   `last_seen.json` if the case is about merge. Use invented people and
   `.example` addresses only.
3. Write the expected outputs with the reference reader:

   ```
   python3 conformance/run.py --reader "python3 whom.py" --case NAME --write
   ```

4. Read every file in the case's `expected/` folder by hand against `SPEC.md`
   before you commit it.

`--write` writes nothing for a case when the reader exits 2 on every operation
of it, which is what a reader that was not found or does not know its arguments
does. Empty outputs from a broken command never become expectations.

## Where the expected outputs come from

Every expected output comes from the reference reader, `whom.py`, and is read by
hand against `SPEC.md` before it is committed. The kit records what the
reference reader does; it does not decide what is right. If you think an
expected output is wrong, that is a bug in `whom.py` or in `SPEC.md`: please
report it rather than changing the expected file to match your reader.

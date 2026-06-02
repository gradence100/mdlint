# mdlint — check markdown file formatting

Scans markdown (.md) files and reports common formatting issues.
Like having someone read through your docs and gently point out
where the formatting could be more consistent.

## Features

- **Heading level jumps**: warns when a heading skips a level
  (e.g. h1 -> h3 without h2)
- **Code block language**: warns when a fenced code block is missing
  a language annotation
- **Empty links**: detects empty link syntax like [text]() with missing target
- **Mixed list markers**: warns when `-` and `*` are used inconsistently
  in the same file
- **Trailing whitespace**: detects unnecessary whitespace at line endings
- **JSON output**: machine-readable output with `--json`
- **Zero external dependencies**: pure Python 3.8+ standard library

## Usage

```bash
# Check a single file
python3 mdlint.py README.md

# Check all .md files under current directory
python3 mdlint.py --all

# Check specific files or directories
python3 mdlint.py docs/ README.md

# JSON output
python3 mdlint.py . --json
```

## Output

```
--- /path/to/doc.md ---
  [WARNING] line 3: heading-jump -- Heading level jumps from h1 to h3 (line 1), skipping h2
  [WARNING] line 10: code-block-lang -- Code block missing language annotation
  [WARNING] line 15: empty-link -- Empty link target [text]()
  [WARNING] line 12: trailing-whitespace -- Trailing whitespace

--- Summary ---
Errors: 0
Warnings: 4
Total: 4
```

With `--json`:

```json
{
  "tool": "mdlint",
  "issues": [...],
  "summary": {"errors": 0, "warnings": 4, "total": 4}
}
```

Exit code is 1 when any issues are found.

## Install

```bash
pip install .
# Then use as:
mdlint README.md
```

Or run directly:

```bash
python3 mdlint.py README.md
```

## Run tests

```bash
python3 -m pytest test_mdlint.py -v
```

## License

MIT

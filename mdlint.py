#!/usr/bin/env python3
"""mdlint -- check markdown file formatting.

Scans markdown (.md) files and reports common formatting issues:
- heading level jumps (e.g. h1 -> h3 without h2)
- code blocks missing language annotation
- empty links [text]()
- mixed list markers (- vs *)
- trailing whitespace

Usage:
  python3 mdlint.py README.md
  python3 mdlint.py --all          # scan all .md files under current dir
  python3 mdlint.py --json         # JSON output
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


def find_markdown_files(paths):
    result = []
    for p in paths:
        pp = Path(p)
        if pp.is_file() and pp.suffix == '.md':
            result.append(pp.resolve())
        elif pp.is_dir():
            for m in sorted(pp.rglob('*.md')):
                result.append(m.resolve())
    return result


class MdlintChecker:
    SEVERITY_WARNING = 'warning'
    SEVERITY_ERROR = 'error'

    def __init__(self, filepath):
        self.filepath = filepath
        self.lines = []
        self.issues = []
        self._in_code_block = False
        self._headings_seen = []
        self._list_markers = set()

    def check(self):
        try:
            text = self.filepath.read_text(encoding='utf-8', errors='replace')
        except Exception as e:
            return [{
                'file': str(self.filepath),
                'line': 0,
                'severity': self.SEVERITY_ERROR,
                'rule': 'unreadable',
                'message': 'Cannot read file: {}'.format(e),
            }]

        self.lines = text.split('\n')
        self.issues = []
        self._in_code_block = False
        self._headings_seen = []
        self._list_markers = set()

        for lineno, line in enumerate(self.lines, 1):
            # Check code block language BEFORE toggling state,
            # so closing ``` is not mistaken for missing language.
            self._check_code_block_lang(lineno, line)
            self._check_code_block_boundary(lineno, line)
            if self._in_code_block:
                continue
            self._check_heading_level(lineno, line)
            self._check_empty_link(lineno, line)
            self._check_list_marker(lineno, line)
            self._check_trailing_whitespace(lineno, line)

        return self.issues

    def _add_issue(self, lineno, severity, rule, message):
        self.issues.append({
            'file': str(self.filepath),
            'line': lineno,
            'severity': severity,
            'rule': rule,
            'message': message,
        })

    def _check_code_block_boundary(self, lineno, line):
        stripped = line.strip()
        if stripped.startswith('```'):
            self._in_code_block = not self._in_code_block

    def _check_code_block_lang(self, lineno, line):
        """Check that opening fences have a language annotation.
        Called BEFORE _check_code_block_boundary toggles state."""
        stripped = line.strip()
        if stripped.startswith('```'):
            # If we are NOT currently in a code block, this is an opening fence.
            # Check that it has a language annotation (non-backtick content after ```).
            if not self._in_code_block:
                rest = stripped[3:].strip()
                if not rest:
                    self._add_issue(
                        lineno, self.SEVERITY_WARNING, 'code-block-lang',
                        'Code block missing language annotation',
                    )

    def _check_heading_level(self, lineno, line):
        m = re.match(r'^(#{1,6})\s', line)
        if not m:
            return
        level = len(m.group(1))
        if self._headings_seen:
            prev_level = self._headings_seen[-1][0]
            if level > prev_level + 1:
                self._add_issue(
                    lineno, self.SEVERITY_WARNING, 'heading-jump',
                    'Heading level jumps from h{} to h{} (line {}), skipping h{}'.format(
                        prev_level, level, self._headings_seen[-1][1], prev_level + 1),
                )
        self._headings_seen.append((level, lineno))

    def _check_empty_link(self, lineno, line):
        if re.search(r'\[[^\]]*\]\(\)', line):
            self._add_issue(
                lineno, self.SEVERITY_WARNING, 'empty-link',
                'Empty link target [text]()',
            )

    def _check_list_marker(self, lineno, line):
        stripped = line.lstrip()
        m = re.match(r'^[-*]\s', stripped)
        if not m:
            return
        marker = m.group(0).strip()
        self._list_markers.add(marker)
        if len(self._list_markers) > 1:
            others = sorted(self._list_markers - {marker})
            self._add_issue(
                lineno, self.SEVERITY_WARNING, 'mixed-list-markers',
                'Mixed list markers: "{}" used alongside {}'.format(marker, ' and '.join(others)),
            )
            self._list_markers = {marker}

    def _check_trailing_whitespace(self, lineno, line):
        if line != line.rstrip():
            self._add_issue(
                lineno, self.SEVERITY_WARNING, 'trailing-whitespace',
                'Trailing whitespace',
            )


def format_text(issues):
    if not issues:
        return 'No issues found.\n'
    by_file = {}
    for issue in issues:
        by_file.setdefault(issue['file'], []).append(issue)
    lines = []
    error_count = 0
    warning_count = 0
    for filepath in sorted(by_file.keys()):
        file_issues = by_file[filepath]
        lines.append('')
        lines.append('--- {} ---'.format(filepath))
        for issue in file_issues:
            label = str(issue['line']) if issue['line'] else '-'
            prefix = '  [{}] line {}: '.format(issue['severity'].upper(), label)
            lines.append('{}{} -- {}'.format(prefix, issue['rule'], issue['message']))
            if issue['severity'] == 'error':
                error_count += 1
            else:
                warning_count += 1
    lines.append('')
    lines.append('--- Summary ---')
    lines.append('Errors: {}'.format(error_count))
    lines.append('Warnings: {}'.format(warning_count))
    lines.append('Total: {}'.format(error_count + warning_count))
    return '\n'.join(lines) + '\n'


def format_json(issues):
    summary = {'errors': 0, 'warnings': 0, 'total': len(issues)}
    for issue in issues:
        if issue['severity'] == 'error':
            summary['errors'] += 1
        else:
            summary['warnings'] += 1
    return json.dumps({
        'tool': 'mdlint',
        'issues': issues,
        'summary': summary,
    }, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description='mdlint - check markdown file formatting')
    parser.add_argument('files', nargs='*', help='Markdown files or directories')
    parser.add_argument('--all', '-a', action='store_true', help='Scan all .md files under current directory')
    parser.add_argument('--json', '-j', action='store_true', help='JSON output')
    args = parser.parse_args()

    paths = args.files or []
    if args.all:
        paths.append('.')
    if not paths:
        parser.print_help()
        sys.exit(0)

    md_files = find_markdown_files(paths)
    if not md_files:
        print('No markdown files found.')
        sys.exit(0)

    all_issues = []
    for fp in md_files:
        checker = MdlintChecker(fp)
        all_issues.extend(checker.check())

    if args.json:
        print(format_json(all_issues))
    else:
        print(format_text(all_issues))

    if all_issues:
        sys.exit(1)


if __name__ == '__main__':
    main()

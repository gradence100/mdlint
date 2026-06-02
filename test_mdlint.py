"""Tests for mdlint - markdown format checker."""

import sys
import os
import tempfile
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mdlint import (
    MdlintChecker,
    find_markdown_files,
    format_text,
    format_json,
)


def _make_md(content):
    """Create a temporary .md file with given content."""
    tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8')
    tmp.write(content)
    tmp.close()
    return Path(tmp.name)


def test_no_issues():
    """Clean file should produce no issues."""
    content = '# Title\n\nSome text.\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        assert len(issues) == 0
    finally:
        fp.unlink()


def test_heading_jump():
    """h1 -> h3 should warn about skipped h2."""
    content = '# Title\n\n### Sub sub\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        assert len(issues) >= 1
        assert issues[0]['rule'] == 'heading-jump'
        assert 'h1' in issues[0]['message']
        assert 'h3' in issues[0]['message']
    finally:
        fp.unlink()


def test_heading_no_jump():
    """h1 -> h2 -> h3 should not warn."""
    content = '# Title\n\n## Section\n\n### Sub\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        heading_issues = [i for i in issues if i['rule'] == 'heading-jump']
        assert len(heading_issues) == 0
    finally:
        fp.unlink()


def test_code_block_no_lang():
    """Code block without language annotation should warn."""
    content = '# Title\n\n```\nprint("hello")\n```\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        lang_issues = [i for i in issues if i['rule'] == 'code-block-lang']
        assert len(lang_issues) == 1
    finally:
        fp.unlink()


def test_code_block_with_lang():
    """Code block with language annotation should not warn."""
    content = '# Title\n\n```python\nprint("hello")\n```\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        lang_issues = [i for i in issues if i['rule'] == 'code-block-lang']
        assert len(lang_issues) == 0
    finally:
        fp.unlink()


def test_empty_link():
    """Empty link [text]() should warn."""
    content = '# Title\n\nClick [here]().\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        link_issues = [i for i in issues if i['rule'] == 'empty-link']
        assert len(link_issues) == 1
    finally:
        fp.unlink()


def test_mixed_list_markers():
    """Mixed - and * list markers should warn."""
    content = '# Title\n\n- item 1\n* item 2\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        list_issues = [i for i in issues if i['rule'] == 'mixed-list-markers']
        assert len(list_issues) >= 1
    finally:
        fp.unlink()


def test_trailing_whitespace():
    """Trailing whitespace should warn."""
    content = '# Title  \n\nText.\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        ws_issues = [i for i in issues if i['rule'] == 'trailing-whitespace']
        assert len(ws_issues) >= 1
    finally:
        fp.unlink()


def test_code_block_skips_checks():
    """Inside code blocks, heading-like lines should not trigger heading-jump."""
    content = '# Title\n\n```\n# This looks like a heading but is in code\n## Also this\n```\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        # No heading jumps because the code block content is skipped
        # The code block itself has no language annotation though
        lang_issues = [i for i in issues if i['rule'] == 'code-block-lang']
        assert len(lang_issues) == 1
        heading_issues = [i for i in issues if i['rule'] == 'heading-jump']
        assert len(heading_issues) == 0
    finally:
        fp.unlink()


def test_unreadable_file():
    """Non-existent file should return error."""
    checker = MdlintChecker(Path('/nonexistent_dir/nonexistent.md'))
    issues = checker.check()
    assert len(issues) > 0
    assert issues[0]['severity'] == 'error'
    assert issues[0]['rule'] == 'unreadable'


def test_format_text_no_issues():
    output = format_text([])
    assert 'No issues found' in output


def test_format_text_with_issues():
    issues = [
        {'file': '/p/test.md', 'line': 3, 'severity': 'warning', 'rule': 'heading-jump', 'message': 'Heading jumps'},
    ]
    output = format_text(issues)
    assert 'WARNING' in output
    assert 'heading-jump' in output
    assert 'Summary' in output


def test_format_json():
    issues = [
        {'file': '/p/test.md', 'line': 3, 'severity': 'warning', 'rule': 'heading-jump', 'message': 'Heading jumps'},
    ]
    output = format_json(issues)
    data = json.loads(output)
    assert data['tool'] == 'mdlint'
    assert data['summary']['total'] == 1
    assert data['summary']['warnings'] == 1
    assert data['summary']['errors'] == 0


def test_find_markdown_files_single():
    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / 'test.md'
        md.write_text('content')
        files = find_markdown_files([tmp])
        assert len(files) >= 1
        assert files[0] == md.resolve()


def test_find_markdown_files_nested():
    with tempfile.TemporaryDirectory() as tmp:
        sub = Path(tmp) / 'sub'
        sub.mkdir()
        Path(tmp, 'a.md').write_text('a')
        Path(sub, 'b.md').write_text('b')
        files = find_markdown_files([tmp])
        assert len(files) >= 2


def test_consistent_list_markers():
    """Using only - markers should not warn."""
    content = '# Title\n\n- item 1\n- item 2\n  - nested\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        list_issues = [i for i in issues if i['rule'] == 'mixed-list-markers']
        assert len(list_issues) == 0
    finally:
        fp.unlink()


def test_heading_from_h1_to_h4():
    """h1 -> h4 should warn about skipping two levels."""
    content = '# Title\n\n#### Jumped\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        heading_issues = [i for i in issues if i['rule'] == 'heading-jump']
        assert len(heading_issues) == 1
        assert 'h4' in heading_issues[0]['message']
    finally:
        fp.unlink()


def test_valid_link_no_warning():
    """Valid links should not trigger empty-link warning."""
    content = '# Title\n\nClick [here](https://example.com).\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        link_issues = [i for i in issues if i['rule'] == 'empty-link']
        assert len(link_issues) == 0
    finally:
        fp.unlink()


def test_issue_has_line_numbers():
    """Issues should contain correct line numbers."""
    content = '# Title\n\n\n#### Jumped\n'
    fp = _make_md(content)
    try:
        checker = MdlintChecker(fp)
        issues = checker.check()
        heading_issues = [i for i in issues if i['rule'] == 'heading-jump']
        if heading_issues:
            assert heading_issues[0]['line'] == 4  # #### is on line 4
    finally:
        fp.unlink()


if __name__ == '__main__':
    import pytest
    pytest.main([__file__])

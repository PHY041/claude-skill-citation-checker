#!/usr/bin/env python3
"""
Parser test suite for citation_checker.py.

Tests that every entry in a .bib file is actually parsed, whatever style the
exporter used. These run offline — no API calls.

The failure mode they guard against: an entry the parser silently skips is an
entry that never gets verified, and the report says "all citations verified"
because it never saw them.

Usage:
    python tests/test_bib_parser.py
"""

import sys
import tempfile
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from scripts.citation_checker import parse_bib_file


# ============================================================
# Test Data: one fixture per exporter style seen in the wild
# ============================================================

# doi.org content negotiation (Crossref) and several web exporters close the
# entry at the end of the last field line instead of on a line of its own.
CLOSING_BRACE_INLINE = """@inproceedings{Berrezueta2025,
  author     = {Berrezueta, Said and Baldeon-Calisto, Maria},
  title      = {Foundation Models for Medical Image Segmentation},
  booktitle  = {2025 13th International Symposium on Digital Forensics and Security},
  year       = {2025}
  , doi={10.1109/ISDFS65363.2025.11012116} }
"""

# IEEE Xplore exports put booktitle before title.
IEEE_XPLORE_EXPORT = """@INPROCEEDINGS{9091274,
  author={Ribli, Dezso and Horvath, Anna},
  booktitle={2020 IEEE International Symposium on Biomedical Imaging},
  title={Detecting and Classifying Lesions in Mammograms},
  year={2020},
  doi={10.1109/ISBI45749.2020.9098391}
}
"""

# Braces protecting capitalisation inside a title.
NESTED_BRACES = """@article{ronneberger2015,
  author = {Ronneberger, Olaf and Fischer, Philipp and Brox, Thomas},
  title = {{U-Net}: Convolutional Networks for Biomedical Image Segmentation},
  year = {2015}
}
"""

# Quoted field delimiters instead of braces.
QUOTED_FIELDS = """@article{shen2019,
  author = "Shen, Li and Margolies, Laurie R.",
  title = "Deep Learning to Improve Breast Cancer Detection on Screening Mammography",
  year = "2019"
}
"""

MIXED_STYLES = CLOSING_BRACE_INLINE + "\n" + IEEE_XPLORE_EXPORT

COMMENTS_BETWEEN_ENTRIES = (
    "% Exported from the library portal\n"
    + CLOSING_BRACE_INLINE
    + "\n% second entry follows\n"
    + NESTED_BRACES
)


# ============================================================
# Helpers
# ============================================================

def parse(content: str):
    """Parse a .bib string through the real file-based entry point."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "refs.bib"
        path.write_text(content, encoding="utf-8")
        return parse_bib_file(path)


def check(name: str, condition: bool, detail: str = "") -> bool:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    return condition


# ============================================================
# Tests
# ============================================================

def test_closing_brace_on_last_field_line() -> bool:
    entries = parse(CLOSING_BRACE_INLINE)
    return check(
        "entry closing with `, doi={...} }` is parsed",
        len(entries) == 1,
        f"got {len(entries)} entries, expected 1",
    )


def test_booktitle_does_not_shadow_title() -> bool:
    entries = parse(IEEE_XPLORE_EXPORT)
    if not entries:
        return check("IEEE Xplore export is parsed", False, "got 0 entries")
    return check(
        "booktitle before title does not shadow the title",
        entries[0].title == "Detecting and Classifying Lesions in Mammograms",
        f"got {entries[0].title!r}",
    )


def test_nested_braces_keep_whole_title() -> bool:
    entries = parse(NESTED_BRACES)
    if not entries:
        return check("entry with nested braces is parsed", False, "got 0 entries")
    return check(
        "title with nested braces is not truncated",
        entries[0].title == "U-Net: Convolutional Networks for Biomedical Image Segmentation",
        f"got {entries[0].title!r}",
    )


def test_quoted_fields() -> bool:
    entries = parse(QUOTED_FIELDS)
    if not entries:
        return check("entry with quoted fields is parsed", False, "got 0 entries")
    return check(
        "quoted field delimiters are supported",
        entries[0].title.startswith("Deep Learning to Improve Breast Cancer Detection"),
        f"got {entries[0].title!r}",
    )


def test_mixed_styles_are_not_merged() -> bool:
    entries = parse(MIXED_STYLES)
    keys = [e.key for e in entries]
    return check(
        "two entries in different styles stay separate",
        keys == ["Berrezueta2025", "9091274"],
        f"got {keys}",
    )


def test_comments_between_entries() -> bool:
    entries = parse(COMMENTS_BETWEEN_ENTRIES)
    return check(
        "% comments between entries do not hide entries",
        len(entries) == 2,
        f"got {len(entries)} entries, expected 2",
    )


def test_fields_are_read_correctly() -> bool:
    entries = parse(CLOSING_BRACE_INLINE)
    if not entries:
        return check("fields are read correctly", False, "got 0 entries")
    e = entries[0]
    ok = (
        e.key == "Berrezueta2025"
        and e.year == "2025"
        and e.doi == "10.1109/ISDFS65363.2025.11012116"
        and e.authors.startswith("Berrezueta, Said")
    )
    return check(
        "key, year, doi and authors are read correctly",
        ok,
        f"got key={e.key!r} year={e.year!r} doi={e.doi!r} authors={e.authors!r}",
    )


TESTS = [
    test_closing_brace_on_last_field_line,
    test_booktitle_does_not_shadow_title,
    test_nested_braces_keep_whole_title,
    test_quoted_fields,
    test_mixed_styles_are_not_merged,
    test_comments_between_entries,
    test_fields_are_read_correctly,
]


def main() -> int:
    print("\n" + "=" * 65)
    print("  BIBTEX PARSER TESTS")
    print("=" * 65 + "\n")

    results = [test() for test in TESTS]
    passed = sum(results)

    print("\n" + "=" * 65)
    print(f"  {passed}/{len(results)} passed")
    print("=" * 65 + "\n")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

"""Compare each marked code block with its own range in the source."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


def compare(page):
    lines = page.read_text().splitlines()
    count = 0
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("<!-- example"):
            continue
        marker = re.fullmatch(r"<!-- example: (\S+) (\d+)-(\d+) -->", line.strip())
        if not marker:
            raise ValueError(f"{page}:{index + 1} malformed example marker")
        path, first, last = marker.groups()
        start, end = int(first) - 1, int(last)
        source = (ROOT / path).read_text().splitlines()
        block = lines[index + 1:index + 3 + end - start]
        if not (0 <= start < end <= len(source) and len(block) == end - start + 2
                and block[0].startswith("```") and block[-1] == "```"
                and block[1:-1] == source[start:end]):
            raise ValueError(f"{page}:{index + 1} expected lines {first}-{last} of {path}")
        count += 1
    return count


class Examples(unittest.TestCase):
    def test_pages(self):
        required = {"README.md", "docs/api.md", "docs/format.md", "docs/verification.md"}
        for page in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
            if compare(page):
                required.discard(page.relative_to(ROOT).as_posix())
        self.assertFalse(required, f"missing examples in {required}")

    def test_restore_examples_include_both_functions(self):
        blocks = re.findall(
            r"<!-- example: examples/restore/src/lib\.rt .*? -->\n```rattle\n(.*?)\n```",
            (ROOT / "docs/api.md").read_text(), re.DOTALL,
        )
        for name in ("written_and_read", "save_and_load"):
            with self.subTest(name=name):
                self.assertTrue(any(f"pub fn {name}<" in block and block.endswith("\n}")
                                    for block in blocks))

    def test_every_occurrence(self):
        from unittest.mock import Mock
        page = Mock()
        snippet = "<!-- example: examples/hello/expected.txt 1-1 -->  \n```text\nsteps: 12 and 12\n```\n"
        page.read_text.return_value = snippet
        self.assertEqual(compare(page), 1)
        for bad in (snippet.replace("12", "13"), snippet.replace("1-1", "1-"), snippet[:-4]):
            page.read_text.return_value = snippet + bad
            with self.assertRaises(ValueError):
                compare(page)


if __name__ == "__main__":
    unittest.main()

"""Static checks for the UniFi guide scripts and systemd units."""

from __future__ import annotations

import configparser
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "#")


class TestShellScripts(unittest.TestCase):
    def test_shell_scripts_have_shebang_and_executable_bit(self) -> None:
        scripts = sorted(p for p in ROOT.rglob("*.sh") if ".git" not in p.parts)
        self.assertGreater(len(scripts), 0)
        for path in scripts:
            self.assertTrue(path.stat().st_mode & 0o111, f"not executable: {path.relative_to(ROOT)}")
            first = path.read_text(encoding="utf-8").splitlines()[0]
            self.assertRegex(first, r"^#!/(?:bin/sh|bin/bash|usr/bin/env (?:sh|bash))$", str(path.relative_to(ROOT)))


class TestSystemdUnits(unittest.TestCase):
    def test_unit_files_have_required_sections(self) -> None:
        units = sorted(p for p in ROOT.rglob("*.service") if ".git" not in p.parts)
        self.assertGreater(len(units), 0)
        for path in units:
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.read(path, encoding="utf-8")
            self.assertIn("Unit", parser, path.relative_to(ROOT))
            self.assertIn("Service", parser, path.relative_to(ROOT))
            self.assertTrue(parser["Service"].get("ExecStart") or parser["Service"].get("ExecStop"), path.relative_to(ROOT))


class TestDocumentationLinks(unittest.TestCase):
    def test_relative_markdown_links_resolve(self) -> None:
        missing: list[str] = []
        for path in sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts):
            for match in LINK_RE.finditer(path.read_text(encoding="utf-8")):
                target = match.group(1).strip().strip("<>").split(" ", 1)[0]
                if not target or target.startswith(EXTERNAL_PREFIXES):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                if not (path.parent / target).resolve().exists():
                    missing.append(f"{path.relative_to(ROOT)} -> {target}")
        self.assertEqual(missing, [], "Missing Markdown links:\n" + "\n".join(missing))


if __name__ == "__main__":
    unittest.main()

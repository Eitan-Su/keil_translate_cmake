"""Keep the two GitHub landing pages in sync with each other and CI."""

from collections import Counter
import json
from pathlib import Path
import re
import unittest

from sdk_sources import load_catalog
from tools.application_index import INDEX, render
from tools.check_applications import SUITES, expected_targets


ROOT = Path(__file__).resolve().parents[1]


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        self.zh, self.en = [(ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "README.en.md")]

    def test_language_switch_and_links(self):
        self.assertIn("[English](./README.en.md)", "\n".join(self.zh.splitlines()[:5]))
        self.assertIn("[简体中文](./README.md)", "\n".join(self.en.splitlines()[:5]))

        def links(text):
            return Counter(re.findall(r"\]\(([^)]+)\)", text))

        zh, en = links(self.zh), links(self.en)
        del zh["./README.en.md"], en["./README.md"]
        self.assertEqual(zh, en)
        for link in zh:
            if link.startswith("https://"):
                continue
            page, _, fragment = link.partition("#")
            self.assertTrue((ROOT / page).exists(), page)
            if fragment:
                headings = re.findall(r"(?m)^#+ (.+)$", (ROOT / page).read_text(encoding="utf-8"))
                self.assertIn(fragment, [h.lower().replace(" ", "-") for h in headings])

    def test_index_matches_pinned_keil_projects(self):
        self.assertEqual(INDEX.read_text(encoding="utf-8"), render(), "Run python -B tools/application_index.py")

    def test_same_examples_options_packages_and_totals(self):
        product = json.loads((ROOT / "desktop/package.json").read_text(encoding="utf-8"))["productName"]
        for text in (self.zh, self.en):
            self.assertIn(product, text.splitlines()[0])
        for pattern in (r"```sh\n(.*?)```", r"`(--[\w-]+)`", rf"`({re.escape(product)}-[\w-]+)`"):
            matches = re.findall(pattern, self.zh, re.S)
            self.assertTrue(matches)
            self.assertEqual(matches, re.findall(pattern, self.en, re.S))
        summary = (ROOT / "docs/verified_keil_projects.md").read_text(encoding="utf-8")
        groups = re.search(r"(\d+) 个独立工程，(\d+) 个通过，(\d+) 个未通过.*?(\d+) 种器件规格", summary)
        self.assertIsNotNone(groups)
        total, passing, failing, _ = map(int, groups.groups())
        self.assertEqual(total, passing + failing)
        projects = set()
        targets = 0
        for path in SUITES.values():
            cases = expected_targets(load_catalog(path, [], {}))
            projects.update(k[:2] for k in cases)
            targets += len(cases)
        for text in (self.zh, self.en):
            for number in (*groups.groups(), len(projects), targets):
                self.assertRegex(text, rf"(?<!\d){number}(?!\d)")
        def stats(text, header):
            section = text.split(header, 1)[1].split("\n##", 1)[0]
            # 软件名称含数字，两种语言中出现次数可能不同。
            section = section.replace(product, "")
            return Counter(re.findall(r"\d[\d,]*\d|\d", section))

        for start, end in (("## 验证范围", "## Verification scope"), ("### 芯片与依赖", "### Devices and dependencies")):
            self.assertEqual(stats(self.zh, start), stats(self.en, end))

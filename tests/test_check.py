"""Exercise accepted content and failures that must block the repository check."""

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check import REQUIRED, ROOT, check


class CheckTest(unittest.TestCase):
    def test_repository_integrity_and_rejected_damage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in REQUIRED:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)
            self.assertEqual(check(root), [])
            cases = (
                ("README.md", "[missing](missing.md)\n"),
                ("README.md", "[outside](../outside.md)\n"),
                ("README.md", "```text\nunclosed\n"),
                ("SKILL.md", "---\nname: [invalid\n---\n"),
                ("SKILL.md", "---\nname: another-skill\ndescription: example\n---\n"),
                ("agents/openai.yaml", "interface: null\n"),
            )
            for relative, damaged in cases:
                with self.subTest(relative=relative, content=damaged):
                    path = root / relative
                    original = path.read_text(encoding="utf-8")
                    path.write_text(damaged, encoding="utf-8")
                    self.assertTrue(check(root))
                    path.write_text(original, encoding="utf-8")
            (root / "LICENSE").unlink()
            self.assertTrue(check(root))


if __name__ == "__main__":
    unittest.main()

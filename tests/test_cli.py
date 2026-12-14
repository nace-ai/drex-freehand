"""drex-freehand install: copies the skill into <freehand home>/skills/drex-decide, safely."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from drex_freehand import cli

SKILL = Path(cli.__file__).resolve().parent / "skill"


def install(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(["install", *argv])
    return code, out.getvalue(), err.getvalue()


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.dest = self.home / "skills" / "drex-decide"

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_the_skill_and_is_idempotent(self):
        code, out, _ = install("--freehand-home", str(self.home))
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["SKILL.md", "drex_decide.py"])
        self.assertEqual((self.dest / "SKILL.md").read_bytes(), (SKILL / "SKILL.md").read_bytes())
        self.assertIn("export DREX_API_KEY", out)
        code, out, _ = install("--freehand-home", str(self.home))
        self.assertEqual(code, 0)
        self.assertIn("already up to date", out)

    def test_freehand_home_from_the_environment(self):
        import os

        old = os.environ.get("FREEHAND_HOME")
        os.environ["FREEHAND_HOME"] = str(self.home)
        try:
            self.assertEqual(install()[0], 0)
        finally:
            os.environ.pop("FREEHAND_HOME") if old is None else os.environ.update(FREEHAND_HOME=old)
        self.assertTrue((self.dest / "drex_decide.py").is_file())

    def test_a_different_skill_needs_force(self):
        self.dest.mkdir(parents=True)
        (self.dest / "SKILL.md").write_text("mine")
        code, _, err = install("--freehand-home", str(self.home))
        self.assertEqual(code, 1)
        self.assertIn("--force", err)
        self.assertEqual((self.dest / "SKILL.md").read_text(), "mine")
        self.assertEqual(install("--freehand-home", str(self.home), "--force")[0], 0)
        self.assertEqual((self.dest / "SKILL.md").read_bytes(), (SKILL / "SKILL.md").read_bytes())

    def test_refuses_a_symlink(self):
        (self.home / "skills").mkdir()
        self.dest.symlink_to(self.home)
        code, _, err = install("--freehand-home", str(self.home), "--force")
        self.assertEqual(code, 1)
        self.assertIn("not a plain directory", err)


class Skill(unittest.TestCase):
    def test_frontmatter_names_the_skill(self):
        head = (SKILL / "SKILL.md").read_text().split("---")[1]
        self.assertIn("name: drex-decide", head)
        self.assertIn("description: ", head)


if __name__ == "__main__":
    unittest.main()

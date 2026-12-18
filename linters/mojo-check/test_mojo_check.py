import os
import shutil
import tempfile
import unittest

from mojo_check import check_file, is_entrypoint, parse_diagnostics

SAMPLE = """\
/src/main.mojo:3:5: error: use of unknown declaration 'x'
    x = 1
    ^
/src/main.mojo:7:1: warning: unused variable 'y'
/src/main.mojo:7:1: note: declared here
mojo: error: failed to parse the provided Mojo source module
"""


class ParseTest(unittest.TestCase):
    def test_parses_diagnostics_only(self):
        ds = parse_diagnostics(SAMPLE)
        self.assertEqual([(d.line, d.col, d.severity) for d in ds],
                         [(3, 5, "error"), (7, 1, "warning"), (7, 1, "note")])
        self.assertEqual(ds[0].path, "/src/main.mojo")
        self.assertEqual(ds[0].message, "use of unknown declaration 'x'")

    def test_empty(self):
        self.assertEqual(parse_diagnostics(""), [])


class EntrypointTest(unittest.TestCase):
    def test_no_patterns_checks_all(self):
        self.assertTrue(is_entrypoint("src/a.mojo", []))

    def test_patterns(self):
        pats = ["tests/test_*.mojo"]
        self.assertTrue(is_entrypoint("tests/test_a.mojo", pats))
        self.assertFalse(is_entrypoint("src/a.mojo", pats))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("mojo"), "mojo not installed")
class RealMojoTest(unittest.TestCase):
    def _run(self, src):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.mojo")
            with open(p, "w") as f:
                f.write(src)
            return check_file(p)

    def test_type_error_reported(self):
        ds = self._run('def main():\n    var a: Int = "hi"\n')
        self.assertTrue(any(d.severity == "error" and d.line == 2 for d in ds))

    def test_clean_file(self):
        self.assertEqual(self._run('def main():\n    print("ok")\n'), [])

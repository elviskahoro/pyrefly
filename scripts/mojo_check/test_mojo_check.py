import unittest

from mojo_check import parse_diagnostics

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


if __name__ == "__main__":
    unittest.main()

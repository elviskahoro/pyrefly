#!/usr/bin/env python3
"""Prototype Mojo type-check wrapper (pyrefly#1).

Runs the Mojo compiler in type-check-only mode on files and reports
diagnostics. Output is one `path:line:col: severity: message` line per
diagnostic, which Trunk's `regex` parser can consume.
"""
from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass

DIAG_RE = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+):(?P<col>\d+): "
    r"(?P<severity>error|warning|note): (?P<message>.*)$"
)


@dataclass(frozen=True)
class Diagnostic:
    path: str
    line: int
    col: int
    severity: str
    message: str

    def format(self) -> str:
        return f"{self.path}:{self.line}:{self.col}: {self.severity}: {self.message}"


def parse_diagnostics(text: str) -> list[Diagnostic]:
    """Parse Mojo compiler output; ignores source excerpts and caret lines."""
    out = []
    for raw in text.splitlines():
        m = DIAG_RE.match(raw.strip())
        if m:
            out.append(
                Diagnostic(
                    m["path"], int(m["line"]), int(m["col"]), m["severity"], m["message"]
                )
            )
    return out


def check_file(path: str, mojo: str = "mojo") -> list[Diagnostic]:
    # `mojo build --emit llvm -o /dev/null` type-checks without linking.
    proc = subprocess.run(
        [mojo, "build", "--emit", "llvm", "-o", "/dev/null", path],
        capture_output=True,
        text=True,
        check=False,
    )
    return parse_diagnostics(proc.stderr + proc.stdout)


def main(argv: list[str]) -> int:
    found = False
    for path in argv:
        for d in check_file(path):
            print(d.format())
            found = found or d.severity == "error"
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

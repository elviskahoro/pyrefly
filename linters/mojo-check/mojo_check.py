#!/usr/bin/env python3
"""Prototype Mojo type-check wrapper (pyrefly#1).

Runs the Mojo compiler in type-check-only mode on files and reports
diagnostics. Output is one `path:line:col: severity: message` line per
diagnostic, which Trunk's `regex` parser can consume.
"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
import sys
import tempfile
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


def check_file(
    path: str, mojo: str = "mojo", include: list[str] | None = None
) -> list[Diagnostic]:
    # `mojo build --emit llvm -o /dev/null` type-checks without linking.
    cmd = [mojo, "build"]
    for inc in include or []:
        cmd += ["-I", inc]
    cmd += ["--emit", "llvm", "-o", "/dev/null", path]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return parse_diagnostics(proc.stderr + proc.stdout)


def is_entrypoint(path: str, patterns: list[str]) -> bool:
    """No patterns means every file is checked; otherwise glob-match the path.

    Library files with relative imports cannot be compiled standalone, so
    repos list the entry points (tests, binaries) that import them.
    """
    if not patterns:
        return True
    rel = os.path.relpath(path)
    return any(fnmatch.fnmatch(rel, p) for p in patterns)


def main(argv: list[str]) -> int:
    """Env config (all optional):

    MOJO_CHECK_ENTRYPOINTS  os.pathsep-separated globs; other files are skipped.
    MOJO_CHECK_INCLUDE      os.pathsep-separated -I directories.
    MOJO_CHECK_PACKAGES     os.pathsep-separated `name=dir`; each is exposed as
                            package `name` via a temp symlink dir passed as -I.
    """
    split = lambda k: [x for x in os.environ.get(k, "").split(os.pathsep) if x]
    patterns = split("MOJO_CHECK_ENTRYPOINTS")
    include = split("MOJO_CHECK_INCLUDE")
    found = False
    with tempfile.TemporaryDirectory() as tmp:
        for spec in split("MOJO_CHECK_PACKAGES"):
            name, _, target = spec.partition("=")
            os.symlink(os.path.abspath(target), os.path.join(tmp, name))
            if tmp not in include:
                include.append(tmp)
        for path in argv:
            if not is_entrypoint(path, patterns):
                continue
            for d in check_file(path, include=include):
                print(d.format())
                found = found or d.severity == "error"
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

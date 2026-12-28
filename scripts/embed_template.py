#!/usr/bin/env python3
"""Update the compiled-in offline report after editing src/render/template.html."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src/render/template.html"
TARGET = ROOT / "src/render/template.blood"
template = SOURCE.read_text(encoding="utf-8")
if template.count("__WRAPPED_SUMMARY_JSON__") != 1:
    raise SystemExit("template must contain exactly one JSON insertion point")
# Raw literals preserve newlines, CSS, JavaScript and Unicode without interpolation.
delimiter = "#"
while '"' + delimiter in template:
    delimiter += "#"
output = (
    "// Generated from template.html by scripts/embed_template.py; edit the HTML source.\n"
    "namespace wrapped.render\n\n"
    f'priv fn template() -> str {{ r{delimiter}"{template}"{delimiter} }}\n'
)
if sys.argv[1:] == ["--check"]:
    if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != output:
        raise SystemExit("template.blood is stale: run python3 scripts/embed_template.py")
elif not sys.argv[1:]:
    TARGET.write_text(output, encoding="utf-8")
else:
    raise SystemExit("usage: embed_template.py [--check]")

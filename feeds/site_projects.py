#!/usr/bin/env python3
"""Write the names of the projects that the site covers to feeds/prompts/site-projects.md.

The names come from the navigation in the mkdocs.yml of the site repository (inf-eco). Run it again when a page
is added or removed.
Usage: python site_projects.py [MKDOCS_YML]   (default: ../inf-eco/mkdocs.yml, the sibling checkout)
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MKDOCS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "inf-eco" / "mkdocs.yml"
SKIP = {"Home", "State of the Union"}


class Loader(yaml.SafeLoader):
    pass


# mkdocs.yml names Python objects of its plugins. They are not needed here.
Loader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)


def names(entries):
    """The page titles of one navigation section, with nested sections flattened."""
    out = []
    for e in entries:
        if isinstance(e, dict):
            for title, target in e.items():
                out += names(target) if isinstance(target, list) else [title]
    return out


nav = yaml.load(MKDOCS.read_text(), Loader=Loader)["nav"]
lines = ["# Projects that the site covers", "",
         "Generated from the navigation in mkdocs.yml by feeds/site_projects.py. Do not edit by hand.", ""]
total = 0
for section in nav:
    for title, target in section.items():
        if title in SKIP or not isinstance(target, list):
            continue
        found = names(target)
        total += len(found)
        lines.append(f"- {title}: {', '.join(found)}.")
(ROOT / "feeds" / "prompts" / "site-projects.md").write_text("\n".join(lines) + "\n")
print(f"{total} names in {len(lines) - 4} sections")

#!/usr/bin/env python3
"""The product's name lives in product.json. This writes it into the few files that must
spell it out themselves (the plugin's two manifest files, the skill's folder and heading).

    python3 tools/set_name.py                 write the current name everywhere
    python3 tools/set_name.py "New Name"      rename the product, then write it everywhere
    python3 tools/set_name.py --check         fail if any file disagrees with product.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT / "product.json"
TEXT_FILES = ["README.md", "skills/*/SKILL.md", "skills/*/references/*.md", "commands/*.md"]


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def manifests(p):
    plugin = {"name": p["slug"], "description": p["description"], "version": p["version"],
              "author": {"name": p["author"]}, "license": "Apache-2.0"}
    market = {"name": p["slug"], "description": p["description"], "owner": {"name": p["author"]},
              "plugins": [{"name": p["slug"], "description": p["description"], "source": "./", "version": p["version"]}]}
    return {".claude-plugin/plugin.json": plugin, ".claude-plugin/marketplace.json": market}


def main():
    p = json.loads(PRODUCT.read_text())
    args = sys.argv[1:]
    check = args == ["--check"]
    old_name, old_slug = p["name"], p["slug"]
    if args and not check:
        p["name"], p["slug"] = args[0], slugify(args[0])
        PRODUCT.write_text(json.dumps(p, indent=2) + "\n")
    problems = []
    for rel, want in manifests(p).items():
        path = ROOT / rel
        text = json.dumps(want, indent=2) + "\n"
        if check:
            if not path.exists() or json.loads(path.read_text()) != want:   # the values, so an escaped letter still matches
                problems.append(f"{rel} does not match product.json")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    skills = [d for d in (ROOT / "skills").iterdir() if d.is_dir()] if (ROOT / "skills").is_dir() else []
    for d in skills:
        if d.name != p["slug"]:
            if check:
                problems.append(f"skills/{d.name} should be skills/{p['slug']}")
            else:
                d.rename(d.with_name(p["slug"]))
    for f in (ROOT / "commands").glob("*.md") if (ROOT / "commands").is_dir() else []:
        if f.stem != p["slug"] and not check:
            f.rename(f.with_name(p["slug"] + ".md"))
    if not check and (old_name, old_slug) != (p["name"], p["slug"]):
        for pattern in TEXT_FILES:
            for f in ROOT.glob(pattern):
                s = f.read_text()
                s2 = s.replace(old_name, p["name"]).replace(old_slug, p["slug"])
                if s2 != s:
                    f.write_text(s2)
    if check:
        for pattern in TEXT_FILES:
            for f in ROOT.glob(pattern):
                if f.suffix == ".md" and p["name"] not in f.read_text() and f.name in ("README.md", "SKILL.md"):
                    problems.append(f"{f.relative_to(ROOT)} never says {p['name']}")
        for line in problems:
            print(f"❌ {line}")
        print("✅ every file carries the name from product.json" if not problems else "")
        sys.exit(1 if problems else 0)
    print(f"✅ {p['name']} ({p['slug']}) written to the manifest files")


if __name__ == "__main__":
    main()

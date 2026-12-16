"""Version local showcase scripts and styles by content, with no build dependencies."""

import argparse
import hashlib
from pathlib import Path
import re

GALLERY = Path(__file__).resolve().parent
PROJECTS = GALLERY.parent
RESOURCE = re.compile(
    r'(?P<prefix>(?:src|href)="(?:\.\./)?gallery/)'
    r'(?P<name>[\w-]+\.(?:js|css))'
    r'(?:\?v=[0-9a-f]+)?(?=")'
)


def versioned(match):
    path = GALLERY / match["name"]
    # Windows checkouts and GitHub Pages should share the same URL.
    content = path.read_bytes().replace(b"\r\n", b"\n")
    version = hashlib.sha256(content).hexdigest()[:10]
    return f'{match["prefix"]}{path.name}?v={version}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report stale URLs without writing.")
    check = parser.parse_args().check
    changed = []
    count = 0
    for page in [PROJECTS / "index.html", *sorted(PROJECTS.glob("*/index.html"))]:
        source = page.read_bytes().decode("utf-8")
        updated, references = RESOURCE.subn(versioned, source)
        count += references
        if source != updated:
            changed.append(page.relative_to(PROJECTS))
            if not check:
                page.write_bytes(updated.encode("utf-8"))
    if not count:
        raise SystemExit("No gallery assets found")
    print(f"{count} references, {len(changed)} pages " + ("outdated" if check else "updated"))
    for name in changed:
        print(name)
    if check and changed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

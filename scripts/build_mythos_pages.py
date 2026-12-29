#!/usr/bin/env python3
"""Fail-closed six-file static export; no raw legacy data or network reads."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from html import escape
from html.parser import HTMLParser
import re

PINS = {
    "anthropic-mythos.html": "0653f441a7e9fec35c20ca2514b8fff296a44c69",
    "recurring-anthropic-mythos.html": "cb1c31547db38dc3e3af787d1d907018241534af",
    "import-your-data.html": "1f139fede78c8a8c883eb24e92c7153c0c9880fa",
    "mythos.html": "2009703964c6d3c7631bf252931a40fe905a4d78",
}
SHA256_PINS = {'anthropic-mythos.html': '8478d1c21664cd5c406e157239ea4f17d6961b52b3454e3fbe6473d7cbd3d3d5', 'recurring-anthropic-mythos.html': 'c2115942102bfe222a081e86809fbfc544423ffc81b98e4c4916e3880b644143', 'import-your-data.html': '21be82ee35964504d4ac525021a21c418afd3bff778cf2831ed45a744f5b09cd', 'mythos.html': 'c3ae39e1f80221490725ff23d545d6c98ae5f40ec72d7662c7b4e8f9210f5e6d'}
GENERATED = {"index.html", "home.html"}
OUTPUT = set(PINS) | GENERATED
LINKS = {
    "https://djjessejay.ch/", "https://djjessejay.ch/BDSN/booking.html",
    "https://djjessejay.ch/BDSN/music.html", "https://soundcloud.com/jessejay",
    "https://soundcloud.com/jessejay/sets/djjessejay",
}
REPLACE = {"contact.php": "https://djjessejay.ch/BDSN/booking.html",
           "music.php": "https://djjessejay.ch/BDSN/music.html"}
MAX = 64 * 1024

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def read_regular(root, name):
    fd = os.open(root / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(f.fileno())
        require(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= MAX,
                f"not bounded regular file: {name}")
        data = f.read(MAX+1)
        require(len(data) == s.st_size, f"file changed or oversized: {name}")
    return data

def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.hrefs = set(), []
    def handle_starttag(self, tag, attrs):
        require(tag not in {"script","iframe","form","object","embed","link","base","audio","video","svg","math"},
                f"forbidden tag {tag}")
        for key, value in attrs:
            require(not key.startswith("on") and key not in {"src","srcset","action","srcdoc","http-equiv","ping","background"},
                    f"forbidden attribute {key}")
            if key == "href": self.hrefs.append(value)
            if key == "id": self.ids.add(value)
    handle_startendtag = handle_starttag

def audit(text):
    require(not re.search(r"\burl\s*\(|@import\b", text, re.I), "CSS external resource")
    p = Audit()
    p.feed(text)
    for link in p.hrefs:
        require(isinstance(link, str), "missing href")
        require((link.startswith("#") and link[1:] in p.ids) or link in LINKS | OUTPUT,
                f"unapproved link {link}")

def navigation():
    items = "".join(f'<li><a href="{escape(name)}">{escape(name[:-5])}</a></li>' for name in sorted(PINS))
    return ('<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Mythos · DJ Jesse Jay</title><style>body{max-width:720px;margin:2rem auto;padding:1rem;background:#091426;color:#eaf6ff;font:1rem system-ui}a{color:#5de4ff}li{margin:1rem 0}</style>'
            '<h1>Mythos · Legacy-Archiv</h1><p>Statische Archivseiten. Historische Originale bleiben getrennt erhalten.</p>'
            f'<ul>{items}</ul><p><a href="https://djjessejay.ch/">DJ Jesse Jay</a></p></html>')

def expected(source):
    result = {}
    for name, pin in PINS.items():
        raw = read_regular(source, name)
        require(git_blob(raw) == pin and hashlib.sha256(raw).hexdigest() == SHA256_PINS[name], f"unreviewed source change: {name}")
        text = raw.decode("utf-8", "strict")
        if name == "mythos.html":
            for a, b in REPLACE.items():
                require(text.count(f'href="{a}"') == 1, f"missing legacy link {a}")
                text = text.replace(f'href="{a}"', f'href="{b}"')
        audit(text)
        result[name] = text.encode("utf-8")
    text = navigation()
    audit(text)
    for name in GENERATED: result[name] = text.encode("utf-8")
    return result

def verify(source, output):
    require(output.is_dir() and not output.is_symlink(), "unsafe output")
    result = expected(source)
    require({p.name for p in output.iterdir()} == OUTPUT, "output allowlist mismatch")
    for name, data in result.items():
        require(read_regular(output, name) == data, f"artifact mismatch: {name}")
    return {"status": "PASS_ARTIFACT_ONLY", "files": [
        {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in sorted(result.items())], "production_verified": False}

def build(source, output):
    require(not output.exists() and not output.is_symlink(), "output exists")
    result = expected(source)
    require(output.parent.is_dir(), "output parent missing")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "site"
        stage.mkdir()
        for name, data in result.items(): (stage / name).write_bytes(data)
        verify(source, stage)
        require(not output.exists() and not output.is_symlink(), "output appeared")
        stage.rename(output)
    return verify(source, output)

if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=["build","verify"])
    cli.add_argument("--source", type=Path, default=Path("."))
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps((build if args.mode == "build" else verify)(args.source, args.out), indent=2))

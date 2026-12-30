"""Build the add-on, the source archive and the outer delivery zip."""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = "/workspace/mea"
SRC = os.path.join(ROOT, "src", "mea8000")
BUILD = os.path.join(ROOT, "build")
ADDON = os.path.join(BUILD, "addon")
DIST = os.path.join(ROOT, "dist")
DEST = os.path.join(ADDON, "synthDrivers", "mea8000")

VERSION = "0.1"
ADDON_ZIP = "mea8000-%s.nvda-addon" % VERSION
SOURCE_ZIP = "mea8000-%s-source.zip" % VERSION
OUTER_ZIP = "MEA8000-%s.zip" % VERSION

PY_FILES = ("__init__.py", "driver.py", "engine.py", "phonemes.py", "levels.py",
            "lexicon.py", "speech.py", "textproc.py")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stage():
    if os.path.isdir(DEST):
        shutil.rmtree(DEST)
    os.makedirs(os.path.join(DEST, "data"))
    for name in PY_FILES:
        shutil.copy2(os.path.join(SRC, name), os.path.join(DEST, name))
    shutil.copy2(os.path.join(SRC, "data", "cmudict.txt.gz"),
                 os.path.join(DEST, "data", "cmudict.txt.gz"))
    shutil.copy2(os.path.join(ROOT, "NOTICE.txt"), os.path.join(DEST, "NOTICE.txt"))
    shutil.copy2(os.path.join(ROOT, "LICENSE.txt"), os.path.join(ADDON, "LICENSE.txt"))
    doc = os.path.join(ADDON, "doc", "en")
    if not os.path.isdir(doc):
        os.makedirs(doc)
    shutil.copy2(os.path.join(ROOT, "docs", "readme.html"), os.path.join(doc, "readme.html"))
    # byte-compile check with the interpreter that is building it
    for name in PY_FILES:
        path = os.path.join(DEST, name)
        subprocess.check_call([sys.executable, "-m", "py_compile", path])
    for cache in os.listdir(DEST):
        if cache == "__pycache__":
            shutil.rmtree(os.path.join(DEST, cache))


def zip_dir(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for arcname, real in entries:
            z.write(real, arcname)


def build_addon():
    path = os.path.join(DIST, ADDON_ZIP)
    entries = []
    for base, dirs, files in os.walk(ADDON):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            full = os.path.join(base, f)
            entries.append((os.path.relpath(full, ADDON), full))
    entries.sort()
    zip_dir(path, entries)
    return path


def build_source():
    path = os.path.join(DIST, SOURCE_ZIP)
    entries = []
    for name in ("src", "tools", "docs"):
        base = os.path.join(ROOT, name)
        if not os.path.isdir(base):
            continue
        for b, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "addon")]
            for f in files:
                full = os.path.join(b, f)
                if f.endswith(".pyc"):
                    continue
                entries.append((os.path.join("mea8000-%s" % VERSION,
                                             os.path.relpath(full, ROOT)), full))
    for name in ("LICENSE.txt", "NOTICE.txt", "README.md"):
        full = os.path.join(ROOT, name)
        if os.path.isfile(full):
            entries.append((os.path.join("mea8000-%s" % VERSION, name), full))
    entries.sort()
    zip_dir(path, entries)
    return path


def build_outer(addon, source):
    path = os.path.join(DIST, OUTER_ZIP)
    lines = []
    for p in (addon, source):
        lines.append("%s  %s" % (sha256(p), os.path.basename(p)))
    with open(os.path.join(DIST, "SHA256SUMS"), "w") as f:
        f.write("\n".join(lines) + "\n")
    entries = [(os.path.basename(p), p) for p in (addon, source)]
    entries.append(("SHA256SUMS", os.path.join(DIST, "SHA256SUMS")))
    entries.append(("README.txt", os.path.join(ROOT, "README.md")))
    zip_dir(path, entries)
    return path


def main():
    if not os.path.isdir(DIST):
        os.makedirs(DIST)
    stage()
    addon = build_addon()
    source = build_source()
    outer = build_outer(addon, source)
    for p in (addon, source, outer):
        print("%-28s %8d bytes  %s" % (os.path.basename(p), os.path.getsize(p),
                                       sha256(p)))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifikasi.py - Periksa hasil clone: semua referensi lokal di HTML/CSS
benar-benar ada filenya atau tidak.

Contoh:
  python3 verifikasi.py hasil-clone
  python3 verifikasi.py hasil-clone --json

Exit code 0 bila tidak ada referensi lokal yang rusak, 1 bila ada,
2 bila folder tidak ditemukan. Python standard library saja.
"""
import argparse
import html as modul_html
import json
import pathlib
import posixpath
import re
import sys
import urllib.parse

RE_ATRIBUT = re.compile(
    r"""(?:href|src|poster|data-src|action|background)\s*=\s*(['"])(.*?)\1""",
    re.I | re.S)
RE_SRCSET = re.compile(r"""(?:srcset|data-srcset)\s*=\s*(['"])(.*?)\1""",
                       re.I | re.S)
RE_URL_CSS = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.I | re.S)
RE_IMPORT_CSS = re.compile(r"@import\s+(?:url\(\s*)?(['\"])(.*?)\1", re.I)
SKEMA_ABAIKAN = {"data", "mailto", "tel", "javascript", "blob", "about",
                 "sms", "geo", "urn"}


def refs_srcset(nilai):
    hasil = []
    for kandidat in nilai.split(","):
        kandidat = kandidat.strip()
        if kandidat:
            hasil.append(kandidat.split()[0])
    return hasil


def kumpulkan_refs(berkas):
    teks = berkas.read_text(encoding="utf-8", errors="replace")
    refs = []
    if berkas.suffix.lower() in (".html", ".htm"):
        refs += [m.group(2) for m in RE_ATRIBUT.finditer(teks)]
        for m in RE_SRCSET.finditer(teks):
            refs += refs_srcset(m.group(2))
    if berkas.suffix.lower() in (".html", ".htm", ".css"):
        refs += [m.group(2).strip() for m in RE_URL_CSS.finditer(teks)]
        refs += [m.group(2).strip() for m in RE_IMPORT_CSS.finditer(teks)]
    return refs


def verifikasi(folder):
    folder = pathlib.Path(folder)
    diperiksa, rusak, luar = 0, [], 0
    for berkas in sorted(folder.rglob("*")):
        if not berkas.is_file() or berkas.suffix.lower() not in (
                ".html", ".htm", ".css"):
            continue
        rel = berkas.relative_to(folder).as_posix()
        for raw in kumpulkan_refs(berkas):
            raw = modul_html.unescape(raw).strip().strip("'\"")
            if not raw or raw.startswith("#"):
                continue
            p = urllib.parse.urlsplit(raw)
            if p.scheme.lower() in SKEMA_ABAIKAN:
                continue
            if p.scheme or p.netloc:
                luar += 1  # absolut ke internet, bukan file lokal
                continue
            jalur = urllib.parse.unquote(p.path)
            if not jalur or jalur == "#":
                continue
            diperiksa += 1
            if jalur.startswith("/"):
                target = folder / jalur.lstrip("/")
            else:
                target = berkas.parent / jalur
            target = pathlib.Path(posixpath.normpath(target.as_posix()))
            ada = target.is_file() or (target.is_dir() and
                                       (target / "index.html").is_file())
            if not ada:
                rusak.append({"dari": rel, "referensi": raw})
    return {"folder": str(folder), "diperiksa": diperiksa,
            "referensi_eksternal": luar, "rusak": rusak}


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="verifikasi.py",
        description="Periksa referensi lokal hasil clone website.")
    ap.add_argument("folder", help="folder hasil clone")
    ap.add_argument("--json", action="store_true",
                    help="keluarkan hasil sebagai JSON")
    args = ap.parse_args(argv)
    folder = pathlib.Path(args.folder)
    if not folder.is_dir():
        print("Folder tidak ditemukan: %s" % folder, file=sys.stderr)
        return 2
    hasil = verifikasi(folder)
    if args.json:
        print(json.dumps(hasil, indent=2, ensure_ascii=False))
    else:
        print("Folder: %s" % hasil["folder"])
        print("Referensi lokal diperiksa: %d" % hasil["diperiksa"])
        print("Referensi eksternal (tetap ke internet): %d"
              % hasil["referensi_eksternal"])
        if hasil["rusak"]:
            print("\nRUSAK (%d):" % len(hasil["rusak"]))
            for r in hasil["rusak"]:
                print("- di %s: %s" % (r["dari"], r["referensi"]))
        else:
            print("Semua referensi lokal utuh. Clone siap dibuka offline.")
    return 1 if hasil["rusak"] else 0


if __name__ == "__main__":
    sys.exit(main())

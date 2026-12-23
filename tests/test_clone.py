#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tes website-cloner: situs fixture lokal via http.server (tanpa internet).

Jalankan dari root repo:  python3 -m unittest discover -s tests -v
"""
import http.server
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLONE = ROOT / "skills/website-cloner/scripts/clone.py"
VERIFIKASI = ROOT / "skills/website-cloner/scripts/verifikasi.py"
PASANG = ROOT / "pasang.py"
sys.path.insert(0, str(CLONE.parent))
import clone as modul_clone  # noqa: E402

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">' \
      b'<rect width="10" height="10" fill="#123456"/></svg>'

HALAMAN_INDEX = """<!DOCTYPE html>
<html lang="id"><head>
<meta charset="utf-8">
<title>Fixture</title>
<meta property="og:image" content="/img/og.svg">
<link rel="stylesheet" href="/css/main.css">
<link rel="manifest" href="/manifest.json">
<link rel="author" href="/humans.txt">
<script src="/js/app.js"></script>
<script async src="/gtag/js?id=G-FIXTURE"></script>
<script>window.dataLayer=[];function gtag(){dataLayer.push(arguments)}</script>
</head><body>
<h1>Beranda fixture</h1>
<a href="/halaman2.html">Ke halaman dua</a>
<a href="https://example.org/luar">Link luar</a>
<img src="/img/logo.svg" srcset="/img/logo.svg 1x, /img/logo-besar.svg 2x" alt="logo">
<img data-src="/img/foto.svg?v=2" alt="foto">
<div style="background-image:url('/img/bg.svg')"></div>
<!-- <a href="/halaman2.html">di komentar</a> -->
<script>document.write('<script src="/js/app.js"><\/script>')</script>
<form action="/kirim" method="post"><input name="nama"><button>Kirim</button></form>
</body></html>
"""

HALAMAN_DUA = """<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><title>Dua</title>
<link rel="stylesheet" href="/css/main.css"></head>
<body><h1>Halaman dua</h1><a href="/">Balik</a>
<img src="/img/logo.svg" alt="logo"></body></html>
"""

CSS_MAIN = '@import "tema.css";\nbody{color:#111}\n'
CSS_TEMA = ("@font-face{font-family:Fixture;src:url(/fonts/fixture.woff2)}"
            "body{background:url(../img/bg.svg)}\n"
            "/*# sourceMappingURL=tema.css.map */\n")
JS_APP = ('var logo="/img/logo.svg";\nconsole.log(logo);\n'
          '//# sourceMappingURL=app.js.map\n')
MANIFEST = json.dumps({"name": "Fixture", "icons": [
    {"src": "/img/logo.svg", "sizes": "any", "type": "image/svg+xml"}]})

RUTE = {
    "/": (HALAMAN_INDEX.encode(), "text/html; charset=utf-8"),
    "/halaman2.html": (HALAMAN_DUA.encode(), "text/html; charset=utf-8"),
    "/css/main.css": (CSS_MAIN.encode(), "text/css"),
    "/css/tema.css": (CSS_TEMA.encode(), "text/css"),
    "/css/tema.css.map": (b"{}", "application/json"),
    "/js/app.js": (JS_APP.encode(), "text/javascript"),
    "/js/app.js.map": (b"{}", "application/json"),
    "/img/logo.svg": (SVG, "image/svg+xml"),
    "/img/logo-besar.svg": (SVG, "image/svg+xml"),
    "/img/foto.svg": (SVG, "image/svg+xml"),
    "/img/bg.svg": (SVG, "image/svg+xml"),
    "/img/og.svg": (SVG, "image/svg+xml"),
    "/fonts/fixture.woff2": (b"wOF2-fixture-font", "font/woff2"),
    "/manifest.json": (MANIFEST.encode(), "application/manifest+json"),
    "/gtag/js": (b"/* tracker dummy */", "text/javascript"),
    "/favicon.ico": (b"\x00\x00\x01\x00fixture", "image/x-icon"),
    "/humans.txt": (b"manusia", "text/plain"),
    "/sitemap.xml": (b'<?xml version="1.0"?><urlset>'
                     b"<url><loc>{asal}/halaman2.html</loc></url></urlset>",
                     "application/xml"),
}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path not in RUTE:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"tidak ada")
            return
        isi, tipe = RUTE[path]
        if path == "/sitemap.xml":
            asal = "http://%s" % self.headers["Host"]
            isi = isi.replace(b"{asal}", asal.encode())
        self.send_response(200)
        self.send_header("Content-Type", tipe)
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)

    def log_message(self, *args):
        pass


class TesClone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.asal = "http://127.0.0.1:%d" % cls.port
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def jalankan_clone(self, *args):
        tmp = tempfile.mkdtemp(prefix="clone-tes-")
        keluar = pathlib.Path(tmp) / "hasil"
        perintah = [sys.executable, str(CLONE), self.asal + "/",
                    "-o", str(keluar), "--delay", "0"] + list(args)
        hasil = subprocess.run(perintah, capture_output=True, text=True,
                               timeout=120)
        return keluar, hasil

    def test_clone_penuh(self):
        keluar, hasil = self.jalankan_clone()
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        for rel in ("index.html", "halaman2.html", "css/main.css",
                    "css/tema.css", "css/tema.css.map", "js/app.js",
                    "js/app.js.map", "img/logo.svg", "img/logo-besar.svg",
                    "img/bg.svg", "img/og.svg", "fonts/fixture.woff2",
                    "manifest.json", "favicon.ico", "clone-report.json",
                    "LAPORAN-CLONE.md", "manifest-sha256.json"):
            self.assertTrue((keluar / rel).is_file(), "hilang: " + rel)
        # Aset ber-query jadi file ber-hash, dirujuk dari HTML.
        foto = list((keluar / "img").glob("foto-*.svg"))
        self.assertEqual(len(foto), 1)
        index = (keluar / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="halaman2.html"', index)
        self.assertIn('src="img/logo.svg"', index)
        self.assertIn("img/logo-besar.svg 2x", index)
        self.assertIn('content="img/og.svg"', index)
        self.assertIn('href="css/main.css"', index)
        self.assertIn("https://example.org/luar", index)  # luar tetap absolut
        # Selain banner provenance dan action form (sengaja tetap ke server
        # asli), tidak boleh ada URL asal tersisa di halaman.
        badan = index.split("-->", 1)[-1].replace(
            'action="%s/kirim"' % self.asal, "").replace(
            'href="%s/humans.txt"' % self.asal, "")
        self.assertNotIn(self.asal, badan)
        css = (keluar / "css/main.css").read_text(encoding="utf-8")
        self.assertIn('@import "tema.css"', css)
        tema = (keluar / "css/tema.css").read_text(encoding="utf-8")
        self.assertIn('url("../fonts/fixture.woff2")', tema)
        self.assertIn('url("../img/bg.svg")', tema)
        js = (keluar / "js/app.js").read_text(encoding="utf-8")
        self.assertIn('"../img/logo.svg"', js)
        laporan = json.loads((keluar / "clone-report.json").read_text(
            encoding="utf-8"))
        self.assertEqual(laporan["ringkasan"]["halaman"], 2)
        self.assertGreaterEqual(laporan["ringkasan"]["aset"], 10)
        self.assertEqual(laporan["verifikasi_link_lokal"]["rusak"], [])
        self.assertTrue(laporan["pelacak_terdeteksi"])
        self.assertEqual(len(laporan["form_terdeteksi"]), 1)
        manifest = json.loads((keluar / "manifest-sha256.json").read_text(
            encoding="utf-8"))
        self.assertIn("index.html", manifest["file"])
        verif = subprocess.run([sys.executable, str(VERIFIKASI), str(keluar)],
                               capture_output=True, text=True, timeout=60)
        self.assertEqual(verif.returncode, 0, verif.stdout + verif.stderr)

    def test_safe_archive(self):
        keluar, hasil = self.jalankan_clone("--safe-archive")
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        index = (keluar / "index.html").read_text(encoding="utf-8")
        self.assertIn('action="#"', index)
        self.assertIn("data-clone-dinonaktifkan", index)
        self.assertIn('name="robots" content="noindex,nofollow"', index)
        self.assertNotIn("gtag/js", index)
        self.assertNotIn("dataLayer.push", index)
        self.assertFalse((keluar / "gtag").exists())

    def test_single_page(self):
        keluar, hasil = self.jalankan_clone("--single-page")
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        self.assertTrue((keluar / "index.html").is_file())
        self.assertFalse((keluar / "halaman2.html").exists())
        index = (keluar / "index.html").read_text(encoding="utf-8")
        # Link ke halaman yang tidak ikut clone diarahkan ke aslinya.
        self.assertIn(self.asal + "/halaman2.html", index)

    def test_ignore_robots_butuh_pernyataan_milik(self):
        hasil = subprocess.run(
            [sys.executable, str(CLONE), self.asal + "/", "--ignore-robots",
             "-o", tempfile.mkdtemp()],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(hasil.returncode, 2)

    def test_from_html(self):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="clone-spa-"))
        render = tmp / "render.html"
        render.write_text(HALAMAN_INDEX, encoding="utf-8")
        keluar = tmp / "hasil"
        hasil = subprocess.run(
            [sys.executable, str(CLONE), "--from-html", str(render),
             "--base-url", self.asal + "/", "--single-page",
             "-o", str(keluar)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        self.assertTrue((keluar / "css/main.css").is_file())
        self.assertTrue((keluar / "img/logo.svg").is_file())


class TesUtil(unittest.TestCase):
    def test_bersihkan_segmen(self):
        self.assertEqual(modul_clone.bersihkan_segmen(".."), "_")
        self.assertEqual(modul_clone.bersihkan_segmen("CON"), "CON_")
        self.assertEqual(modul_clone.bersihkan_segmen("a<b>c.txt"), "a-b-c.txt")
        self.assertEqual(modul_clone.bersihkan_segmen("nama. "), "nama")

    def test_parse_srcset(self):
        hasil = modul_clone.parse_srcset("a.png 1x, b.png 2x")
        self.assertEqual(hasil, [("a.png", "1x"), ("b.png", "2x")])

    def test_jalur_lokal(self):
        self.assertEqual(
            modul_clone.jalur_lokal("https://x.com/tentang", "page",
                                    "text/html", "x.com"),
            "tentang/index.html")
        self.assertEqual(
            modul_clone.jalur_lokal("https://cdn.lain.com/a/logo", "asset",
                                    "image/png", "x.com"),
            "_eksternal/cdn.lain.com/a/logo.png")


class TesInstaller(unittest.TestCase):
    def test_pasang_default_dan_proyek(self):
        import os
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="pasang-tes-"))
        home = tmp / "home"
        home.mkdir()
        env = dict(os.environ, HOME=str(home),
                   USERPROFILE=str(home))
        hasil = subprocess.run([sys.executable, str(PASANG)],
                               capture_output=True, text=True, timeout=60,
                               env=env, cwd=str(ROOT))
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        for rel in (".agents/skills/website-cloner/SKILL.md",
                    ".claude/skills/website-cloner/SKILL.md",
                    ".agents/skills/website-cloner/scripts/clone.py"):
            self.assertTrue((home / rel).is_file(), "hilang: " + rel)
        proyek = tmp / "proyek"
        proyek.mkdir()
        hasil = subprocess.run(
            [sys.executable, str(PASANG), "--proyek", str(proyek)],
            capture_output=True, text=True, timeout=60, env=env, cwd=str(ROOT))
        self.assertEqual(hasil.returncode, 0, hasil.stdout + hasil.stderr)
        self.assertTrue((proyek / ".agents/skills/website-cloner/SKILL.md")
                        .is_file())
        self.assertTrue((proyek / ".claude/skills/website-cloner/SKILL.md")
                        .is_file())


if __name__ == "__main__":
    unittest.main()

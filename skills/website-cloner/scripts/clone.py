#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clone.py - Clone tampilan website (HTML/CSS/JS/aset) jadi salinan offline.

Hanya memakai Python standard library (>= 3.9), tanpa pip install.

Contoh:
  python3 clone.py https://contoh.com/ -o hasil-clone
  python3 clone.py https://contoh.com/ --single-page --safe-archive --zip
  python3 clone.py --from-html halaman-render.html --base-url https://contoh.com/ -o hasil

Batasan jujur: alat ini menyalin sisi klien (tampilan + aset). Backend,
database, login, pembayaran, dan fitur realtime TIDAK ikut ter-clone karena
memang tidak pernah dikirim ke browser. Pakai hanya untuk situs milikmu
sendiri, situs yang kamu punya izin tertulisnya, berlisensi terbuka, atau
untuk belajar secara lokal. Lihat references/keamanan-izin-hak-cipta.md.
"""
import argparse
import concurrent.futures
import datetime
import gzip
import hashlib
import html
import html.parser
import io
import json
import pathlib
import posixpath
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import zipfile
import zlib

VERSI = "1.0.0"
UA_DEFAULT = ("Mozilla/5.0 (compatible; WebsiteClonerSkill/%s; "
              "+https://github.com/hangxn/skill-clone-website-universal)") % VERSI

EKSTENSI_ASET = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".ico",
    ".bmp", ".tif", ".tiff", ".mp4", ".webm", ".mov", ".m4v", ".mp3",
    ".wav", ".ogg", ".oga", ".flac", ".m4a", ".woff", ".woff2", ".ttf",
    ".otf", ".eot", ".css", ".js", ".mjs", ".json", ".wasm", ".pdf",
    ".zip", ".gz", ".tar", ".rar", ".7z", ".xml", ".txt", ".md",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv", ".rtf",
    ".glb", ".gltf", ".usdz", ".hdr", ".exr", ".vtt", ".srt", ".map",
}
EKSTENSI_HALAMAN = {".html", ".htm", ".php", ".asp", ".aspx", ".jsp",
                    ".jspx", ".cfm", ".shtml", ".xhtml"}
TIPE_KE_EKSTENSI = {
    "text/html": ".html", "text/css": ".css",
    "text/javascript": ".js", "application/javascript": ".js",
    "application/x-javascript": ".js", "application/json": ".json",
    "application/manifest+json": ".json", "image/png": ".png",
    "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp",
    "image/avif": ".avif", "image/svg+xml": ".svg",
    "image/x-icon": ".ico", "image/vnd.microsoft.icon": ".ico",
    "image/bmp": ".bmp", "font/woff2": ".woff2", "font/woff": ".woff",
    "font/ttf": ".ttf", "font/otf": ".otf",
    "application/vnd.ms-fontobject": ".eot",
    "application/font-woff2": ".woff2", "application/font-woff": ".woff",
    "video/mp4": ".mp4", "video/webm": ".webm", "audio/mpeg": ".mp3",
    "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/x-wav": ".wav",
    "application/pdf": ".pdf", "application/zip": ".zip",
    "application/wasm": ".wasm", "text/plain": ".txt",
    "application/xml": ".xml", "text/xml": ".xml",
}
# Pola URL pelacak/analytics yang dikenal (untuk laporan + --safe-archive).
POLA_PELACAK = [
    "googletagmanager.com", "google-analytics.com", "analytics.google.com",
    "/gtag/js", "connect.facebook.net", "fbevents.js", "static.hotjar.com",
    "script.hotjar.com", "clarity.ms", "plausible.io/js", "matomo.js",
    "piwik.js", "cdn.segment.com", "analytics.js", "mixpanel",
    "amplitude", "fullstory.com", "fs.js", "analytics.tiktok.com",
    "snap.licdn.com", "pagead2.googlesyndication.com", "doubleclick.net",
    "adsbygoogle", "mc.yandex.ru", "bat.bing.com", "static.ads-twitter.com",
    "analytics.twitter.com", "cdn.heapanalytics.com", "mouseflow.com",
    "smartlook.com", "logrocket", "sentry-cdn.com", "browser.sentry-cdn.com",
]
POLA_PELACAK_INLINE = [
    "googletagmanager", "gtag(", "fbq(", "hotjar", "clarity.ms",
    "connect.facebook", "_paq.push", "mixpanel.init", "amplitude.getinstance",
    "amplitude.init", "fullstory", "fs.identify", "ttq.load", "snaptr(",
    "lintrk(", "hj(", "clarity(", "plausible(", "dataLayer.push",
]
NAMA_RESERVED_WINDOWS = (
    {"con", "prn", "aux", "nul"} |
    {"com%d" % i for i in range(1, 10)} | {"lpt%d" % i for i in range(1, 10)})
SKEMA_ABAIKAN = {"data", "mailto", "tel", "javascript", "blob", "about",
                 "sms", "geo", "urn", "file", "ftp", "ws", "wss"}
RE_URL_CSS = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.I | re.S)
RE_IMPORT_CSS = re.compile(r"@import\s+(?:url\(\s*)?(['\"])(.*?)\1", re.I)
RE_SOURCEMAP = re.compile(r"sourceMappingURL=([^\s'\"]+)")
RE_STRING_ASET_JS = re.compile(
    r"""['"`]([^'"`\s]+?\.(?:png|jpe?g|gif|webp|avif|svg|ico|bmp|mp4|webm|mov|mp3|wav|ogg|woff2?|ttf|otf|eot|css|m?js|json|wasm|glb|gltf)(?:\?[^'"`]*)?)['"`]""",
    re.I)


# ---------------------------------------------------------------- util URL
def normalisasi_url(url):
    """Kunci fetch: skema/host kecil, port default dibuang, fragmen dibuang."""
    p = urllib.parse.urlsplit(url.strip())
    skema = (p.scheme or "https").lower()
    host = (p.hostname or "").lower()
    port = p.port
    if (skema == "http" and port == 80) or (skema == "https" and port == 443):
        port = None
    netloc = host + ((":%d" % port) if port else "")
    path = p.path or "/"
    # Selesaikan segmen . dan .. tanpa membuang trailing slash.
    trailing = path.endswith("/") or path.endswith("/.") or path.endswith("/..")
    path = posixpath.normpath(path)
    if not path.startswith("/"):
        path = "/" + path
    if trailing and not path.endswith("/"):
        path += "/"
    return urllib.parse.urlunsplit((skema, netloc, path, p.query, ""))


def host_dari(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def ekstensi_dari(url):
    path = urllib.parse.urlsplit(url).path
    nama = path.rsplit("/", 1)[-1]
    if "." in nama[1:]:
        return "." + nama.rsplit(".", 1)[-1].lower()
    return ""


def adalah_pelacak(url):
    u = url.lower()
    return any(p in u for p in POLA_PELACAK)


def bersihkan_segmen(segmen):
    """Satu segmen path -> nama file/folder aman di Windows/macOS/Linux."""
    segmen = urllib.parse.unquote(segmen)
    segmen = re.sub(r'[<>:"/\\|?*\x00-\x1f#%]', "-", segmen)
    segmen = segmen.strip().rstrip(". ")
    if segmen in ("", ".", ".."):
        return "_"
    batang, titik, ext = segmen.rpartition(".")
    if titik and batang and len(ext) <= 10:
        if batang.lower() in NAMA_RESERVED_WINDOWS:
            batang += "_"
        if len(segmen) > 120:
            batang = batang[:120 - len(ext) - 1]
        return batang + "." + ext
    if segmen.lower() in NAMA_RESERVED_WINDOWS:
        segmen += "_"
    return segmen[:120]


def hash_pendek(teks, panjang=8):
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()[:panjang]


def jalur_lokal(url, jenis, content_type, host_utama):
    """URL -> path relatif lokal (posix) di dalam folder hasil clone."""
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    segmen = [bersihkan_segmen(s) for s in p.path.split("/") if s != ""]
    if jenis == "page":
        if not segmen:
            segmen = ["index.html"]
        else:
            ext = ekstensi_dari(url)
            if p.path.endswith("/"):
                segmen.append("index.html")
            elif ext in (".html", ".htm"):
                pass
            elif ext in EKSTENSI_HALAMAN:
                segmen[-1] = segmen[-1][: -len(ext)] + ".html"
            elif ext == "":
                segmen.append("index.html")
            else:  # halaman ber-ekstensi lain, perlakukan sebagai file
                pass
    else:
        if not segmen or p.path.endswith("/"):
            ext = TIPE_KE_EKSTENSI.get((content_type or "").split(";")[0].strip(), ".bin")
            segmen.append("index" + ext)
        elif ekstensi_dari(url) == "":
            ext = TIPE_KE_EKSTENSI.get((content_type or "").split(";")[0].strip(), "")
            if ext:
                segmen[-1] += ext
    if p.query:
        nama = segmen[-1]
        batang, titik, ext = nama.rpartition(".")
        if titik and batang:
            segmen[-1] = "%s-%s.%s" % (batang, hash_pendek(p.query), ext)
        else:
            segmen[-1] = "%s-%s" % (nama, hash_pendek(p.query))
    if host != host_utama:
        segmen = ["_eksternal", bersihkan_segmen(host or "tanpa-host")] + segmen
    return "/".join(segmen)


def rel_dari(dari_file, ke_file):
    """Path relatif ter-quote dari satu file lokal ke file lokal lain."""
    dari_dir = posixpath.dirname(dari_file) or "."
    rel = posixpath.relpath(ke_file, dari_dir)
    return urllib.parse.quote(rel, safe="/-._~()[]@!$&'+,;=:")


def parse_srcset(nilai):
    """Pecah srcset jadi daftar (url, deskriptor). data: URI dilewati utuh."""
    hasil, i, n = [], 0, len(nilai)
    while i < n:
        while i < n and nilai[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        mulai = i
        if nilai[i:i + 5].lower() == "data:":
            while i < n and nilai[i] not in " \t\r\n":
                i += 1
            url = nilai[mulai:i].rstrip(",")
        else:
            while i < n and nilai[i] not in " \t\r\n":
                i += 1
            url = nilai[mulai:i]
            if url.endswith(","):
                hasil.append((url[:-1], ""))
                continue
        mulai_d = i
        while i < n and nilai[i] != ",":
            i += 1
        hasil.append((url, nilai[mulai_d:i].strip()))
    return [(u, d) for u, d in hasil if u]


def refs_css(teks):
    refs = [m.group(2).strip() for m in RE_URL_CSS.finditer(teks)]
    refs += [m.group(2).strip() for m in RE_IMPORT_CSS.finditer(teks)]
    return [r for r in refs if r and not r.lower().startswith("data:")]


def refs_js(teks):
    refs = [m.group(1) for m in RE_STRING_ASET_JS.finditer(teks)
            if "${" not in m.group(1) and "{{" not in m.group(1)]
    for m in RE_SOURCEMAP.finditer(teks):
        if not m.group(1).startswith("data:"):
            refs.append(m.group(1))
    return refs


def kelompok_tipe(content_type, url):
    ct = (content_type or "").split(";")[0].strip().lower()
    ext = ekstensi_dari(url)
    if ct == "text/html":
        return "halaman"
    if ct == "text/css" or ext == ".css":
        return "css"
    if "javascript" in ct or ext in (".js", ".mjs"):
        return "javascript"
    if ct.startswith("image/") or ext in (".png", ".jpg", ".jpeg", ".gif",
                                          ".webp", ".avif", ".svg", ".ico"):
        return "gambar"
    if ct.startswith("font/") or "font" in ct or ext in (".woff", ".woff2",
                                                         ".ttf", ".otf", ".eot"):
        return "font"
    if ct.startswith("video/") or ext in (".mp4", ".webm", ".mov"):
        return "video"
    if ct.startswith("audio/") or ext in (".mp3", ".wav", ".ogg"):
        return "audio"
    if "json" in ct or ext in (".json", ".map"):
        return "json"
    return "lainnya"


# ------------------------------------------------------------------ fetcher
class HasilFetch:
    __slots__ = ("url", "url_akhir", "status", "isi", "content_type", "error")

    def __init__(self, url):
        self.url, self.url_akhir, self.status = url, url, None
        self.isi, self.content_type, self.error = b"", "", None


class Fetcher:
    def __init__(self, user_agent, timeout, retries, delay, max_file_size):
        self.ua, self.timeout, self.retries = user_agent, timeout, retries
        self.delay, self.max_file_size = delay, max_file_size
        self._terakhir = {}
        self._kunci = threading.Lock()
        self._robots = {}
        self._kunci_robots = threading.Lock()
        self.catatan_robots = []

    def _tunggu_giliran(self, host):
        if self.delay <= 0:
            return
        with self._kunci:
            sekarang = time.monotonic()
            mulai = max(sekarang, self._terakhir.get(host, 0) + self.delay)
            self._terakhir[host] = mulai
        sisa = mulai - time.monotonic()
        if sisa > 0:
            time.sleep(sisa)

    def ambil(self, url):
        hasil = HasilFetch(url)
        host = host_dari(url)
        percobaan = 0
        while True:
            percobaan += 1
            self._tunggu_giliran(host)
            req = urllib.request.Request(url, headers={
                "User-Agent": self.ua,
                "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                "Accept-Encoding": "gzip, deflate",
                "Accept-Language": "id,en;q=0.8",
            })
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    hasil.status = resp.status
                    hasil.url_akhir = normalisasi_url(resp.geturl())
                    hasil.content_type = resp.headers.get("Content-Type", "")
                    isi = resp.read(self.max_file_size + 1)
                    if len(isi) > self.max_file_size:
                        hasil.error = ("file melebihi batas --max-file-size "
                                       "(> %d byte)" % self.max_file_size)
                        return hasil
                    enc = (resp.headers.get("Content-Encoding") or "").lower()
                    if enc == "gzip":
                        isi = gzip.decompress(isi)
                    elif enc == "deflate":
                        try:
                            isi = zlib.decompress(isi)
                        except zlib.error:
                            isi = zlib.decompress(isi, -zlib.MAX_WBITS)
                    hasil.isi = isi
                    return hasil
            except urllib.error.HTTPError as e:
                hasil.status = e.code
                hasil.error = "HTTP %d %s" % (e.code, e.reason)
                bisa_ulang = e.code == 429 or 500 <= e.code < 600
                if not bisa_ulang or percobaan > self.retries:
                    return hasil
                jeda = min(8.0, 0.5 * (2 ** (percobaan - 1)))
                ra = e.headers.get("Retry-After") if e.headers else None
                if ra and ra.isdigit():
                    jeda = min(30.0, float(ra))
                time.sleep(jeda)
            except Exception as e:  # URLError, timeout, SSL, dll
                hasil.error = "%s: %s" % (type(e).__name__, e)
                if percobaan > self.retries:
                    return hasil
                time.sleep(min(8.0, 0.5 * (2 ** (percobaan - 1))))

    def boleh_robots(self, url, abaikan=False):
        if abaikan:
            return True
        p = urllib.parse.urlsplit(url)
        asal = "%s://%s" % (p.scheme, p.netloc)
        with self._kunci_robots:
            if asal not in self._robots:
                rp = urllib.robotparser.RobotFileParser()
                hasil = self.ambil(asal + "/robots.txt")
                if hasil.error is None and hasil.status == 200:
                    rp.parse(hasil.isi.decode("utf-8", "replace").splitlines())
                else:
                    rp.parse([])  # tidak ada robots.txt -> semua boleh
                    if hasil.status and hasil.status >= 500:
                        self.catatan_robots.append(
                            "robots.txt %s membalas HTTP %d; dianggap tidak ada "
                            "aturan (periksa manual bila ragu)." % (asal, hasil.status))
                self._robots[asal] = rp
            rp = self._robots[asal]
        return rp.can_fetch(self.ua, url)


# ------------------------------------------------------------- parsing HTML
# tag -> [(atribut, jenis_ref)]  jenis: page | asset | page-or-asset | srcset
ATRIBUT_REF = {
    "a": [("href", "page")], "area": [("href", "page")],
    "link": [("href", "link")],
    "script": [("src", "asset")], "img": [("src", "asset"),
                                          ("srcset", "srcset"),
                                          ("data-src", "asset"),
                                          ("data-srcset", "srcset")],
    "source": [("src", "asset"), ("srcset", "srcset")],
    "video": [("src", "asset"), ("poster", "asset")],
    "audio": [("src", "asset")], "track": [("src", "asset")],
    "embed": [("src", "page-or-asset")], "object": [("data", "page-or-asset")],
    "iframe": [("src", "page-or-asset")], "input": [("src", "asset")],
    "image": [("href", "asset"), ("xlink:href", "asset")],
    "use": [("href", "asset"), ("xlink:href", "asset")],
    "blockquote": [("cite", "page")], "q": [("cite", "page")],
    "ins": [("cite", "page")], "del": [("cite", "page")],
}
META_GAMBAR = {"og:image", "og:image:url", "og:image:secure_url",
               "twitter:image", "twitter:image:src", "og:video",
               "og:video:url", "og:audio"}
REL_TIDAK_DIUNDUH = {"canonical", "alternate", "dns-prefetch", "preconnect",
                     "author", "help", "license", "next", "prev", "search",
                     "pingback", "amphtml"}


def url_layak(raw):
    if not raw:
        return False
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        return False
    skema = urllib.parse.urlsplit(raw).scheme.lower()
    return skema not in SKEMA_ABAIKAN


class PengumpulHTML(html.parser.HTMLParser):
    """Mode kumpul: catat semua referensi, form, pelacak, base href."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.refs = []          # (jenis, raw_url)
        self.form = []          # action mentah
        self.base_href = None
        self.punya_ikon = False
        self._dalam_script = None  # tipe script yang sedang dibaca
        self._buffer = []

    def handle_starttag(self, tag, attrs):
        self._tag(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self._tag(tag, attrs)

    def _tag(self, tag, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag == "base" and d.get("href") and self.base_href is None:
            self.base_href = d["href"].strip()
        if tag == "form":
            self.form.append(d.get("action", ""))
        if tag == "link":
            rel = set(d.get("rel", "").lower().split())
            if rel & {"icon", "apple-touch-icon", "apple-touch-icon-precomposed",
                      "shortcut", "mask-icon"}:
                self.punya_ikon = True
            href = d.get("href", "")
            if url_layak(href) and not (rel & REL_TIDAK_DIUNDUH):
                jenis = "manifest" if "manifest" in rel else "asset"
                self.refs.append((jenis, href.strip()))
        elif tag == "meta":
            kunci = (d.get("property") or d.get("name") or "").lower()
            if kunci in META_GAMBAR and url_layak(d.get("content", "")):
                self.refs.append(("asset", d["content"].strip()))
        else:
            for atribut, jenis in ATRIBUT_REF.get(tag, []):
                nilai = d.get(atribut, "")
                if not nilai:
                    continue
                if jenis == "srcset":
                    for url, _desk in parse_srcset(nilai):
                        if url_layak(url):
                            self.refs.append(("asset", url))
                elif url_layak(nilai):
                    self.refs.append((jenis, nilai.strip()))
        if d.get("style"):
            for ref in refs_css(d["style"]):
                if url_layak(ref):
                    self.refs.append(("asset", ref))
        if d.get("background") and url_layak(d["background"]):
            self.refs.append(("asset", d["background"].strip()))
        if tag in ("script", "style"):
            self._dalam_script = (tag, d.get("type", "").lower())
            self._buffer = []

    def handle_data(self, data):
        if self._dalam_script:
            self._buffer.append(data)

    def handle_endtag(self, tag):
        if self._dalam_script and tag == self._dalam_script[0]:
            isi = "".join(self._buffer)
            tipe = self._dalam_script[1]
            if tag == "style":
                for ref in refs_css(isi):
                    if url_layak(ref):
                        self.refs.append(("asset", ref))
            elif tipe == "application/ld+json":
                for url in cari_url_jsonld(isi):
                    if url_layak(url):
                        self.refs.append(("asset", url))
            self._dalam_script = None
            self._buffer = []


def cari_url_jsonld(teks):
    hasil = []
    try:
        data = json.loads(teks)
    except (ValueError, TypeError):
        return hasil

    def jalan(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k.lower() in ("image", "logo", "thumbnailurl") and \
                        isinstance(v, str):
                    hasil.append(v)
                elif k.lower() in ("image", "logo") and isinstance(v, dict) \
                        and isinstance(v.get("url"), str):
                    hasil.append(v["url"])
                else:
                    jalan(v)
        elif isinstance(node, list):
            for item in node:
                jalan(item)
    jalan(data)
    return hasil


class PenulisUlangHTML(html.parser.HTMLParser):
    """Mode tulis: bangun ulang HTML dengan referensi lokal.

    pemetaan: fungsi(raw_url, jenis) -> nilai atribut baru (atau raw bila
    tidak berubah). css_pemetaan: fungsi(teks_css) -> teks_css baru.
    """

    def __init__(self, pemetaan, css_pemetaan, safe_archive,
                 sisip_ikon=None):
        super().__init__(convert_charrefs=False)
        self.pemetaan, self.css_pemetaan = pemetaan, css_pemetaan
        self.safe = safe_archive
        self.sisip_ikon = sisip_ikon
        self.bagian = []
        self._buang_script = False
        self._dalam = None
        self._buffer = []
        self._ikon_disisipkan = False
        self._meta_disipkan = False

    # -- bantu
    def _atribut_baru(self, tag, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        baru = []
        for nama, nilai in attrs:
            kunci = nama.lower()
            if nilai is None:
                baru.append((nama, None))
                continue
            if tag == "link" and kunci == "href":
                rel = set(d.get("rel", "").lower().split())
                if url_layak(nilai):
                    if rel & REL_TIDAK_DIUNDUH:
                        nilai = self.pemetaan(nilai.strip(), "absolut")
                    else:
                        jenis = "manifest" if "manifest" in rel else "asset"
                        nilai = self.pemetaan(nilai.strip(), jenis)
            elif tag == "meta" and kunci == "content":
                meta_kunci = (d.get("property") or d.get("name") or "").lower()
                if meta_kunci in META_GAMBAR and url_layak(nilai):
                    nilai = self.pemetaan(nilai.strip(), "asset")
            elif tag == "form" and kunci == "action":
                nilai = "#" if self.safe else self.pemetaan(nilai.strip(), "form")
            elif kunci == "formaction":
                nilai = "#" if self.safe else self.pemetaan(nilai.strip(), "form")
            else:
                for atribut, jenis in ATRIBUT_REF.get(tag, []):
                    if kunci == atribut and nilai:
                        if jenis == "srcset":
                            nilai = ", ".join(
                                (self.pemetaan(u, "asset") +
                                 ((" " + desk) if desk else ""))
                                if url_layak(u) else
                                (u + ((" " + desk) if desk else ""))
                                for u, desk in parse_srcset(nilai))
                        elif url_layak(nilai):
                            nilai = self.pemetaan(nilai.strip(), jenis)
            if kunci == "style" and nilai:
                nilai = self.css_pemetaan(nilai)
            if kunci == "background" and url_layak(nilai):
                nilai = self.pemetaan(nilai.strip(), "asset")
            baru.append((nama, nilai))
        if self.safe and tag == "form":
            nama_ada = {k.lower() for k, _v in baru}
            if "action" not in nama_ada:
                baru.append(("action", "#"))
            baru.append(("onsubmit", "return false"))
            baru.append(("data-clone-dinonaktifkan", "true"))
        return baru

    @staticmethod
    def _render_tag(tag, attrs, tutup_sendiri=False):
        potong = ["<", tag]
        for nama, nilai in attrs:
            if nilai is None:
                potong.append(" " + nama)
            else:
                potong.append(' %s="%s"' % (nama, html.escape(nilai, quote=True)))
        potong.append("/>" if tutup_sendiri else ">")
        return "".join(potong)

    def _script_pelacak(self, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        return bool(d.get("src") and adalah_pelacak(d["src"]))

    def handle_starttag(self, tag, attrs):
        if tag == "base":
            return  # base asli akan merusak path relatif lokal
        if tag == "script" and self.safe and self._script_pelacak(attrs):
            self._buang_script = True
            self._dalam = ("script", "")
            self._buffer = []
            return
        self.bagian.append(self._render_tag(tag, self._atribut_baru(tag, attrs)))
        if tag == "head" and self.safe and not self._meta_disipkan:
            self.bagian.append('<meta name="robots" content="noindex,nofollow">')
            self._meta_disipkan = True
        if tag in ("script", "style"):
            d = {k.lower(): (v or "") for k, v in attrs}
            self._dalam = (tag, d.get("type", "").lower())
            self._buffer = []

    def handle_startendtag(self, tag, attrs):
        if tag == "base":
            return
        if tag == "script" and self.safe and self._script_pelacak(attrs):
            return
        self.bagian.append(
            self._render_tag(tag, self._atribut_baru(tag, attrs), True))

    def handle_endtag(self, tag):
        if self._dalam and tag == self._dalam[0]:
            isi = "".join(self._buffer)
            tipe = self._dalam[1]
            buang = self._buang_script
            if not buang and self.safe and tag == "script" and \
                    tipe in ("", "text/javascript", "application/javascript",
                             "module"):
                rendah = isi.lower()
                if any(p.lower() in rendah for p in POLA_PELACAK_INLINE):
                    buang = True
            if buang:
                # Hapus tag pembuka yang sudah terlanjur ditulis.
                for i in range(len(self.bagian) - 1, -1, -1):
                    if self.bagian[i].startswith("<script"):
                        del self.bagian[i]
                        break
            else:
                if tag == "style":
                    isi = self.css_pemetaan(isi)
                elif tipe == "application/ld+json":
                    isi = self.pemetaan(isi, "jsonld")
                elif tag == "script" and tipe in (
                        "", "text/javascript", "application/javascript",
                        "module"):
                    isi = tulis_ulang_js(
                        isi, lambda r: self.pemetaan(r, "asset"))
                self.bagian.append(isi)
                self.bagian.append("</%s>" % tag)
            self._dalam = None
            self._buffer = []
            self._buang_script = False
            return
        if tag == "head" and self.sisip_ikon and not self._ikon_disisipkan:
            self.bagian.append('<link rel="icon" href="%s">'
                               % html.escape(self.sisip_ikon, quote=True))
            self._ikon_disisipkan = True
        if tag == "base":
            return
        self.bagian.append("</%s>" % tag)

    def handle_data(self, data):
        if self._dalam:
            self._buffer.append(data)
        else:
            self.bagian.append(data)

    def handle_entityref(self, name):
        self.bagian.append("&%s;" % name)

    def handle_charref(self, name):
        self.bagian.append("&#%s;" % name)

    def handle_comment(self, data):
        if self._dalam:
            self._buffer.append("<!--%s-->" % data)
        else:
            def ganti(m):
                atribut, kutip, raw = m.group(1), m.group(2), m.group(3)
                if not url_layak(raw):
                    return m.group(0)
                jenis = "page" if atribut.lower() == "href" else "asset"
                return "%s=%s%s%s" % (atribut, kutip,
                                      self.pemetaan(raw.strip(), jenis),
                                      kutip)
            data = re.sub(r"(href|src|action)\s*=\s*(['\"])(.*?)\2",
                          ganti, data, flags=re.I)
            self.bagian.append("<!--%s-->" % data)

    def handle_decl(self, decl):
        self.bagian.append("<!%s>" % decl)

    def handle_pi(self, data):
        self.bagian.append("<?%s>" % data)

    def unknown_decl(self, data):
        self.bagian.append("<![%s]>" % data)


def tulis_ulang_css(teks, petakan_ref, kutip='"'):
    """petakan_ref(raw) -> raw baru. Menangani url() dan @import "...".

    kutip="'" dipakai untuk inline style agar tidak ter-escape jadi &quot;
    saat ditulis sebagai nilai atribut HTML.
    """
    def ganti_url(m):
        raw = m.group(2).strip()
        if not url_layak(raw):
            return m.group(0)
        return "url(%s%s%s)" % (kutip, petakan_ref(raw), kutip)
    teks = RE_URL_CSS.sub(ganti_url, teks)

    def ganti_import(m):
        raw = m.group(2).strip()
        if not url_layak(raw):
            return m.group(0)
        return "@import \"%s\"" % petakan_ref(raw)
    teks = re.sub(r"@import\s+(['\"])(.*?)\1", ganti_import, teks, flags=re.I)
    return teks


def tulis_ulang_js(teks, petakan_ref):
    """Ganti string aset absolut/root-relatif + sourceMappingURL.

    String relatif biasa di JS tidak disentuh: basis resolusinya adalah
    halaman yang memuat script, bukan file JS-nya, jadi menebak-nebak
    justru bisa merusak. Asetnya tetap diunduh dan dicatat di laporan.
    """
    def ganti(m):
        raw = m.group(1)
        if raw.startswith(("http://", "https://", "//", "/")):
            baru = petakan_ref(raw)
            if baru != raw:
                return m.group(0)[0] + baru + m.group(0)[-1]
        return m.group(0)
    teks = RE_STRING_ASET_JS.sub(ganti, teks)

    def ganti_map(m):
        raw = m.group(1)
        if raw.startswith("data:"):
            return m.group(0)
        return "sourceMappingURL=" + petakan_ref(raw)
    return RE_SOURCEMAP.sub(ganti_map, teks)


# ------------------------------------------------------------------- cloner
class Sumber:
    """Satu URL yang diunduh (halaman atau aset)."""
    __slots__ = ("url", "jenis", "kedalaman", "status", "isi", "content_type",
                 "error", "jalur", "basis_efektif", "punya_ikon", "dari_html")

    def __init__(self, url, jenis, kedalaman):
        self.url, self.jenis, self.kedalaman = url, jenis, kedalaman
        self.status, self.isi, self.content_type = None, b"", ""
        self.error, self.jalur = None, None
        self.basis_efektif, self.punya_ikon, self.dari_html = url, False, False

    @property
    def ok(self):
        return self.error is None and self.status is not None and \
            200 <= self.status < 300


class Cloner:
    def __init__(self, opsi):
        self.o = opsi
        self.fetcher = Fetcher(opsi.user_agent, opsi.timeout, opsi.retries,
                               opsi.delay, opsi.max_file_size)
        self.sumber = {}        # url ternormalisasi -> Sumber
        self.alias = {}         # url akhir redirect -> url kunci
        self.antre_halaman = []  # (url, kedalaman)
        self.antre_aset = []     # (url, jenis_hint, kedalaman)
        self.gagal = []          # {url, alasan}
        self.dilewati = []       # {url, alasan}
        self.pelacak = set()
        self.form_terdeteksi = []
        self.total_byte = 0
        self.host_utama = ""
        self.url_awal = ""
        self.ikon_favicon = None  # Sumber favicon.ico hasil probe
        self.referensi_luar_tersisa = set()
        self._kunci = threading.Lock()

    # ---------------------------------------------------------- antrean
    def _daftar(self, url, jenis, kedalaman):
        if url in self.sumber or url in self.alias:
            return None
        s = Sumber(url, jenis, kedalaman)
        self.sumber[url] = s
        return s

    def antrekan_halaman(self, url, kedalaman):
        if self.o.single_page and url != self.url_awal:
            return
        if kedalaman > self.o.max_depth:
            self.dilewati.append({"url": url, "alasan":
                                  "melebihi --max-depth %d" % self.o.max_depth})
            return
        if url in self.sumber or url in self.alias:
            return
        if not self.fetcher.boleh_robots(url, self.o.ignore_robots):
            self.dilewati.append({"url": url, "alasan": "dilarang robots.txt"})
            return
        self._daftar(url, "page", kedalaman)
        self.antre_halaman.append((url, kedalaman))

    def antrekan_aset(self, url, jenis_hint="asset", kedalaman=0):
        if url in self.sumber or url in self.alias:
            return
        if adalah_pelacak(url):
            self.pelacak.add(url)
            if self.o.safe_archive:
                self.dilewati.append({"url": url, "alasan":
                                      "pelacak dibuang (--safe-archive)"})
                return
        if self.o.same_host_only and host_dari(url) != self.host_utama:
            self.dilewati.append({"url": url, "alasan":
                                  "host eksternal (--same-host-only)"})
            self.referensi_luar_tersisa.add(url)
            return
        if not self.fetcher.boleh_robots(url, self.o.ignore_robots):
            self.dilewati.append({"url": url, "alasan": "dilarang robots.txt"})
            self.referensi_luar_tersisa.add(url)
            return
        self._daftar(url, jenis_hint, kedalaman)
        self.antre_aset.append((url, jenis_hint, kedalaman))

    # ------------------------------------------------------------ proses
    def _proses_refs(self, refs, basis, kedalaman_halaman):
        for jenis, raw in refs:
            absolut = urllib.parse.urljoin(basis, raw)
            skema = urllib.parse.urlsplit(absolut).scheme.lower()
            if skema not in ("http", "https"):
                continue
            url = normalisasi_url(absolut)
            host = host_dari(url)
            if jenis == "page":
                if host != self.host_utama:
                    continue  # link halaman eksternal tetap absolut
                if ekstensi_dari(url) in EKSTENSI_ASET:
                    self.antrekan_aset(url, "asset", kedalaman_halaman)
                else:
                    self.antrekan_halaman(url, kedalaman_halaman + 1)
            elif jenis == "page-or-asset":
                if host == self.host_utama and \
                        ekstensi_dari(url) not in EKSTENSI_ASET:
                    self.antrekan_aset(url, "page-or-asset",
                                       kedalaman_halaman + 1)
                else:
                    self.antrekan_aset(url, "asset", kedalaman_halaman)
            else:
                self.antrekan_aset(url, jenis, kedalaman_halaman)

    def _parse_halaman(self, s):
        teks = s.isi.decode("utf-8", "replace")
        pengumpul = PengumpulHTML()
        try:
            pengumpul.feed(teks)
            pengumpul.close()
        except Exception:
            pass  # HTML rusak: pakai yang sempat terkumpul
        if pengumpul.base_href:
            s.basis_efektif = urllib.parse.urljoin(s.url, pengumpul.base_href)
        s.punya_ikon = pengumpul.punya_ikon
        for action in pengumpul.form:
            self.form_terdeteksi.append({
                "halaman": s.url,
                "action": urllib.parse.urljoin(s.basis_efektif, action)
                if action else "(kosong)"})
        self._proses_refs(pengumpul.refs, s.basis_efektif, s.kedalaman)

    def _parse_aset(self, s):
        ct = (s.content_type or "").split(";")[0].strip().lower()
        ext = ekstensi_dari(s.url)
        if ct == "text/css" or ext == ".css":
            teks = s.isi.decode("utf-8", "replace")
            refs = [("asset", r) for r in refs_css(teks)]
            for m in RE_SOURCEMAP.finditer(teks):
                if not m.group(1).startswith("data:"):
                    refs.append(("asset", m.group(1)))
            self._proses_refs(refs, s.url, s.kedalaman)
        elif "javascript" in ct or ext in (".js", ".mjs"):
            teks = s.isi.decode("utf-8", "replace")
            self._proses_refs([("asset", r) for r in refs_js(teks)],
                              s.url, s.kedalaman)
        elif s.jenis == "manifest" or "manifest" in ct:
            try:
                data = json.loads(s.isi.decode("utf-8", "replace"))
            except ValueError:
                return
            refs = []
            for kunci in ("icons", "screenshots", "shortcuts"):
                for item in data.get(kunci, []) or []:
                    if isinstance(item, dict) and item.get("src"):
                        refs.append(("asset", item["src"]))
                    for sub in (item.get("icons", []) if isinstance(item, dict)
                                else []):
                        if isinstance(sub, dict) and sub.get("src"):
                            refs.append(("asset", sub["src"]))
            self._proses_refs(refs, s.url, s.kedalaman)

    def _unduh_batch(self, daftar):
        """daftar: [(url, ...)] -> unduh paralel, isi Sumber masing-masing."""
        if not daftar:
            return
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=max(1, self.o.concurrency)) as pool:
            masa_depan = {pool.submit(self.fetcher.ambil, url): url
                          for url, *_ in daftar}
            for fut in concurrent.futures.as_completed(masa_depan):
                url = masa_depan[fut]
                hasil = fut.result()
                s = self.sumber[url]
                s.status, s.content_type = hasil.status, hasil.content_type
                if hasil.error:
                    s.error = hasil.error
                    self.gagal.append({"url": url, "alasan": hasil.error})
                elif self.total_byte + len(hasil.isi) > self.o.max_total_size:
                    s.error = "melebihi batas --max-total-size"
                    self.gagal.append({"url": url, "alasan": s.error})
                else:
                    s.isi = hasil.isi
                    self.total_byte += len(hasil.isi)
                    if hasil.url_akhir != url:
                        self.alias[hasil.url_akhir] = url

    def jalankan(self, url_awal, html_awal=None):
        self.url_awal = normalisasi_url(url_awal)
        self.host_utama = host_dari(self.url_awal)
        awal = self._daftar(self.url_awal, "page", 0)
        if html_awal is not None:
            awal.isi = html_awal
            awal.status, awal.content_type = 200, "text/html"
            awal.dari_html = True
            self.total_byte += len(html_awal)
            self._parse_halaman(awal)
        else:
            if not self.fetcher.boleh_robots(self.url_awal,
                                             self.o.ignore_robots):
                awal.error = "dilarang robots.txt"
                self.gagal.append({"url": self.url_awal,
                                   "alasan": "dilarang robots.txt (pakai "
                                             "--ignore-robots --i-own-this-site "
                                             "hanya bila ini situsmu)"})
                return False
            self.antre_halaman.append((self.url_awal, 0))
        if self.o.sitemap and not self.o.single_page:
            self._dari_sitemap()
        halaman_diunduh = 1 if html_awal is not None else 0
        putaran = 0
        while (self.antre_halaman or self.antre_aset) and putaran < 200:
            putaran += 1
            if self.antre_halaman:
                batch, self.antre_halaman = self.antre_halaman, []
                boleh = []
                for url, ked in batch:
                    if halaman_diunduh >= self.o.max_pages:
                        self.dilewati.append({"url": url, "alasan":
                                              "melebihi --max-pages %d"
                                              % self.o.max_pages})
                        self.sumber[url].error = "dilewati: batas halaman"
                    else:
                        boleh.append((url, ked))
                        halaman_diunduh += 1
                self._unduh_batch(boleh)
                for url, _ked in boleh:
                    s = self.sumber[url]
                    if s.ok:
                        if "html" in (s.content_type or "") or \
                                ekstensi_dari(url) in EKSTENSI_HALAMAN or \
                                ekstensi_dari(url) == "":
                            s.jenis = "page"
                            self._parse_halaman(s)
                        else:
                            s.jenis = "asset"
                            self._parse_aset(s)
            if self.antre_aset:
                batch, self.antre_aset = self.antre_aset, []
                self._unduh_batch(batch)
                for url, hint, ked in batch:
                    s = self.sumber[url]
                    if not s.ok:
                        continue
                    if hint == "page-or-asset" and \
                            "html" in (s.content_type or ""):
                        if ked <= self.o.max_depth and not self.o.single_page:
                            s.jenis = "page"
                            halaman_diunduh += 1
                            self._parse_halaman(s)
                        else:
                            s.jenis = "page"
                    else:
                        if s.jenis == "page-or-asset":
                            s.jenis = "asset"
                        self._parse_aset(s)
        self._probe_favicon()
        return self.sumber[self.url_awal].ok

    def _dari_sitemap(self):
        asal = "%s://%s" % (urllib.parse.urlsplit(self.url_awal).scheme,
                            urllib.parse.urlsplit(self.url_awal).netloc)
        antre = [asal + "/sitemap.xml"]
        terlihat = set()
        while antre and len(terlihat) < 10:
            url = antre.pop(0)
            if url in terlihat:
                continue
            terlihat.add(url)
            hasil = self.fetcher.ambil(url)
            if hasil.error or hasil.status != 200:
                continue
            teks = hasil.isi.decode("utf-8", "replace")
            for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", teks):
                loc = html.unescape(loc.strip())
                if loc.endswith(".xml") or "sitemap" in loc:
                    antre.append(loc)
                elif host_dari(loc) == self.host_utama and \
                        ekstensi_dari(loc) not in EKSTENSI_ASET:
                    self.antrekan_halaman(normalisasi_url(loc), 1)

    def _probe_favicon(self):
        p = urllib.parse.urlsplit(self.url_awal)
        url = normalisasi_url("%s://%s/favicon.ico" % (p.scheme, p.netloc))
        if url in self.sumber:
            if self.sumber[url].ok:
                self.ikon_favicon = self.sumber[url]
            return
        if not self.fetcher.boleh_robots(url, self.o.ignore_robots):
            return
        hasil = self.fetcher.ambil(url)
        if hasil.error is None and hasil.status == 200 and hasil.isi:
            s = self._daftar(url, "asset", 0)
            s.status, s.isi, s.content_type = 200, hasil.isi, \
                hasil.content_type or "image/x-icon"
            self.total_byte += len(hasil.isi)
            self.ikon_favicon = s

    # -------------------------------------------------------------- tulis
    def _tetapkan_jalur(self):
        terpakai = {}  # jalur huruf-kecil -> url
        urutan = sorted(self.sumber.values(),
                        key=lambda s: (0 if s.jenis == "page" else 1, s.url))
        for s in urutan:
            if not s.ok:
                continue
            jalur = jalur_lokal(s.url, s.jenis, s.content_type,
                                self.host_utama)
            kunci = jalur.lower()
            if kunci in terpakai and terpakai[kunci] != s.url:
                batang, titik, ext = jalur.rpartition(".")
                jalur = ("%s-%s.%s" % (batang, hash_pendek(s.url), ext)
                         if titik else jalur + "-" + hash_pendek(s.url))
                kunci = jalur.lower()
            terpakai[kunci] = s.url
            s.jalur = jalur

    def _cari_sumber(self, url_ternormalisasi):
        if url_ternormalisasi in self.sumber:
            return self.sumber[url_ternormalisasi]
        kunci = self.alias.get(url_ternormalisasi)
        return self.sumber.get(kunci) if kunci else None

    def _petakan(self, dari_sumber):
        """Fungsi pemetaan referensi untuk satu file sumber."""
        def petakan(raw, jenis="asset"):
            if jenis == "jsonld":
                return self._tulis_ulang_jsonld(raw, dari_sumber)
            absolut = urllib.parse.urljoin(dari_sumber.basis_efektif
                                           if dari_sumber.jenis == "page"
                                           else dari_sumber.url, raw)
            p = urllib.parse.urlsplit(absolut)
            if p.scheme.lower() not in ("http", "https"):
                return raw
            if jenis == "absolut":
                return absolut
            target = self._cari_sumber(normalisasi_url(absolut))
            if target is not None and target.ok and target.jalur:
                rel = rel_dari(dari_sumber.jalur, target.jalur)
                if p.fragment:
                    rel += "#" + p.fragment
                return rel
            # Tidak ikut ter-clone: arahkan ke aslinya agar tetap berfungsi
            # saat online, dan catat sebagai referensi luar tersisa.
            if jenis in ("asset", "manifest", "page-or-asset"):
                self.referensi_luar_tersisa.add(normalisasi_url(absolut))
            return absolut
        return petakan

    def _tulis_ulang_jsonld(self, teks, dari_sumber):
        petakan = self._petakan(dari_sumber)
        for url in cari_url_jsonld(teks):
            if url_layak(url):
                baru = petakan(url, "asset")
                if baru != url:
                    teks = teks.replace(url, baru)
        return teks

    def tulis_hasil(self, folder):
        self._tetapkan_jalur()
        folder = pathlib.Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        waktu = datetime.datetime.now().astimezone().strftime(
            "%Y-%m-%d %H:%M %Z")
        for s in self.sumber.values():
            if not s.ok or not s.jalur:
                continue
            tujuan = folder / pathlib.PurePosixPath(s.jalur)
            # Proteksi path traversal (lapisan kedua setelah sanitasi).
            if folder.resolve() not in tujuan.resolve().parents and \
                    tujuan.resolve() != folder.resolve():
                self.gagal.append({"url": s.url,
                                   "alasan": "jalur lokal tidak aman"})
                continue
            tujuan.parent.mkdir(parents=True, exist_ok=True)
            ct = (s.content_type or "").split(";")[0].strip().lower()
            ext = ekstensi_dari(s.url)
            petakan = self._petakan(s)
            if s.jenis == "page" and ("html" in ct or s.dari_html):
                teks = s.isi.decode("utf-8", "replace")
                sisip = None
                if self.ikon_favicon is not None and not s.punya_ikon and \
                        self.ikon_favicon.jalur:
                    sisip = rel_dari(s.jalur, self.ikon_favicon.jalur)
                penulis = PenulisUlangHTML(
                    petakan,
                    lambda css: tulis_ulang_css(
                        css, lambda r: petakan(r, "asset"), kutip="'"),
                    self.o.safe_archive, sisip_ikon=sisip)
                try:
                    penulis.feed(teks)
                    penulis.close()
                    hasil = "".join(penulis.bagian)
                except Exception:
                    hasil = teks
                banner = ("<!-- Salinan offline dibuat %s dari %s oleh "
                          "website-cloner v%s. Backend/login/pembayaran "
                          "tidak ikut ter-clone. -->\n"
                          % (waktu, s.url, VERSI))
                if hasil.lstrip().lower().startswith("<!doctype"):
                    idx = hasil.find(">")
                    hasil = hasil[:idx + 1] + "\n" + banner + hasil[idx + 1:]
                else:
                    hasil = banner + hasil
                tujuan.write_text(hasil, encoding="utf-8")
            elif ct == "text/css" or ext == ".css":
                teks = s.isi.decode("utf-8", "replace")
                teks = tulis_ulang_css(teks, lambda r: petakan(r, "asset"))
                teks = RE_SOURCEMAP.sub(
                    lambda m: m.group(0) if m.group(1).startswith("data:")
                    else "sourceMappingURL=" + petakan(m.group(1), "asset"),
                    teks)
                tujuan.write_text(teks, encoding="utf-8")
            elif "javascript" in ct or ext in (".js", ".mjs"):
                teks = s.isi.decode("utf-8", "replace")
                teks = tulis_ulang_js(teks, lambda r: petakan(r, "asset"))
                tujuan.write_text(teks, encoding="utf-8")
            elif s.jenis == "manifest" or "manifest" in ct:
                try:
                    data = json.loads(s.isi.decode("utf-8", "replace"))
                    for kunci in ("icons", "screenshots", "shortcuts"):
                        for item in data.get(kunci, []) or []:
                            if isinstance(item, dict) and item.get("src") and \
                                    url_layak(item["src"]):
                                item["src"] = petakan(item["src"], "asset")
                    tujuan.write_text(json.dumps(data, indent=2,
                                                 ensure_ascii=False),
                                      encoding="utf-8")
                except ValueError:
                    tujuan.write_bytes(s.isi)
            else:
                tujuan.write_bytes(s.isi)
        return folder


def verifikasi_folder(folder):
    """Cek referensi lokal di HTML/CSS hasil clone benar-benar ada."""
    folder = pathlib.Path(folder)
    diperiksa, rusak = 0, []
    for berkas in sorted(folder.rglob("*")):
        if not berkas.is_file():
            continue
        rel = berkas.relative_to(folder).as_posix()
        refs = []
        if berkas.suffix.lower() in (".html", ".htm"):
            pengumpul = PengumpulHTML()
            try:
                pengumpul.feed(berkas.read_text(encoding="utf-8",
                                                errors="replace"))
                pengumpul.close()
            except Exception:
                pass
            refs = [raw for _j, raw in pengumpul.refs]
            teks = berkas.read_text(encoding="utf-8", errors="replace")
            refs += refs_css(teks)
        elif berkas.suffix.lower() == ".css":
            refs = refs_css(berkas.read_text(encoding="utf-8",
                                             errors="replace"))
        else:
            continue
        for raw in refs:
            raw = html.unescape(raw).strip().strip("'\"")
            if not url_layak(raw):
                continue
            p = urllib.parse.urlsplit(raw)
            if p.scheme or p.netloc:
                continue  # absolut ke luar: bukan tanggung jawab lokal
            jalur = urllib.parse.unquote(p.path)
            if not jalur:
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
    return {"diperiksa": diperiksa, "rusak": rusak}


def buat_laporan(cloner, folder, mulai, opsi):
    folder = pathlib.Path(folder)
    halaman = [s for s in cloner.sumber.values()
               if s.ok and s.jenis == "page"]
    aset = [s for s in cloner.sumber.values() if s.ok and s.jenis != "page"]
    per_tipe = {}
    for s in aset:
        tipe = kelompok_tipe(s.content_type, s.url)
        per_tipe.setdefault(tipe, {"jumlah": 0, "byte": 0})
        per_tipe[tipe]["jumlah"] += 1
        per_tipe[tipe]["byte"] += len(s.isi)
    verif = verifikasi_folder(folder)
    laporan = {
        "alat": "website-cloner",
        "versi": VERSI,
        "sumber": cloner.url_awal,
        "host": cloner.host_utama,
        "waktu_mulai": mulai.isoformat(timespec="seconds"),
        "durasi_detik": round(time.monotonic() - opsi._t0, 2),
        "opsi": {
            "max_depth": opsi.max_depth, "max_pages": opsi.max_pages,
            "single_page": opsi.single_page, "sitemap": opsi.sitemap,
            "same_host_only": opsi.same_host_only,
            "safe_archive": opsi.safe_archive,
            "ignore_robots": opsi.ignore_robots,
            "from_html": bool(opsi.from_html),
        },
        "ringkasan": {
            "halaman": len(halaman),
            "aset": len(aset),
            "total_byte": cloner.total_byte,
            "gagal": len(cloner.gagal),
            "dilewati": len(cloner.dilewati),
        },
        "aset_per_tipe": per_tipe,
        "halaman_terclone": [
            {"url": s.url, "file": s.jalur, "byte": len(s.isi)}
            for s in sorted(halaman, key=lambda x: x.url)],
        "kegagalan": cloner.gagal,
        "dilewati": cloner.dilewati,
        "referensi_eksternal_tersisa": sorted(
            cloner.referensi_luar_tersisa),
        "pelacak_terdeteksi": sorted(cloner.pelacak),
        "form_terdeteksi": cloner.form_terdeteksi,
        "catatan_robots": cloner.fetcher.catatan_robots,
        "verifikasi_link_lokal": verif,
        "batasan": [
            "Backend, database, login, pembayaran, dan realtime tidak "
            "ter-clone (tidak pernah dikirim ke browser).",
            "Halaman di balik login/paywall tidak diambil.",
            "String aset relatif di dalam JavaScript tidak ditulis ulang "
            "(basis resolusinya halaman, bukan file JS); asetnya tetap "
            "diunduh.",
        ],
    }
    (folder / "clone-report.json").write_text(
        json.dumps(laporan, indent=2, ensure_ascii=False), encoding="utf-8")

    def kb(n):
        return "%.1f KB" % (n / 1024) if n < 1024 * 1024 else \
            "%.2f MB" % (n / 1024 / 1024)

    baris = [
        "# Laporan Clone Website", "",
        "- **Sumber:** %s" % cloner.url_awal,
        "- **Waktu:** %s" % mulai.strftime("%Y-%m-%d %H:%M %Z"),
        "- **Alat:** website-cloner v%s" % VERSI,
        "- **Hasil:** %d halaman, %d aset, total %s"
        % (len(halaman), len(aset), kb(cloner.total_byte)),
        "- **Gagal:** %d, **dilewati:** %d"
        % (len(cloner.gagal), len(cloner.dilewati)),
        "- **Verifikasi link lokal:** %d diperiksa, %d rusak"
        % (verif["diperiksa"], len(verif["rusak"])), "",
        "## Aset per tipe", "",
        "| Tipe | Jumlah | Ukuran |", "|---|---:|---:|",
    ]
    for tipe in sorted(per_tipe):
        baris.append("| %s | %d | %s |" % (tipe, per_tipe[tipe]["jumlah"],
                                           kb(per_tipe[tipe]["byte"])))
    baris += ["", "## Halaman ter-clone", ""]
    for s in sorted(halaman, key=lambda x: x.url):
        baris.append("- `%s` <- %s" % (s.jalur, s.url))
    if cloner.gagal:
        baris += ["", "## Kegagalan", ""]
        baris += ["- %s — %s" % (g["url"], g["alasan"]) for g in cloner.gagal]
    if cloner.dilewati:
        baris += ["", "## Dilewati", ""]
        baris += ["- %s — %s" % (g["url"], g["alasan"])
                  for g in cloner.dilewati]
    if cloner.referensi_luar_tersisa:
        baris += ["", "## Referensi eksternal tersisa", "",
                  "Referensi ini tetap menunjuk ke internet (gagal diunduh, "
                  "dilarang robots.txt, atau --same-host-only):", ""]
        baris += ["- %s" % u for u in sorted(cloner.referensi_luar_tersisa)]
    if cloner.pelacak:
        baris += ["", "## Pelacak terdeteksi", ""]
        baris += ["- %s" % u for u in sorted(cloner.pelacak)]
        if opsi.safe_archive:
            baris.append("\nPelacak di atas dibuang dari hasil "
                         "(--safe-archive).")
    if cloner.form_terdeteksi:
        baris += ["", "## Form terdeteksi", ""]
        baris += ["- di %s -> action %s" % (f["halaman"], f["action"])
                  for f in cloner.form_terdeteksi]
        if opsi.safe_archive:
            baris.append("\nSemua form dinonaktifkan (--safe-archive).")
    if verif["rusak"]:
        baris += ["", "## Link lokal rusak", ""]
        baris += ["- di `%s`: %s" % (r["dari"], r["referensi"])
                  for r in verif["rusak"]]
    baris += ["", "## Batasan jujur", "",
              "- Backend, database, login, pembayaran, dan fitur realtime "
              "TIDAK ikut ter-clone; yang tersalin hanya sisi klien "
              "(tampilan + aset).",
              "- Form dan API tetap menunjuk server asli (atau dinonaktifkan "
              "bila --safe-archive).",
              "- Periksa lisensi/hak cipta sebelum memakai ulang aset situs "
              "orang lain.", ""]
    (folder / "LAPORAN-CLONE.md").write_text("\n".join(baris),
                                             encoding="utf-8")

    manifest = {}
    for berkas in sorted(folder.rglob("*")):
        if berkas.is_file() and berkas.name != "manifest-sha256.json":
            manifest[berkas.relative_to(folder).as_posix()] = {
                "sha256": hashlib.sha256(berkas.read_bytes()).hexdigest(),
                "byte": berkas.stat().st_size,
            }
    (folder / "manifest-sha256.json").write_text(
        json.dumps({"sumber": cloner.url_awal, "file": manifest},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    return laporan


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        prog="clone.py",
        description="Clone tampilan website + asetnya jadi salinan offline "
                    "(Python stdlib saja). Pakai hanya untuk situs milikmu "
                    "sendiri / berizin / berlisensi terbuka / belajar lokal.")
    ap.add_argument("url", nargs="?", help="URL website yang akan di-clone")
    ap.add_argument("-o", "--output", default="",
                    help="folder hasil (default: clone-<host>)")
    ap.add_argument("--max-depth", type=int, default=3,
                    help="kedalaman crawl halaman (default 3)")
    ap.add_argument("--max-pages", type=int, default=50,
                    help="maksimum halaman diunduh (default 50)")
    ap.add_argument("--single-page", action="store_true",
                    help="hanya halaman awal + asetnya, tanpa crawl")
    ap.add_argument("--sitemap", action="store_true",
                    help="tambah halaman dari sitemap.xml")
    ap.add_argument("--same-host-only", action="store_true",
                    help="jangan unduh aset dari host lain (CDN/font/gambar)")
    ap.add_argument("--safe-archive", action="store_true",
                    help="arsip aman: nonaktifkan form, buang pelacak, "
                         "tambah meta robots noindex")
    ap.add_argument("--zip", action="store_true",
                    help="hasil akhir juga dibuatkan file .zip")
    ap.add_argument("--from-html", default="",
                    help="file HTML hasil render browser (untuk SPA)")
    ap.add_argument("--base-url", default="",
                    help="URL asal HTML render (wajib bersama --from-html "
                         "bila URL tidak diberikan)")
    ap.add_argument("--concurrency", type=int, default=8,
                    help="unduhan paralel (default 8)")
    ap.add_argument("--retries", type=int, default=2,
                    help="percobaan ulang per file (default 2)")
    ap.add_argument("--timeout", type=float, default=20,
                    help="timeout per request detik (default 20)")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="jeda minimum antar request per host, detik "
                         "(default 0; naikkan untuk situs kecil)")
    ap.add_argument("--max-file-size", type=float, default=50,
                    help="batas ukuran per file dalam MB (default 50)")
    ap.add_argument("--max-total-size", type=float, default=500,
                    help="batas total unduhan dalam MB (default 500)")
    ap.add_argument("--user-agent", default=UA_DEFAULT,
                    help="User-Agent yang dipakai")
    ap.add_argument("--ignore-robots", action="store_true",
                    help="abaikan robots.txt (hanya boleh bersama "
                         "--i-own-this-site)")
    ap.add_argument("--i-own-this-site", action="store_true",
                    help="pernyataan bahwa situs ini milikmu / kamu berhak "
                         "penuh atasnya")
    ap.add_argument("--timpa", action="store_true",
                    help="izinkan folder hasil yang sudah berisi")
    ap.add_argument("--versi", action="version",
                    version="website-cloner %s" % VERSI)
    args = ap.parse_args(argv)
    args.max_file_size = int(args.max_file_size * 1024 * 1024)
    args.max_total_size = int(args.max_total_size * 1024 * 1024)
    return args


def main(argv=None):
    opsi = parse_args(argv)
    opsi._t0 = time.monotonic()
    if opsi.ignore_robots and not opsi.i_own_this_site:
        print("Ditolak: --ignore-robots hanya boleh dipakai bersama "
              "--i-own-this-site (situs milikmu sendiri).", file=sys.stderr)
        return 2
    url_awal = opsi.url or opsi.base_url
    html_awal = None
    if opsi.from_html:
        berkas = pathlib.Path(opsi.from_html)
        if not berkas.is_file():
            print("File --from-html tidak ditemukan: %s" % berkas,
                  file=sys.stderr)
            return 2
        if not url_awal:
            print("--from-html butuh --base-url (URL asal halaman render).",
                  file=sys.stderr)
            return 2
        html_awal = berkas.read_bytes()
    if not url_awal:
        print("Berikan URL website, contoh: python3 clone.py "
              "https://contoh.com/ -o hasil", file=sys.stderr)
        return 2
    if not re.match(r"^https?://", url_awal):
        url_awal = "https://" + url_awal
    host = host_dari(normalisasi_url(url_awal))
    folder = pathlib.Path(opsi.output or ("clone-" + host))
    if folder.exists() and any(folder.iterdir()) and not opsi.timpa:
        print("Folder hasil sudah berisi: %s (pakai --timpa atau -o lain)"
              % folder, file=sys.stderr)
        return 2
    mulai = datetime.datetime.now().astimezone()
    print("Clone %s -> %s ..." % (url_awal, folder))
    cloner = Cloner(opsi)
    berhasil = cloner.jalankan(url_awal, html_awal)
    cloner.tulis_hasil(folder)
    laporan = buat_laporan(cloner, folder, mulai, opsi)
    if opsi.zip:
        zip_path = folder.with_suffix(".zip") if folder.suffix else \
            pathlib.Path(str(folder) + ".zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for berkas in sorted(folder.rglob("*")):
                if berkas.is_file():
                    z.write(berkas, berkas.relative_to(folder.parent)
                            if folder.parent != pathlib.Path(".") else
                            pathlib.Path(folder.name) /
                            berkas.relative_to(folder))
        print("Zip dibuat: %s" % zip_path)
    r = laporan["ringkasan"]
    verif = laporan["verifikasi_link_lokal"]
    print("\nSelesai: %d halaman, %d aset, %.1f KB total."
          % (r["halaman"], r["aset"], r["total_byte"] / 1024))
    print("Gagal: %d, dilewati: %d, link lokal rusak: %d dari %d diperiksa."
          % (r["gagal"], r["dilewati"], len(verif["rusak"]),
             verif["diperiksa"]))
    if laporan["pelacak_terdeteksi"]:
        print("Pelacak terdeteksi: %d%s"
              % (len(laporan["pelacak_terdeteksi"]),
                 " (dibuang)" if opsi.safe_archive else
                 " (pakai --safe-archive untuk membuang)"))
    if laporan["form_terdeteksi"]:
        print("Form terdeteksi: %d%s"
              % (len(laporan["form_terdeteksi"]),
                 " (dinonaktifkan)" if opsi.safe_archive else
                 " (tetap menunjuk server asli)"))
    print("Laporan: %s" % (folder / "LAPORAN-CLONE.md"))
    if not berhasil:
        print("\nGAGAL: halaman awal tidak berhasil diunduh. "
              "Lihat laporan untuk alasannya.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

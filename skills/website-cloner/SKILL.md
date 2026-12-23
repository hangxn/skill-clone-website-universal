---
name: website-cloner
description: "Clone, mirror, backup, or migrate a website's full front-end source and assets (HTML, CSS, JS, images, fonts, video) into a working offline copy with rewritten local links, a clone report, and link verification. Use when the user asks to clone/download/copy/mirror a website, save a site offline, back up their own site before redesign or migration, capture a landing page's assets, or rebuild a page's look. Handles static sites directly and SPA/JS-rendered sites via browser-rendered HTML. Python 3.9+ stdlib only. Only for sites the user owns, has written permission for, open-licensed sites, or local learning; never for phishing, bypassing login/paywall/CAPTCHA, or harvesting credentials."
license: MIT
compatibility: Python 3.9+ (standard library only, no pip install). Optional Playwright/Puppeteer for SPA rendering.
metadata:
  author: hangxn
  version: "1.0.0"
---

# Website Cloner

Clone tampilan website secara full source sisi klien: HTML, CSS (termasuk
rantai `@import`), JavaScript, gambar (termasuk `srcset`/lazy-load), font,
video/audio, ikon, manifest, sourcemap, dan aset CDN eksternal — lalu tulis
ulang semua referensi jadi path relatif lokal supaya hasilnya bisa dibuka
offline, lengkap dengan laporan dan verifikasi link.

Script inti ada di folder skill ini (path relatif terhadap folder skill):

- `scripts/clone.py` — crawler + pengunduh aset + penulis ulang referensi.
- `scripts/verifikasi.py` — periksa referensi lokal hasil clone utuh/tidak.

## Gerbang izin (wajib, sebelum apa pun)

Clone hanya boleh bila salah satu ini benar:

1. Situs milik user sendiri (termasuk staging/dev miliknya).
2. User punya izin tertulis dari pemilik situs.
3. Situs berlisensi terbuka yang mengizinkan penyalinan.
4. Belajar/analisis lokal pribadi, hasil tidak dipublikasikan ulang
   seolah milik sendiri.

Tolak dan jelaskan singkat bila tujuannya: phishing/meniru halaman login,
bypass login/paywall/CAPTCHA/proteksi bot, memanen kredensial atau data
pribadi, atau mempublikasikan ulang karya orang lain sebagai milik sendiri.
Jangan pernah memasukkan kredensial user ke script, dan jangan meng-clone
halaman di balik login. Detail: `references/keamanan-izin-hak-cipta.md`.

Bila kepemilikan tidak jelas dan user ingin hasil yang bisa dipublikasikan,
tawarkan jalur **clean-room rebuild**: pelajari struktur/tampilan sebagai
referensi, lalu bangun ulang dengan kode dan aset sendiri (lihat
`references/strategi-clone.md`).

## Batas yang tidak bisa di-clone (sampaikan jujur)

Yang tersalin hanya yang dikirim ke browser. Ini **tidak** ikut dan tidak
bisa diambil dari sisi klien: backend/server code, database, sistem login
dan sesi, pembayaran/checkout sungguhan, API privat, fitur realtime
(WebSocket), dan konten personal per pengguna. Form hasil clone tetap
menunjuk server asli (atau dinonaktifkan dengan `--safe-archive`). Jangan
pernah mengklaim hasil clone "100% sama persis" — klaim yang benar:
tampilan + aset sisi klien, terverifikasi link lokalnya.

## Pohon keputusan

1. **Situs statis / server-rendered** (HTML langsung berisi konten):
   jalankan `clone.py` langsung. Ini jalur default.
2. **SPA / JS-rendered** (React/Vue/Angular, HTML awal hampir kosong,
   konten muncul setelah JS jalan): render dulu dengan browser
   (Playwright/Puppeteer), simpan DOM hasil render, lalu
   `clone.py --from-html render.html --base-url <url>`.
   Langkah persis: `references/spa-dan-render.md`.
3. **Satu halaman saja** (landing page): tambah `--single-page`.
4. **Situs besar / banyak halaman**: naikkan `--max-pages`/`--max-depth`
   bertahap, tambah `--sitemap`, pakai `--delay 0.5` agar sopan.
5. **Arsip aman untuk dibagikan/dipelajari**: `--safe-archive`
   (form mati, pelacak dibuang, `noindex`).
6. **Hak cipta tidak jelas, mau dipublikasikan**: clean-room rebuild,
   bukan clone aset.

## Langkah kerja agent

1. Konfirmasi URL, kepemilikan/izin (gerbang di atas), dan cakupan:
   satu halaman atau seluruh situs, perlu arsip aman atau tidak.
2. Cek Python: `python3 --version` (Windows: `py --version`). Butuh 3.9+.
3. Jalankan clone (perintah di bawah). Mulai konservatif:
   `--max-pages 50 --max-depth 3` adalah default yang aman.
4. Baca `LAPORAN-CLONE.md` di folder hasil: halaman/aset terunduh,
   kegagalan, referensi eksternal tersisa, pelacak, form.
5. Jalankan `verifikasi.py` pada folder hasil; perbaiki/laporkan link rusak.
6. Verifikasi visual: screenshot situs asli vs hasil clone (desktop +
   mobile), bandingkan. Panduan: `references/verifikasi-visual.md`.
7. Laporkan ke user: lokasi hasil, jumlah halaman/aset/ukuran, yang gagal
   atau tersisa eksternal, dan batasan (backend dll) dengan jujur.
   Jangan menyatakan sukses bila halaman awal gagal diunduh.

## Perintah persis

```bash
# Clone situs (crawl same-host, aset eksternal ikut agar offline penuh)
python3 scripts/clone.py https://contoh.com/ -o hasil-clone

# Satu halaman saja + arsip aman + zip
python3 scripts/clone.py https://contoh.com/landing -o hasil --single-page --safe-archive --zip

# Situs besar, sopan ke server
python3 scripts/clone.py https://contoh.com/ -o hasil --sitemap --max-pages 200 --max-depth 4 --delay 0.5

# SPA: HTML hasil render browser sebagai halaman awal
python3 scripts/clone.py --from-html render.html --base-url https://contoh.com/ -o hasil

# Hanya aset host sendiri (CDN/font eksternal tetap online)
python3 scripts/clone.py https://contoh.com/ -o hasil --same-host-only

# Verifikasi hasil
python3 scripts/verifikasi.py hasil-clone
```

Di Windows ganti `python3` dengan `py` bila perlu. Opsi lengkap:
`python3 scripts/clone.py --help`. Yang penting:

| Opsi | Fungsi |
|---|---|
| `--max-depth N` / `--max-pages N` | batas crawl (default 3 / 50) |
| `--single-page` | tanpa crawl, halaman awal + asetnya |
| `--sitemap` | tambah halaman dari `sitemap.xml` |
| `--same-host-only` | jangan unduh aset host lain |
| `--safe-archive` | form mati, pelacak dibuang, meta `noindex` |
| `--zip` | hasil juga dizip |
| `--from-html FILE --base-url URL` | halaman awal dari render browser (SPA) |
| `--delay DETIK` | jeda antar request per host (kesopanan) |
| `--max-file-size MB` / `--max-total-size MB` | batas ukuran (50 / 500) |
| `--ignore-robots --i-own-this-site` | abaikan robots.txt, khusus situs sendiri |
| `--timpa` | izinkan folder hasil yang sudah berisi |

`robots.txt` dihormati secara default. `--ignore-robots` ditolak script
kecuali digabung `--i-own-this-site`; jangan pakai kombinasi itu untuk
situs orang lain.

## Struktur output

```text
hasil-clone/
  index.html              halaman awal (referensi sudah relatif lokal)
  halaman-lain/index.html halaman ter-crawl, struktur direktori dipertahankan
  css/ js/ img/ fonts/    aset host utama di root
  _eksternal/<host>/...   aset CDN/host lain
  clone-report.json       laporan mesin (gagal, dilewati, pelacak, form)
  LAPORAN-CLONE.md        laporan manusia (Bahasa Indonesia)
  manifest-sha256.json    hash SHA-256 tiap file
```

Buka `index.html` langsung, atau sajikan lokal untuk hasil paling setia:
`python3 -m http.server -d hasil-clone 8000` lalu buka
`http://localhost:8000`. (Beberapa browser membatasi `file://` untuk
module script/fetch; server lokal menghindari itu.)

## Apa yang ditemukan & ditulis ulang script

`link` stylesheet/icon/manifest/preload, `script`, `img` src+srcset+
`data-src` (lazy-load), `picture/source`, `video/audio/track/poster`,
`iframe/embed/object` same-host, meta `og:image`/`twitter:image`, JSON-LD
image/logo, `<base href>`, inline style + blok `<style>`, CSS `@import` +
`url()` rekursif, sourcemap CSS/JS, string aset di JavaScript,
`manifest.json` icons, dan `/favicon.ico`. Link halaman internal yang ikut
ter-clone ditulis relatif; yang tidak ikut tetap absolut ke aslinya.
Query string jadi hash pendek di nama file; nama file diamankan untuk
Windows (reserved name, karakter ilegal, tabrakan case, path traversal).

## Troubleshooting cepat

| Gejala | Penyebab & tindakan |
|---|---|
| Halaman hasil kosong/kerangka saja | SPA. Render dulu, pakai `--from-html` (`references/spa-dan-render.md`) |
| Banyak aset gagal 403 | Proteksi bot/CDN. Coba `--delay 1`, `--user-agent` browser asli milik user; bila tetap, hormati — jangan bypass proteksi |
| Gambar dari JS tidak muncul offline | String aset relatif di JS tidak ditulis ulang (basisnya halaman). Cek `referensi_eksternal_tersisa` di laporan |
| Font/ikon hilang | Mungkin dilarang robots.txt host CDN; cek bagian Dilewati di laporan |
| Link lokal rusak menurut verifikasi | Aset gagal diunduh; lihat Kegagalan di laporan, naikkan `--retries`/`--timeout` |
| Folder hasil ditolak | Sudah berisi; pakai `-o` lain atau `--timpa` |
| Situs lambat/kena rate-limit | Naikkan `--delay`, turunkan `--concurrency` |

Detail lengkap: `references/troubleshooting.md`.

## Referensi

- `references/strategi-clone.md` — clone.py vs wget vs HTTrack vs
  SingleFile vs Playwright, kapan pakai yang mana, clean-room rebuild.
- `references/spa-dan-render.md` — capture DOM ter-render langkah persis.
- `references/keamanan-izin-hak-cipta.md` — gerbang izin & hak cipta.
- `references/troubleshooting.md` — diagnosis kegagalan.
- `references/verifikasi-visual.md` — screenshot banding & checklist.

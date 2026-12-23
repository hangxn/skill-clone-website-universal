# Troubleshooting Clone Website

Mulai selalu dari `LAPORAN-CLONE.md` di folder hasil: bagian Kegagalan,
Dilewati, dan Referensi eksternal tersisa menunjukkan persis apa yang
kurang dan kenapa. Lalu `python3 scripts/verifikasi.py <folder>`.

## Halaman hasil kosong / hanya kerangka + spinner

Penyebab: SPA/JS-rendered. HTML mentah memang kosong.
Tindakan: render dengan Playwright/Puppeteer lalu `--from-html`
(lihat `spa-dan-render.md`). Cek cepat: `curl -s URL | head -c 2000`.

## Konten ada tapi gambar/font hilang

Kemungkinan, urut dari yang paling sering:

1. Aset dilarang `robots.txt` host-nya (sering CDN/font). Cek bagian
   Dilewati. Untuk situs sendiri: `--ignore-robots --i-own-this-site`.
   Untuk situs orang lain: hormati, laporkan sebagai referensi eksternal.
2. Aset dimuat JS dari string relatif — asetnya terunduh tapi string di
   JS tidak ditulis ulang (basis resolusi JS adalah halaman). Cek
   `referensi_eksternal_tersisa` di `clone-report.json`; sajikan hasil
   lewat server lokal dari root folder agar path root-relatif ketemu,
   atau perbaiki string JS manual ke path lokal.
3. Lazy-load yang baru jalan saat scroll/interaksi. Render + scroll
   (spa-dan-render.md), atau pastikan `data-src` tertangkap (sudah
   ditangani script; cek di HTML hasil).
4. `--same-host-only` aktif padahal aset di CDN. Jalankan ulang tanpa itu.

## Banyak 403 / 429

Proteksi bot atau rate-limit. Tindakan sopan: `--delay 1 --concurrency 4`,
naikkan `--retries`. Boleh memakai `--user-agent` browser asli user untuk
situsnya sendiri. Bila situs orang lain tetap memblokir, berhenti dan
laporkan — jangan mengakali proteksi (rotasi IP, solver CAPTCHA, dll).

## Halaman tertentu tidak ikut ter-crawl

- Melebihi `--max-depth`/`--max-pages` → naikkan bertahap.
- Link hanya muncul setelah JS jalan → render halaman awal / `--sitemap`.
- URL beda host (subdomain) → crawl hanya same-host persis; clone
  subdomain sebagai target terpisah. `www` vs tanpa `www` dianggap host
  berbeda bila tidak redirect.
- Dilarang robots.txt → lihat bagian Dilewati di laporan.

## Tampilan berantakan padahal file lengkap

- Dibuka via `file://`: module script, fetch JSON, dan font tertentu
  diblokir browser. Sajikan lokal:
  `python3 -m http.server -d hasil-clone 8000`.
- CSS-in-JS (styled-components/emotion) menyuntik style saat runtime;
  tanpa JS aplikasi berjalan, style hilang. Render DOM menangkap
  `<style>` hasil suntikan; pakai jalur `--from-html`.
- Service worker lama di browser user menyajikan versi lama: buka di
  jendela incognito / hard-reload.

## Form tidak bekerja / login tidak bisa

Memang begitu: backend tidak ter-clone. Form menunjuk server asli
(butuh internet + server hidup) atau mati total dengan `--safe-archive`.
Untuk fungsi penuh user butuh backend-nya sendiri; sampaikan sejak awal.

## File raksasa / clone tidak selesai

- Naikkan batas sadar risiko: `--max-file-size 200 --max-total-size 2000`
  (MB), atau sebaliknya turunkan untuk melewati video besar.
- Video streaming (HLS `.m3u8`/DASH) tidak diunduh utuh; yang tersalin
  hanya playlist-nya. Itu batas alat ini; laporkan.
- Situs sangat besar: pecah per bagian (clone subpath satu per satu
  dengan `--single-page`/depth kecil) atau pakai sitemap + max-pages
  bertahap.

## Nama file berubah / ada hash di nama

Disengaja: query string (`?v=2`) jadi hash pendek agar varian tidak
tabrakan; karakter ilegal Windows diganti `-`; nama reserved (`CON`,
`AUX`, …) diberi `_`; tabrakan huruf besar/kecil diberi hash. Referensi
di HTML/CSS sudah menunjuk nama baru, jadi tidak perlu diperbaiki manual.

## Exit code

- `0` halaman awal berhasil (kegagalan sebagian tetap dicatat di laporan).
- `1` halaman awal gagal total — baca alasannya di laporan/terminal.
- `2` kesalahan pemakaian (URL kosong, folder hasil berisi tanpa
  `--timpa`, `--ignore-robots` tanpa `--i-own-this-site`).

## Masih gagal?

Kumpulkan: URL, perintah persis, `clone-report.json`, dan output
verifikasi. Coba bandingkan dengan `wget --mirror` untuk situs statis
sebagai pembanding diagnosis (strategi-clone.md). Jangan mengklaim
berhasil tanpa bukti verifikasi + screenshot banding.

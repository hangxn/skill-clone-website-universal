# Verifikasi Visual: Asli vs Hasil Clone

Link utuh menurut `verifikasi.py` belum berarti tampilan setia. Selalu
bandingkan screenshot situs asli dan hasil clone sebelum menyatakan
selesai ke user.

## Cara ambil screenshot banding

Sajikan hasil clone lokal dulu (jangan `file://`):

```bash
python3 -m http.server -d hasil-clone 8000
# hasil clone: http://localhost:8000
```

Dengan Playwright (atau browser agent yang tersedia):

```python
from playwright.sync_api import sync_playwright

pasangan = [
    ("asli", "https://contoh.com/"),
    ("clone", "http://localhost:8000/"),
]
with sync_playwright() as p:
    browser = p.chromium.launch()
    for nama, url in pasangan:
        for label, lebar, tinggi in [("desktop", 1440, 900),
                                     ("mobile", 390, 844)]:
            page = browser.new_page(viewport={"width": lebar,
                                              "height": tinggi})
            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(1000)
            page.screenshot(path="shot-%s-%s.png" % (nama, label),
                            full_page=True)
            page.close()
    browser.close()
```

Tanpa Playwright: buka kedua URL di browser, screenshot manual pada
lebar jendela yang sama, termasuk mode perangkat mobile di devtools.

## Checklist kesetiaan

Periksa desktop **dan** mobile, halaman awal + 1-2 halaman penting:

- [ ] Layout sama: posisi header/nav/hero/footer, tidak ada kolom runtuh.
- [ ] Font sama (bukan fallback serif/sans bawaan) — font hilang adalah
      kegagalan paling sering dan paling terlihat.
- [ ] Gambar tampil semua, tidak ada ikon broken-image, ukuran tidak
      melar (srcset terpilih benar).
- [ ] Warna/gradien/shadow sama; ikon (SVG/font icon) muncul.
- [ ] Video poster tampil; video bisa diputar bila file ikut terunduh.
- [ ] Menu mobile/hamburger dan dropdown berfungsi (JS lokal jalan).
- [ ] Link internal berpindah ke halaman clone, bukan ke situs asli
      (kecuali yang memang tidak ikut ter-crawl — cek laporan).
- [ ] Tidak ada banner cookie/pelacak yang mengganggu di arsip aman.
- [ ] Scroll sampai bawah: section lazy-load muncul, tidak ada area
      kosong bekas konten API.
- [ ] Console browser bersih dari error 404 aset lokal
      (error API/analytics eksternal dicatat, bukan disembunyikan).

## Menilai perbedaan

- **Wajar & laporkan apa adanya**: data live berbeda (harga, stok,
  tanggal), konten personal, iklan/pelacak absen di `--safe-archive`,
  animasi yang berhenti di frame akhir.
- **Harus diperbaiki**: font/gambar hilang, layout runtuh, link lokal
  rusak, halaman kosong. Lihat `troubleshooting.md`.
- **Di luar kemampuan clone**: login, checkout, pencarian server-side,
  realtime. Sampaikan sebagai batas, bukan kegagalan diam-diam.

## Laporan ke user

Sertakan: screenshot banding (atau ringkasan perbedaan), hasil
`verifikasi.py` (diperiksa/rusak), jumlah halaman/aset/ukuran dari
`LAPORAN-CLONE.md`, referensi eksternal tersisa, dan batasan backend.
Klaim yang jujur: "tampilan + aset sisi klien ter-clone dan terverifikasi"
— bukan "100% sama persis".

# Clone SPA / Situs JS-Rendered

Situs React/Vue/Angular/Svelte mengirim HTML yang hampir kosong; konten
dibangun JavaScript di browser. Meng-clone HTML mentahnya menghasilkan
kerangka kosong. Solusinya: render dengan browser sungguhan, simpan DOM
hasil render, lalu biarkan `clone.py` mengunduh + menulis ulang asetnya.

## Langkah persis (Playwright, Python)

```bash
pip install playwright
playwright install chromium
```

```python
# render.py - simpan DOM ter-render satu halaman
import sys
from playwright.sync_api import sync_playwright

url, keluar = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(url, wait_until="networkidle", timeout=60000)
    # Scroll bertahap agar lazy-load (gambar/section) terpicu.
    page.evaluate("""async () => {
        await new Promise(r => {
            let y = 0;
            const t = setInterval(() => {
                window.scrollBy(0, 600); y += 600;
                if (y >= document.body.scrollHeight) { clearInterval(t); r(); }
            }, 250);
        });
        window.scrollTo(0, 0);
    }""")
    page.wait_for_timeout(1500)          # beri waktu animasi/fetch akhir
    page.wait_for_load_state("networkidle")
    html = page.content()                # DOM setelah JS jalan
    open(keluar, "w", encoding="utf-8").write(html)
    browser.close()
print("tersimpan:", keluar)
```

```bash
python3 render.py https://contoh.com/ render.html
python3 scripts/clone.py --from-html render.html \
    --base-url https://contoh.com/ -o hasil-clone
python3 scripts/verifikasi.py hasil-clone
```

`--base-url` wajib: itu alamat asal HTML render, dipakai menyelesaikan
URL relatif dan menentukan host utama. Tanpa `--single-page`, link
same-host di halaman render tetap di-crawl seperti biasa (halaman
berikutnya diambil mentah; untuk SPA multi-route, render tiap route
penting satu per satu lalu clone masing-masing, atau terima bahwa route
lain adalah kerangka yang sama).

## Alternatif Puppeteer (Node)

```js
// render.mjs
import puppeteer from "puppeteer";
import { writeFileSync } from "fs";
const [url, keluar] = process.argv.slice(2);
const browser = await puppeteer.launch();
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });
await page.evaluate(async () => {
  await new Promise(r => {
    let y = 0;
    const t = setInterval(() => {
      window.scrollBy(0, 600); y += 600;
      if (y >= document.body.scrollHeight) { clearInterval(t); r(); }
    }, 250);
  });
  window.scrollTo(0, 0);
});
await new Promise(r => setTimeout(r, 1500));
writeFileSync(keluar, await page.content());
await browser.close();
```

## Tips agar hasil setia

- **Tunggu network idle**, bukan sekadar `load`: data API dan font sering
  datang belakangan.
- **Scroll sampai bawah** untuk lazy-load; sebagian situs baru memuat
  gambar saat terlihat (`data-src` ditangani clone.py, tapi `src` yang
  diganti JS saat scroll hanya ada di DOM ter-render).
- **Viewport berpengaruh**: situs responsif bisa memuat aset berbeda di
  mobile. Untuk arsip desktop pakai 1440px; catat pilihan ini di laporan
  ke user.
- **Animasi masuk (fade/slide on scroll)** bisa meninggalkan elemen
  `opacity:0` di DOM. Scroll penuh biasanya memicunya; bila masih ada
  yang transparan, tambahkan waktu tunggu atau nonaktifkan animasi via
  `page.emulate_media(reduced_motion="reduce")`.
- **Cookie banner/modal**: tutup dulu sebelum capture bila mengganggu
  (`page.click` tombol terima), atau hapus node-nya dari DOM sebelum
  `page.content()`. Jangan menerima persetujuan atas nama user untuk
  situs yang bukan miliknya.
- **Halaman di balik login**: berhenti. Skill ini tidak meng-clone area
  login, dan kredensial tidak boleh dimasukkan ke script render.
- **Konten dari API**: yang tersimpan adalah tampilan sesaatnya. Saat
  dibuka offline, JS aplikasi akan mencoba fetch API lagi dan bisa
  mengosongkan konten. Untuk arsip tampilan murni, pertimbangkan
  `--safe-archive` dan/atau menghapus bundle JS aplikasi dari hasil
  (DOM ter-render + CSS sudah cukup menampilkan halaman statisnya) —
  sampaikan trade-off ini ke user.

## Verifikasi

Screenshot halaman asli dan hasil clone pada viewport sama, bandingkan
(lihat `verifikasi-visual.md`). Jalankan `verifikasi.py`; referensi
eksternal tersisa biasanya API/analytics — wajar, laporkan apa adanya.

# Kontribusi

Terima kasih sudah mau membantu. Repo ini kecil dan fokus: satu skill
clone website yang jujur soal batasnya dan aman dipakai.

## Aturan main

- **Tanpa dependensi baru.** `clone.py`, `verifikasi.py`, dan `pasang.py`
  harus tetap Python 3.9+ standard library saja.
- **Dokumentasi Bahasa Indonesia.** Istilah teknis (crawl, render, asset)
  boleh tetap Inggris.
- **Jujur soal batas.** Jangan menambah klaim "100% sama persis" atau
  menyembunyikan kegagalan; kegagalan harus masuk laporan.
- **Gerbang izin tidak bisa dilonggarkan.** Tidak ada fitur bypass
  login/paywall/CAPTCHA/proteksi bot, panen kredensial, atau mode
  phishing, dalam bentuk apa pun.
- **Sopan ke server.** Default harus menghormati robots.txt dan tidak
  membebani situs orang lain.

## Cara kontribusi

1. Fork, buat branch, ubah seperlunya.
2. Tambah/ubah tes di `tests/test_clone.py` untuk perilaku baru
   (fixture lokal, tanpa akses internet).
3. Jalankan tes sampai hijau:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Uji manual minimal: clone `https://example.com/` dan jalankan
   `verifikasi.py` pada hasilnya.
5. Catat perubahan di `CHANGELOG.md` (bagian "Belum dirilis").
6. Buka pull request dengan ringkasan + bukti hasil tes.

## Laporan bug

Sertakan: URL (bila boleh dibagikan), perintah persis, `clone-report.json`,
output `verifikasi.py`, versi Python, dan OS. Jangan sertakan kredensial
atau data pribadi.

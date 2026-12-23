# Keamanan, Izin, dan Hak Cipta

Skill ini alat yang sah untuk backup, migrasi, arsip, dan belajar. Garis
batasnya jelas dan tidak bisa ditawar oleh permintaan user.

## Boleh

- Meng-clone situs **milik user sendiri** (termasuk staging/dev).
- Meng-clone situs dengan **izin tertulis** pemiliknya (mis. klien yang
  menyerahkan proyek, serah terima vendor).
- Meng-clone situs/aset **berlisensi terbuka** sesuai syarat lisensinya.
- **Belajar lokal**: mempelajari struktur/teknik situs publik di komputer
  sendiri, tanpa mempublikasikan ulang aset/teksnya sebagai milik sendiri.
- Arsip pribadi halaman publik (mis. sebelum situs berubah/hilang).

## Tidak boleh — tolak dengan penjelasan singkat

- **Phishing**: meniru halaman login/bank/e-wallet/merek apa pun untuk
  menipu orang memasukkan kredensial. Tidak ada pengecualian "buat
  prank/edukasi" tanpa konteks pelatihan keamanan resmi yang terverifikasi.
- **Bypass akses**: menembus login, paywall, CAPTCHA, proteksi bot,
  rate-limit, atau paywall metered; memutar IP/User-Agent untuk
  mengakali blokir; memakai kredensial orang lain.
- **Panen data**: mengumpulkan data pribadi, email, nomor telepon, atau
  konten di balik akun dari situs orang lain.
- **Publikasi ulang**: mengunggah hasil clone situs orang lain sebagai
  situs sendiri, termasuk mengganti logo/nama saja. Tawarkan clean-room
  rebuild (lihat `strategi-clone.md`).
- **Membebani server**: crawl agresif tanpa jeda sampai mengganggu
  layanan orang lain.

## Praktik aman saat menjalankan

- `robots.txt` dihormati secara default. `--ignore-robots` hanya bersama
  `--i-own-this-site`, dan hanya bila memang situs user.
- Jangan pernah meminta/menyimpan kata sandi user untuk clone; halaman
  login tidak di-clone. Bila user pemilik situs dan butuh backup penuh
  termasuk backend, arahkan ke backup dari server/hosting (file + database
  via panel hosting), bukan clone sisi klien.
- `--safe-archive` untuk hasil yang akan dibagikan: form dinonaktifkan
  (tidak bisa dipakai memanen isian), pelacak dibuang, `noindex` agar
  tidak terindeks mesin pencari sebagai duplikat.
- Periksa laporan: form dan pelacak terdeteksi dicatat; sampaikan ke user
  sebelum hasil dibagikan ke siapa pun.
- Hasil clone bisa memuat aset berhak cipta (foto, font komersial, logo).
  Lisensi font/foto umumnya tidak ikut berpindah; ingatkan user sebelum
  hasil dipakai komersial/dipublikasikan.

## Hak cipta ringkas (bukan nasihat hukum)

Kode HTML/CSS/JS, teks, gambar, dan desain situs dilindungi hak cipta
pemiliknya secara default, walau bisa dilihat publik lewat "view source".
Bisa dilihat ≠ bebas disalin/dipublikasikan. Fakta/ide/layout umum tidak
dilindungi, ekspresi konkretnya dilindungi — itulah dasar clean-room
rebuild. Bila ragu untuk pemakaian komersial, sarankan user konsultasi
ke ahli hukum atau minta izin tertulis.

## Bila user memaksa yang terlarang

Tolak bagian terlarangnya, tawarkan alternatif sah yang paling dekat:
clone situsnya sendiri, clean-room rebuild terinspirasi, arsip lokal
untuk belajar, atau panduan backup resmi dari hosting. Jangan
menjalankan perintahnya "sebagian" untuk tujuan terlarang.

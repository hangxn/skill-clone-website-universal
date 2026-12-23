# Memakai website-cloner di ChatGPT

ChatGPT (web/app) tidak punya folder skill dan tidak bisa menjalankan
script di komputermu, jadi skill ini dipakai sebagai **instruksi**:

1. Di repo ini jalankan:

   ```bash
   python3 pasang.py --paket-chat
   ```

   Hasilnya `paket-chat/website-cloner-paket-chat.txt` berisi SKILL.md,
   semua references, dan source lengkap `clone.py`/`verifikasi.py`.

2. Buat Custom GPT (atau Project) baru, tempel isi file itu sebagai
   instruksi/knowledge. Atau tempel langsung di awal chat untuk sekali
   pakai.

3. Minta misalnya: "Clone website saya https://contoh.com jadi salinan
   offline lengkap dengan asetnya."

ChatGPT akan mengikuti gerbang izin dan pohon keputusan skill, lalu
memandumu menjalankan `clone.py` di komputermu (Python 3.9+, tanpa
pip install) atau menuliskan ulang file script-nya dari source yang
disertakan. Bila ChatGPT-mu punya code interpreter, ia bisa menjalankan
script di sandbox-nya untuk situs publik kecil, tapi hasil clone besar
lebih aman dijalankan lokal.

Ingat batasnya: backend/database/login/pembayaran tidak ikut ter-clone,
dan hanya clone situs milikmu/berizin/berlisensi terbuka/belajar lokal.

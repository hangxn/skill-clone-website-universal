# Memakai website-cloner di Gemini Web & Claude.ai

Keduanya tidak punya folder skill seperti versi CLI-nya, jadi skill ini
dipakai sebagai **instruksi proyek**:

1. Di repo ini jalankan:

   ```bash
   python3 pasang.py --paket-chat
   ```

   Hasilnya `paket-chat/website-cloner-paket-chat.txt` berisi SKILL.md,
   semua references, dan source lengkap `clone.py`/`verifikasi.py`.

2. **Gemini web**: buat Gem baru, tempel isi file itu sebagai instruksi
   (atau unggah sebagai knowledge).
   **Claude.ai**: buat Project baru, unggah file itu ke project
   knowledge / tempel sebagai instruksi proyek.

3. Minta misalnya: "Clone website saya https://contoh.com jadi salinan
   offline lengkap dengan asetnya."

Agent akan mengikuti gerbang izin dan pohon keputusan skill, lalu
memandumu menjalankan `clone.py` di komputermu (Python 3.9+, tanpa
pip install). Untuk pemakaian berulang dengan terminal sungguhan,
pasang versi CLI-nya: `python3 pasang.py --agent gemini` (Gemini CLI)
atau `python3 pasang.py --agent claude` (Claude Code).

Ingat batasnya: backend/database/login/pembayaran tidak ikut ter-clone,
dan hanya clone situs milikmu/berizin/berlisensi terbuka/belajar lokal.

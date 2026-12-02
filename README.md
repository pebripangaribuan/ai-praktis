# AI Praktis — Bukti Uji

Repositori ini menyimpan **bukti uji nyata** di balik artikel-artikel blog
[AI Praktis](https://coba-aipraktis.blogspot.com/) — blog Bahasa Indonesia
tentang tools AI yang sudah dicoba langsung, bukan sekadar teori.

Setiap artikel di blog ini berangkat dari satu aturan: **kami mencobanya
sendiri dulu**, pakai versi gratisnya, sampai dapat hasil nyata. Script dan
data mentah hasil uji itu kami publikasikan di sini supaya pembaca bisa
memeriksa dan mengulang uji yang sama.

## Isi repositori

| Folder | Artikel | Isi |
| --- | --- | --- |
| `transkrip-audio/` | [Transkrip Audio Bahasa Indonesia Gratis: Uji faster-whisper](https://coba-aipraktis.blogspot.com/2026/12/transkrip-audio-bahasa-indonesia-gratis-faster-whisper.html) | Data hasil transkrip vo.mp3 Hujan Ikan (1.012 kata naskah, 1.000 kata hasil, 110 segmen, kemiripan 85,2%) |
| `foto-produk/` | [Foto Produk Bagus Pakai AI Gratis: Kami Uji 3 Tool](https://coba-aipraktis.blogspot.com/2026/12/foto-produk-bagus-pakai-ai-tanpa-fotografer.html) | Data hasil uji rembg (foto utuh vs crop) |
| `balas-chat-pelanggan/` | [DeepSeek vs GLM vs MiniMax: Balas Chat Pelanggan Toko](https://coba-aipraktis.blogspot.com/2026/12/deepseek-vs-glm-vs-minimax-balas-chat-pelanggan.html) | Script uji, script penilaian, dan 15 balasan lengkap + waktu, token, dan skor |

## Cara mengulang uji

- **Transkrip audio:** pasang Python + faster-whisper, jalankan model `tiny`
  dengan `language="id"`, `vad_filter=True`, `word_timestamps=True` pada file
  audio berbahasa Indonesia. Angka di artikel kami diukur pada audio narasi
  8 menit 39 detik (518,1 detik).
- **Foto produk:** pasang `rembg` (model `u2net`), potong foto rapat ke
  produk sebelum diproses — percobaan pada foto utuh gagal (kain dan sendok
  ikut terpotong).
- **Balas chat pelanggan:** jalankan `uji-chat-pelanggan.py` (butuh kunci API
  DeepSeek dan Dahl Inference — keduanya punya kuota gratis), lalu
  `beri-skor.py` untuk menilai balasan.

## Lisensi

Script dan data di repositori ini bebas dipakai untuk belajar dan mengulang
uji (MIT). Artikel blognya sendiri tetap milik AI Praktis.

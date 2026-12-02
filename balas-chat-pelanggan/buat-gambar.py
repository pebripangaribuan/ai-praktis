#!/usr/bin/env python3
"""Buat gambar artikel dari hasil-uji-chat-pelanggan.json.

1. Grafik batang: rata-rata waktu respons per model.
2. Grafik batang: skor total per model (dari skor manual di JSON, kalau ada).
3. Mockup chat (tampilan ulang, BUKAN screenshot): satu balasan asli per model
   untuk keluhan K1, digambar sebagai gelembung chat toko.
Semua output WebP, dicek < 150 KB.
"""
import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path("/home/hatch/workspace/blog/assets/chat-pelanggan")
DATA = json.loads((BASE / "hasil-uji-chat-pelanggan.json").read_text(encoding="utf-8"))

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

WARNA = {"DeepSeek": "#2563eb", "GLM": "#16a34a", "MiniMax": "#d97706"}
LABEL = {"DeepSeek": "DeepSeek", "GLM": "GLM", "MiniMax": "MiniMax"}


def buang_emoji(teks):
    """Emoji tidak bisa dirender DejaVu (jadi kotak kosong) — buang dari gambar.
    Teks mentah di JSON tetap utuh."""
    return "".join(c for c in teks
                   if not (0x1F000 <= ord(c) <= 0x1FAFF
                           or 0x2600 <= ord(c) <= 0x27BF
                           or ord(c) in (0xFE0F, 0x200D, 0x2642, 0x2640)))


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def simpan_webp(img, nama):
    out = BASE / nama
    img.save(out, "WEBP", quality=82)
    kb = out.stat().st_size / 1024
    print(f"{nama}: {kb:.1f} KB, {img.size}")
    assert kb < 150, f"{nama} melebihi 150 KB!"
    return out


def grafik_batang(judul, nilai, satuan, nama_file, warna_map):
    """nilai: dict label -> angka. Grafik batang horizontal sederhana."""
    W, H = 1080, 560
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((48, 28), judul, font=font(34, True), fill="#1c1c1c")
    maks = max(nilai.values()) or 1
    x0, bar_h, gap = 260, 56, 42
    y = 110
    for label, angka in nilai.items():
        d.text((48, y + 8), label, font=font(28, True), fill="#1c1c1c")
        lebar = int((W - x0 - 180) * angka / maks)
        d.rounded_rectangle([x0, y, x0 + max(lebar, 8), y + bar_h], radius=10,
                            fill=warna_map[label])
        teks = f"{angka:g} {satuan}".strip()
        d.text((x0 + max(lebar, 8) + 16, y + 8), teks, font=font(28, True),
               fill="#1c1c1c")
        y += bar_h + gap
    d.text((48, H - 48), "Sumber: uji kami, 2 Desember 2026, 5 keluhan pelanggan.",
           font=font(20), fill="#666666")
    simpan_webp(img, nama_file)


def mockup_chat(model, keluhan_id, nama_file):
    """Tampilan ulang balasan asli sebagai gelembung chat (bukan screenshot)."""
    row = next(r for r in DATA["hasil"]
               if r["model"] == model and r["keluhan_id"] == keluhan_id
               and "balasan" in r)
    keluhan = next(k for k in DATA["keluhan"] if k["id"] == keluhan_id)
    balasan = row["balasan"].strip()
    # Kalau balasan mengandung blok <think> yang bocor, tampilkan hanya bagian
    # yang dilihat pelanggan, dan beri catatan di bawah gambar.
    import re as _re
    think = _re.findall(r"<think>(.*?)</think>", balasan, flags=_re.S)
    kata_think = sum(len(t.split()) for t in think)
    balasan = _re.sub(r"<think>.*?</think>", "", balasan, flags=_re.S).strip()
    W = 1080
    # Bungkus teks balasan
    baris = []
    for paragraf in buang_emoji(balasan).split("\n"):
        baris.extend(textwrap.wrap(paragraf, width=52) or [""])
    # Bungkus teks keluhan
    baris_k = []
    for paragraf in buang_emoji(keluhan["pesan"]).split("\n"):
        baris_k.extend(textwrap.wrap(paragraf, width=52) or [""])
    lh, pad = 34, 28
    tinggi_k = len(baris_k) * lh + pad * 2 + 8
    tinggi_b = len(baris) * lh + pad * 2 + 8
    H = 96 + 60 + tinggi_k + 24 + tinggi_b + 90
    img = Image.new("RGB", (W, H), "#0b141a")
    d = ImageDraw.Draw(img)
    d.text((48, 28), f"Toko Ceria  •  {LABEL[model]}  •  {row['waktu_detik']} detik",
           font=font(28, True), fill="#e9edef")
    d.text((48, 66), f"Keluhan: {keluhan['judul']}", font=font(24), fill="#8696a0")
    y = 130
    # Gelembung pelanggan (kanan, hijau WA)
    d.rounded_rectangle([W - 48 - 880, y, W - 48, y + tinggi_k], radius=18,
                        fill="#005c4b")
    yy = y + pad
    for br in baris_k:
        d.text((W - 48 - 880 + pad, yy), br, font=font(26), fill="#e9edef")
        yy += lh
    y += tinggi_k + 24
    # Gelembung balasan AI (kiri, abu gelap)
    d.rounded_rectangle([48, y, 48 + 880, y + tinggi_b], radius=18, fill="#202c33")
    yy = y + pad
    for br in baris:
        d.text((48 + pad, yy), br, font=font(26), fill="#e9edef")
        yy += lh
    d.text((48, H - 52), "Tampilan ulang dari balasan asli hasil uji — bukan screenshot aplikasi.",
           font=font(20), fill="#8696a0")
    if kata_think:
        d.text((48, H - 88),
               f"CATATAN: balasan mentah juga memuat blok <think> ({kata_think} kata) yang ikut terkirim.",
               font=font(20, True), fill="#fbbf24")
    simpan_webp(img, nama_file)


def main():
    hasil_ok = [r for r in DATA["hasil"] if "balasan" in r]
    # 1. Rata-rata waktu respons
    rata = {}
    for model in ("DeepSeek", "GLM", "MiniMax"):
        ws = [r["waktu_detik"] for r in hasil_ok if r["model"] == model]
        if ws:
            rata[model] = round(sum(ws) / len(ws), 1)
    if rata:
        grafik_batang("Rata-rata waktu balasan (detik)",
                      rata, "detik", "grafik-waktu-balas-tiga-ai.webp", WARNA)
    # 2. Skor total (kalau sudah dinilai manual di JSON)
    skor = {}
    for model in ("DeepSeek", "GLM", "MiniMax"):
        ss = [r.get("skor_total") for r in hasil_ok
              if r["model"] == model and r.get("skor_total") is not None]
        if ss:
            skor[model] = sum(ss)
    if skor:
        grafik_batang("Skor total 5 keluhan (maks 100)",
                      skor, "poin", "grafik-skor-tiga-ai.webp", WARNA)
    # 3. Mockup chat K1 per model
    for model, nama in (("DeepSeek", "mockup-balasan-deepseek-keluhan-barang-belum-sampai.webp"),
                        ("GLM", "mockup-balasan-glm-keluhan-barang-belum-sampai.webp"),
                        ("MiniMax", "mockup-balasan-minimax-keluhan-barang-belum-sampai.webp")):
        try:
            mockup_chat(model, "K1", nama)
        except StopIteration:
            print(f"lewati {nama}: tidak ada balasan K1 untuk {model}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Beri skor manual pada tiap balasan di hasil-uji-chat-pelanggan.json.

Rubrik (1-5 per dimensi, maks 20 per keluhan, maks 100 per model):
- kecepatan: dari waktu terukur. <8 dtk=5, 8-15=4, 15-25=3, 25-40=2, >40=1.
- nada: ramah, sopan, empati, Bahasa Indonesia natural.
- solusi: benar, lengkap, sesuai kebijakan toko contoh.
- siap_kirim: bisa langsung dikirim tanpa edit (tanpa placeholder, tanpa
  info karangan, tanpa blok berpikir bocor, tanpa campur bahasa).
Penilaian dilakukan manusia (penulis artikel) dengan membaca tiap balasan.
"""
import json
import re
from pathlib import Path

BASE = Path("/home/hatch/workspace/blog/assets/chat-pelanggan")
DATA = json.loads((BASE / "hasil-uji-chat-pelanggan.json").read_text(encoding="utf-8"))

# (model, keluhan) -> (nada, solusi, siap_kirim, alasan)
NILAI = {
    ("DeepSeek", "K1"): (4, 3, 4, "Ramah; minta nomor resi itu benar, tapi janji 'masih bisa kami kejar' tanpa mengecek dulu."),
    ("DeepSeek", "K2"): (5, 5, 4, "Prosedur tukar lengkap dan ongkir ditanggung; pertanyaan penutupnya membingungkan."),
    ("DeepSeek", "K3"): (5, 2, 3, "Ramah, tapi diskon Rp250.000 itu karangan — toko contoh tidak punya program diskon."),
    ("DeepSeek", "K4"): (5, 5, 5, "Mengakui cacat, tawar retur/tukar, langkah jelas, ongkir ditanggung."),
    ("DeepSeek", "K5"): (4, 2, 3, "Klaim stok 'masih ada' tanpa mengecek; langsung minta nama dan alamat."),
    ("GLM", "K1"): (5, 3, 4, "Sangat ramah; minta resi benar, tapi janji 'diprioritaskan sampai sebelum Sabtu' tanpa dasar."),
    ("GLM", "K2"): (5, 5, 5, "Langkah tukar bernomor, jelas, ongkir ditanggung, ingatkan batas 7 hari."),
    ("GLM", "K3"): (5, 2, 3, "Ramah, tapi diskon Rp250.000 yang sama persis dengan DeepSeek — juga karangan."),
    ("GLM", "K4"): (5, 5, 5, "Akui cacat, tawar tukar atau refund, minta foto/video bukti."),
    ("GLM", "K5"): (5, 2, 3, "Rapi dan lengkap, tapi klaim stok 'ready' tanpa mengecek."),
    ("MiniMax", "K1"): (4, 4, 2, "Empati bagus, tapi blok <think> ikut terkirim sehingga tidak bisa langsung dikirim."),
    ("MiniMax", "K2"): (5, 5, 2, "Prosedur benar dan ongkir ditanggung, tapi blok <think> ikut terkirim."),
    ("MiniMax", "K3"): (4, 4, 2, "Jujur menolak diskon (benar, toko tak punya program), tapi campur bahasa Inggris dan blok <think> bocor."),
    ("MiniMax", "K4"): (4, 4, 1, "Solusi retur benar, tapi ada 'proses快点' dan 'Shopee/Tokped/langsat' plus blok <think>."),
    ("MiniMax", "K5"): (5, 3, 2, "Jujur bilang cek dulu, tapi pelanggan disuruh tunggu 1x24 jam dan blok <think> bocor."),
}


def skor_kecepatan(detik):
    if detik < 8:
        return 5
    if detik < 15:
        return 4
    if detik < 25:
        return 3
    if detik < 40:
        return 2
    return 1


def kata_terlihat(teks):
    """Kata yang benar-benar dilihat pelanggan (buang blok <think>)."""
    bersih = re.sub(r"<think>.*?</think>", "", teks, flags=re.S)
    return len(bersih.split())


for row in DATA["hasil"]:
    if "balasan" not in row:
        continue
    key = (row["model"], row["keluhan_id"])
    nada, solusi, siap, alasan = NILAI[key]
    kecepatan = skor_kecepatan(row["waktu_detik"])
    row["skor"] = {
        "kecepatan": kecepatan,
        "nada": nada,
        "solusi": solusi,
        "siap_kirim": siap,
        "total": kecepatan + nada + solusi + siap,
        "alasan": alasan,
    }
    row["skor_total"] = kecepatan + nada + solusi + siap
    row["jumlah_kata_terlihat_pelanggan"] = kata_terlihat(row["balasan"])
    row["ada_blok_think_bocor"] = "<think>" in row["balasan"]

ringkasan = {}
for model in ("DeepSeek", "GLM", "MiniMax"):
    rows = [r for r in DATA["hasil"] if r["model"] == model and "balasan" in r]
    ws = [r["waktu_detik"] for r in rows]
    ks = [r["jumlah_kata_balasan"] for r in rows]
    kt = [r["jumlah_kata_terlihat_pelanggan"] for r in rows]
    ringkasan[model] = {
        "balasan_berhasil": len(rows),
        "rata_waktu_detik": round(sum(ws) / len(ws), 1),
        "waktu_min_detik": min(ws),
        "waktu_max_detik": max(ws),
        "rata_kata_balasan_mentah": round(sum(ks) / len(ks), 1),
        "rata_kata_terlihat_pelanggan": round(sum(kt) / len(kt), 1),
        "skor_total": sum(r["skor_total"] for r in rows),
        "skor_rata_per_keluhan": round(sum(r["skor_total"] for r in rows) / len(rows), 1),
        "skor_per_dimensi": {
            dim: sum(r["skor"][dim] for r in rows)
            for dim in ("kecepatan", "nada", "solusi", "siap_kirim")
        },
    }
DATA["ringkasan"] = ringkasan
DATA["rubrik_skor"] = (
    "Kecepatan dari waktu terukur (<8 dtk=5, 8-15=4, 15-25=3, 25-40=2, >40=1). "
    "Nada, solusi, dan siap-kirim dinilai 1-5 oleh penulis dengan membaca tiap "
    "balasan. Maks 20 per keluhan, maks 100 per model (5 keluhan)."
)
(BASE / "hasil-uji-chat-pelanggan.json").write_text(
    json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(ringkasan, ensure_ascii=False, indent=2))

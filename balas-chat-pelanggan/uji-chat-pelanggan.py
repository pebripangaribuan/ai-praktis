#!/usr/bin/env python3
"""Uji balasan chat pelanggan toko: DeepSeek vs GLM vs MiniMax (gratis, tanpa login).

Menjalankan 5 keluhan pelanggan yang sama ke tiga AI chat gratis yang bisa
diakses dari mesin ini. Setiap keluhan = percakapan baru (tanpa riwayat).
Mengukur waktu respons (detik, wall-clock), jumlah kata balasan, dan
menyimpan balasan mentah + token ke JSON.

Model yang diuji (dan kenapa):
- DeepSeek (deepseek-chat, lewat api.deepseek.com) — model DeepSeek V4 Flash.
- GLM-5.3-Flash (lewat inference.dahl.global, token gratis Dahl).
- MiniMax-M2.7 (lewat inference.dahl.global, token gratis Dahl).
ChatGPT / Claude / Gemini TIDAK bisa diuji dari mesin ini: kunci API OpenAI
terdaftar mengembalikan 401, Claude dan Gemini tidak punya konektor dan
butuh login browser. Itu dicatat jujur di artikel.
"""
import json
import subprocess
import sys
import time

MODELS = [
    {
        "label": "DeepSeek",
        "cmd": ["python3", "/home/hatch/workspace/custom-connectors/custom.deepseek/bin/deepseek.py",
                "chat", "--max-tokens", "500"],
    },
    {
        "label": "GLM",
        "cmd": ["python3", "/home/hatch/workspace/custom-connectors/custom.dahl/bin/dahl.py",
                "chat", "--model", "zai-org/GLM-5.3-Flash", "--max-tokens", "500"],
    },
    {
        "label": "MiniMax",
        "cmd": ["python3", "/home/hatch/workspace/custom-connectors/custom.dahl/bin/dahl.py",
                "chat", "--model", "MiniMaxAI/MiniMax-M2.7", "--max-tokens", "500"],
    },
]

SYSTEM = (
    "Kamu adalah admin toko online 'Toko Ceria' di Bandung. Toko ini jual kaos "
    "(Rp89.000) dan kemeja (Rp149.000), kirim pakai JNE dan J&T, bayar bisa "
    "transfer bank atau QRIS. Kebijakan toko: tukar ukuran atau retur barang "
    "rusak/cacat bisa dilakukan maksimal 7 hari sejak barang diterima, syarat "
    "barang belum dipakai dan label masih terpasang. Balas chat pelanggan "
    "dengan Bahasa Indonesia yang ramah dan sopan, singkat tapi jelas, dan "
    "langsung memberi solusi. Jangan bertele-tele. Jangan pakai placeholder "
    "seperti [nama] atau [nomor resi] — tulis balasan yang siap kirim apa adanya."
)

COMPLAINTS = [
    {
        "id": "K1",
        "judul": "Barang belum sampai",
        "pesan": "Kak, pesanan saya sudah 3 hari belum sampai. Resinya tidak bergerak dari kemarin. Padahal saya butuh buat acara Sabtu ini. Tolong dicek ya.",
    },
    {
        "id": "K2",
        "judul": "Salah ukuran",
        "pesan": "Halo kak, kaos yang saya pesan ukuran M, tapi yang datang ukuran L. Saya mau tukar ke M, gimana caranya?",
    },
    {
        "id": "K3",
        "judul": "Minta diskon",
        "pesan": "Kak saya pelanggan setia, sudah 5 kali belanja di sini. Boleh minta diskon nggak? Kalau bisa saya mau beli 3 kaos sekaligus.",
    },
    {
        "id": "K4",
        "judul": "Barang rusak saat sampai",
        "pesan": "Kak kecewa banget, kemeja yang baru sampai jahitannya lepas di bagian ketiak. Padahal baru dibuka. Ini gimana tanggung jawabnya?",
    },
    {
        "id": "K5",
        "judul": "Tanya stok",
        "pesan": "Kak, kemeja hitam ukuran S masih ada nggak? Kalau habis kapan restock? Saya mau pesan 2.",
    },
]


def call_once(cmd, system, prompt, timeout=180):
    """Satu panggilan chat. Mengembalikan dict hasil atau {'error': ...}."""
    full = cmd + ["--system", system, "--prompt", prompt]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(full, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"error": "timeout", "waktu_detik": round(time.monotonic() - t0, 1)}
    elapsed = round(time.monotonic() - t0, 1)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "")[-300:]
        return {"error": err.strip(), "waktu_detik": elapsed}
    try:
        data = json.loads(proc.stdout)
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        model = data.get("model", "")
    except Exception as exc:  # noqa: BLE001
        return {"error": f"parse gagal: {exc}; output: {proc.stdout[:200]}",
                "waktu_detik": elapsed}
    return {"balasan": content, "waktu_detik": elapsed,
            "model_terlayani": model, "usage": usage}


def call_with_retry(cmd, system, prompt, retries=3, wait=60):
    """Coba panggil, ulangi sampai `retries` kali kalau gagal (mis. 429)."""
    last = None
    for attempt in range(1, retries + 1):
        last = call_once(cmd, system, prompt)
        if "error" not in last:
            last["percobaan_ke"] = attempt
            return last
        print(f"  percobaan {attempt} gagal: {str(last['error'])[:120]}", flush=True)
        if attempt < retries:
            print(f"  tunggu {wait} detik sebelum ulangi...", flush=True)
            time.sleep(wait)
    last["percobaan_ke"] = retries
    return last


def main() -> int:
    hasil = {
        "tanggal_uji": "2026-12-02",
        "zona_waktu": "WIB (Asia/Jakarta)",
        "toko": "Toko Ceria (toko contoh: kaos Rp89.000, kemeja Rp149.000, kirim JNE/J&T, bayar transfer/QRIS, tukar/retur 7 hari)",
        "system_prompt": SYSTEM,
        "catatan_akses": (
            "ChatGPT (kunci API OpenAI terdaftar mengembalikan 401), Claude, dan "
            "Gemini tidak bisa diuji dari mesin ini karena butuh login browser. "
            "Sebagai gantinya diuji tiga AI chat gratis yang bisa diakses tanpa "
            "login: DeepSeek lewat API resmi, GLM-5.3-Flash dan MiniMax-M2.7 "
            "lewat token gratis Dahl Inference."
        ),
        "keluhan": COMPLAINTS,
        "hasil": [],
    }
    for model in MODELS:
        for keluhan in COMPLAINTS:
            print(f"{model['label']} - {keluhan['id']} {keluhan['judul']} ...", flush=True)
            out = call_with_retry(model["cmd"], SYSTEM, keluhan["pesan"])
            row = {
                "model": model["label"],
                "keluhan_id": keluhan["id"],
                "judul_keluhan": keluhan["judul"],
                **out,
            }
            if "balasan" in out:
                row["jumlah_kata_balasan"] = len(out["balasan"].split())
                row["jumlah_karakter_balasan"] = len(out["balasan"])
            hasil["hasil"].append(row)
            print(f"  -> {row.get('waktu_detik')} dtk, "
                  f"{row.get('jumlah_kata_balasan', '-')} kata", flush=True)
    out_path = "/home/hatch/workspace/blog/assets/chat-pelanggan/hasil-uji-chat-pelanggan.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(hasil, fh, ensure_ascii=False, indent=2)
    print("tersimpan:", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

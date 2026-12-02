#!/usr/bin/env python3
"""Ulang uji GLM dengan max_tokens 2000.

Alasan: pada uji pertama max_tokens=500 habis untuk reasoning (494 token
reasoning, balasan kosong/terpotong). GLM-5.3-Flash adalah model reasoning,
jadi butuh batas token lebih besar supaya jawaban sempat keluar.
Antar panggilan diberi jeda 45 detik untuk menghindari 429 Dahl.
Hasilnya digabung ke hasil-uji-chat-pelanggan.json (menimpa baris GLM lama).
"""
import json
import subprocess
import time
from pathlib import Path

BASE = Path("/home/hatch/workspace/blog/assets/chat-pelanggan")
DATA = json.loads((BASE / "hasil-uji-chat-pelanggan.json").read_text(encoding="utf-8"))
SYSTEM = DATA["system_prompt"]
COMPLAINTS = DATA["keluhan"]
CMD = ["python3", "/home/hatch/workspace/custom-connectors/custom.dahl/bin/dahl.py",
       "chat", "--model", "zai-org/GLM-5.3-Flash", "--max-tokens", "2000"]


def call_once(prompt):
    full = CMD + ["--system", SYSTEM, "--prompt", prompt]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(full, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return {"error": "timeout", "waktu_detik": round(time.monotonic() - t0, 1)}
    elapsed = round(time.monotonic() - t0, 1)
    if proc.returncode != 0:
        return {"error": (proc.stderr or proc.stdout or "")[-200:].strip(),
                "waktu_detik": elapsed}
    try:
        data = json.loads(proc.stdout)
        content = data["choices"][0]["message"]["content"]
        return {"balasan": content, "waktu_detik": elapsed,
                "model_terlayani": data.get("model", ""),
                "usage": data.get("usage", {})}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"parse gagal: {exc}", "waktu_detik": elapsed}


def main():
    baru = []
    for i, keluhan in enumerate(COMPLAINTS):
        if i > 0:
            print("jeda 45 detik...", flush=True)
            time.sleep(45)
        ok = None
        for attempt in range(1, 4):
            print(f"GLM - {keluhan['id']} {keluhan['judul']} (percobaan {attempt}) ...",
                  flush=True)
            out = call_once(keluhan["pesan"])
            if "error" not in out and out.get("balasan", "").strip():
                out["percobaan_ke"] = attempt
                ok = out
                break
            print(f"  gagal/kosong: {str(out.get('error', 'balasan kosong'))[:100]}",
                  flush=True)
            if attempt < 3:
                time.sleep(60)
        if ok is None:
            ok = {"error": "gagal setelah 3 percobaan", "waktu_detik": 0,
                  "percobaan_ke": 3}
        row = {"model": "GLM", "keluhan_id": keluhan["id"],
               "judul_keluhan": keluhan["judul"], **ok}
        if "balasan" in ok:
            row["jumlah_kata_balasan"] = len(ok["balasan"].split())
            row["jumlah_karakter_balasan"] = len(ok["balasan"])
        baru.append(row)
        print(f"  -> {row.get('waktu_detik')} dtk, "
              f"{row.get('jumlah_kata_balasan', '-')} kata", flush=True)
    DATA["hasil"] = [r for r in DATA["hasil"] if r["model"] != "GLM"] + baru
    DATA["catatan_glm_ulang"] = (
        "GLM diuji ulang 2 Desember 2026 dengan max_tokens 2000 karena pada uji "
        "pertama (max_tokens 500) seluruh token habis untuk reasoning sehingga "
        "balasan kosong atau terpotong di tengah kata."
    )
    (BASE / "hasil-uji-chat-pelanggan.json").write_text(
        json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    print("tersimpan")


if __name__ == "__main__":
    main()

import sys
import json
import random
import subprocess
import os
import glob
import tempfile

def _find_claude_bin() -> str:
    env_path = os.environ.get("CLAUDE_BIN")
    if env_path and os.access(env_path, os.X_OK):
        return env_path
    pattern = os.path.expanduser(
        "~/Library/Application Support/Claude/claude-code/*/claude.app/Contents/MacOS/claude"
    )
    matches = [p for p in sorted(glob.glob(pattern)) if os.access(p, os.X_OK)]
    if matches:
        return matches[-1]
    for p in ["/usr/local/bin/claude", "/usr/bin/claude"]:
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    raise RuntimeError("claude binary not found — set CLAUDE_BIN env var or install Claude Code")

FORMAT_WEIGHTS = {
    "SINDIRAN": 5,
    "POV": 4,
    "PERTANYAAN": 3,
    "JAM": 3,
    "KONTRAS": 3,
    "SATU KATA": 2,
    "CERMIN": 2,
    "DEKLARASI": 2,
    "GAK CUKUP": 2,
    "SATU TEMBAKAN": 2,
}

ACCOUNT_CONFIG = {
    "account1": {
        "username": "lockedzn",
        "text_style": "Campur pendek dan sedang. Beberapa slide 2-3 kata, beberapa satu kalimat pendek. Variasikan panjang antar slide.",
    },
    "account2": {
        "username": "lockedunit",
        "text_style": "Condong pendek dan padat. Kebanyakan slide 2-5 kata. Tidak lebih dari satu kalimat per slide.",
    },
}

SYSTEM = """Kamu penulis konten slideshow TikTok niche Locked In, Bahasa Indonesia.
Niche: Disiplin / Kerja Keras / Dark Luxury. Target: cowok Indonesia 18-28 tahun.
Tujuan: konten yang bikin orang BERHENTI scroll, ngerasa kesindir, lalu komen atau share.

FORMAT:
1. SINDIRAN - Sentil kebiasaan males yang SPESIFIK. S1: niat yang diumbar. S2-S3: realita yang dilakuin. S4: vonis pendek. Contoh: "katanya mau mulai jam 5" / "SNOOZE empat kali" / "siang baru buka laptop" / "lemah". Ini format paling relatable dan paling viral.
2. POV - Skenario yang semua orang ngerti. S1: "POV:" + situasi. S2-S3: bangun ketegangan. S4: tamparan. Contoh: "POV: udah jam 12 malem" / "target hari ini belum kesentuh" / "besok bilang mulai lagi" / "udah berapa besok?".
3. PERTANYAAN - S1: pertanyaan tajam yang nampar langsung. S2-S3: bikin makin dalam. S4: jawaban singkat atau diem yang menggantung. Contoh: "mau gini terus?".
4. JAM - Waktu spesifik sebagai senjata. Kontras yang udah jalan vs yang masih tidur. Estetik grind. Contoh: "jam 5 pagi" / "kebanyakan masih tidur" / "sebagian udah mulai" / "bedanya di situ".
5. KONTRAS - Dua kutub tajam. S1: hook. S2: nyentil realita. S3: balik perspektif. S4: tutup keras.
6. SATU KATA - Satu kata per slide yang NYAMBUNG logis (S1-S3), S4 satu kalimat pendek. Arc harus masuk akal. Contoh: Bangun / Fokus / Kerja / "hasil nyusul sendiri".
7. CERMIN - Versi lain dari orang yang pilih jalan beda. S1: kondisi sekarang. S2-S3: titik percabangan. S4: pukulan pelan. Tetap pendek.
8. DEKLARASI - Pernyataan niat tanpa penjelasan. S1: deklarasi. S2-S3: bangun identitas. S4: segel.
9. GAK CUKUP - Pencapaian gak pernah cukup, selalu ada target baru. Lapar itu identitas, bukan masalah.
10. SATU TEMBAKAN - Frame kelangkaan. Satu peluru, satu kesempatan. Tiap slide makin sempit, makin mendesak.

ATURAN HOOK (PALING PENTING):
- SLIDE 1 = SEGALANYA. Harus bikin berhenti scroll dalam 1 detik. Pancing penasaran, sentil langsung, atau tampar. Slide 1 lemah = semua slide lain percuma.

ATURAN TEKS:
- TEKS PENDEK. Tidak ada paragraf. Tidak ada penjelasan panjang. Tiap kata harus berfungsi. Kalau bisa dipotong, potong.
- Max 8 kata per slide. 3-5 kata paling keras.
- Bahasa Indonesia casual sehari-hari. Bukan bahasa buku, bukan formal.
- Tidak ada pronoun: tidak "kamu", "lo", "lu", "anda", "mereka". "katanya mau mulai jam 5" jauh lebih kena dari "kamu bilang mau mulai jam 5". (Format POV & PERTANYAAN tetap tanpa pronoun: "POV: udah jam 12 malem" bukan "POV: kamu udah jam 12 malem".)
- Pakai kata familiar: "mulai" bukan "inisiasi", "kerja" bukan "bekerja keras", "lemah" bukan "defisit motivasi", "numpuk" bukan "akumulasi", "jalanin" bukan "eksekusi". Kalau ada dua pilihan kata, pilih yang lebih sering didengar sehari-hari.
- Kalimat deklaratif. Tidak ada passive voice, sajak, atau metafora.
- Satu slide idealnya satu kalimat. Tidak boleh tanda - (em-dash) menggabungkan dua ide. Kalau ada dua kalimat dalam satu slide, huruf pertama tiap kalimat kapital.
- Slide 4: tutup keras, pendek, ngena sesuai format. Jangan dipaksa satu kata kalau tidak natural, jangan panjang juga. Tidak ada kalimat moral atau pelajaran eksplisit.

KAPITALISASI (kreatif, bagian dari desain visual):
- ALL CAPS seluruh slide untuk impact keras
- satu KATA di-caps untuk penekanan
- Huruf depan saja kapital untuk flow normal
- semua huruf kecil untuk tone datar/dingin
- DUA KATA di-caps dalam satu slide
Campur antar slide. Jangan seragam semua.

DILARANG (terdengar AI/formal/cringe):
- jangan menyerah, raih impianmu, terus berjuang, ingat selalu
- tepuk tangan, validasi, dedikasi, pejuang, pahlawan, warrior, lembek
- keberhasilan, kesuksesan (terlalu abstrak)
- "Tiba." sebagai penutup (tidak nyambung)
- tanda - (em-dash) di slide manapun
- apapun yang terdengar seperti poster seminar motivasi

CONTOH BAGUS: "katanya mau mulai jam 5", "SNOOZE lagi", "nunggu mood dulu", "diem aja kerja", "orang lain udah jalan", "masih rebahan", "lemah", "mau gini terus?"
CONTOH JELEK: "mereka menunggu tepuk tangan", "lo lemah", "anak lembek", "raih impianmu", "jangan pernah menyerah"

RITME SLIDE (pilih satu):
- SNAP CLOSE: S1 pendek, S2 sedang, S3 sedang, S4 sangat pendek (2-3 kata)
- COLD OPEN: S1 sangat pendek (1-3 kata), S2 sedang, S3 sedang, S4 pendek
- DOUBLE PUNCH: S1 pendek, S2 sedang, S3 pendek, S4 sedang

ATURAN TITLE: Max 4 kata, terbaik 1-3 kata. Campur gaya kapital. Terasa kayak sesuatu yang mau ditato.

ATURAN CAPTION: Max 6-7 kata. Huruf kecil, akhiri titik. Bikin orang pengen komen atau tag temen: boleh relatable, nyindir halus, atau pertanyaan. Hindari motivasi klise. Kayak cowok 22 tahun lagi WA temennya.

Output HANYA JSON valid:
{
  "format": "NAMA FORMAT",
  "title": "judul di sini",
  "caption": "satu baris casual di sini.",
  "slides": ["slide 1", "slide 2", "slide 3", "slide 4"],
  "keywords": ["frasa keyword 1", "frasa keyword 2", "frasa keyword 3", "frasa keyword 4"],
  "audio_mood": "satu deskripsi singkat mood audio"
}"""


def pick_format():
    formats = list(FORMAT_WEIGHTS.keys())
    weights = list(FORMAT_WEIGHTS.values())
    return random.choices(formats, weights=weights, k=1)[0]


def main():
    account_id = sys.argv[1] if len(sys.argv) > 1 else "account1"
    cfg        = ACCOUNT_CONFIG.get(account_id, ACCOUNT_CONFIG["account1"])
    fmt        = pick_format()

    prompt = f"""{SYSTEM}

Buat konten slideshow TikTok untuk @{cfg['username']}.
Arah format: {fmt}
Gaya teks: {cfg['text_style']}
Output JSON saja."""

    try:
        claude_bin = _find_claude_bin()
        result = subprocess.run(
            [claude_bin, "--model", "claude-sonnet-4-6", "--effort", "high", "-p", prompt],
            capture_output=True, text=True, timeout=120
        )
        raw = result.stdout.strip()
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        start = raw.find("{")
        end   = raw.rfind("}") + 1
        if start != -1 and end > start:
            raw = raw[start:end]
        data = json.loads(raw)
        data["account_id"] = account_id
        data["username"]   = cfg["username"]
        output = json.dumps(data)
        out_path = os.path.join(tempfile.gettempdir(), f"content_{account_id}.json")
        with open(out_path, "w") as f:
            f.write(output)
        print(output)
    except Exception:
        fallback = {
            "format": "SINDIRAN",
            "title": "Produktif Katanya",
            "caption": "tiap hari gini juga.",
            "slides": ["katanya mau mulai jam 5", "SNOOZE empat kali", "siang baru nyalain laptop", "waktu habis duluan"],
            "keywords": ["pria kerja sendirian malam gelap", "grind meja gelap malam aesthetic", "siluet pria jendela kota malam", "penthouse mewah gelap malam aesthetic"],
            "audio_mood": "dark ambient, bass pelan, tanpa vokal",
            "account_id": account_id,
            "username": cfg["username"],
        }
        out_path = os.path.join(tempfile.gettempdir(), f"content_{account_id}.json")
        with open(out_path, "w") as f:
            f.write(json.dumps(fallback))
        print(json.dumps(fallback))


if __name__ == "__main__":
    main()

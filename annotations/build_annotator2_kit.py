"""Build the second annotator's kit from dev_candidates_annotator2.csv (blank sample, 5 questions, 100 rows).

  python annotations/build_annotator2_kit.py                 # writes annotator2/index.html and annotator2/labelling_sheet.xlsx
  python annotations/build_annotator2_kit.py --import-xlsx F  # reads a filled workbook F, writes annotator2/annotator2_from_xlsx.csv

The kit shows the same data and the same label set as annotate_rt.html, in plain words for a reader who does not
know the thesis. It never shows retrieval rank, predicted labels or annotator 1's labels. Differences from the
author's tool, to be reported with the agreement figures:
  - plain-language names for the labels (mapping in PLAIN_R / PLAIN_T below);
  - a time label is asked only for "Gives the value" (required); supportive and irrelevant get time-irrelevant
    automatically (guideline v0.3: every irrelevant turn is time-irrelevant; decision 17: value-type T only for required).
The xlsx part needs openpyxl.
"""
import csv
import json
import re
import sys
from pathlib import Path

ANN = Path(__file__).resolve().parent
KIT = ANN / "annotator2"
SHEET = ANN / "dev_candidates_annotator2.csv"
COLS = ["question_id", "question_date", "question", "intent", "retrieval_rank", "mid", "memory_date", "memory_text",
        "R_gold", "T_gold", "annotator", "conflict", "notes"]

PLAIN_R = {"Gives the value": "required", "Same topic, no value": "supportive", "Different topic": "irrelevant"}
PLAIN_T = {
    "current": {"Latest value": "current-fit", "Older value, replaced": "out-of-period",
                "Value that never changes": "time-irrelevant"},
    "historical": {"The earlier value asked for": "historical-fit", "Not that earlier value": "out-of-period",
                   "Value that never changes": "time-irrelevant"},
    "evolution": {"Latest value": "current-fit", "Earlier value": "historical-fit",
                  "Outside the period asked": "out-of-period", "Value that never changes": "time-irrelevant"},
}
ASKS = {"current": "NOW (the latest value)", "historical": "BEFORE (an earlier value)",
        "evolution": "THE CHANGE (earlier and latest value)"}


def load():
    with SHEET.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def date_key(r):
    y, mo, d, h, mi = map(int, re.match(r"(\d+)/(\d+)/(\d+).*?(\d+):(\d+)", r["memory_date"]).groups())
    sid, ti = r["mid"].split("#")
    return (y, mo, d, h, mi, sid, int(ti))


def ordered(rows):
    """Questions in sheet order; inside a question, oldest message first (as in annotate_rt.html)."""
    qids = list(dict.fromkeys(r["question_id"] for r in rows))
    return [(q, sorted((r for r in rows if r["question_id"] == q), key=date_key)) for q in qids]


def build_html(rows):
    blank = [{c: ("" if c in ("R_gold", "T_gold", "annotator", "conflict", "notes") else r[c]) for c in COLS} for r in rows]
    data = json.dumps(blank, ensure_ascii=False).replace("</", "<\\/")
    html = (KIT / "template.html").read_text(encoding="utf-8").replace("/*DATA*/[]", data)
    (KIT / "index.html").write_text(html, encoding="utf-8")
    print(f"wrote {KIT / 'index.html'} ({len(blank)} rows)")


def build_xlsx(rows):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    g = wb.active
    g.title = "Read me first"
    # Indonesian text (the annotator is Indonesian); the label names stay in English because the drop-downs use them.
    guide = [
        ("Tugas melabeli memori", "h"),
        ("Terima kasih sudah membantu. Kamu tidak perlu tahu apa pun tentang penelitiannya.", ""),
        ("Seseorang mengobrol dengan asisten AI selama beberapa bulan. Kemudian dia bertanya kepada asisten itu tentang "
         "dirinya sendiri. Sheet 'Labels' berisi 5 pertanyaan, masing-masing dengan 20 pesan lamanya (dari yang paling lama). "
         "Untuk tiap pesan, pilih dari daftar drop-down. Waktunya sekitar 45 sampai 60 menit.", ""),
        ("Tolong kerjakan sendiri dan pakai hanya aturan ini. Kalau sebuah pesan tidak jelas, pilih yang paling masuk akal "
         "dan tulis catatan singkat. Jangan tanya Sulthan tentang pesan tertentu.", ""),
        ("", ""),
        ("Langkah 1 (kolom 'Step 1'). Apakah pesan ini membantu menjawab pertanyaan?", "h2"),
        ("Gives the value = pesan menyebut hal yang ditanyakan (angka, jam, nama). Nilai lama tetap dihitung. "
         "Jangan pikirkan waktu dulu.", ""),
        ("Same topic, no value = tentang topik atau kegiatan yang sama, tapi tidak menyebut nilainya "
         "(rencana, alasan, hal terkait, atau hanya menanyakannya).", ""),
        ("Different topic = tentang hal lain.", ""),
        ("Contoh. Pertanyaan: 'What do I drink in the morning now?'   'I drink green tea every morning.' = Gives the value.   "
         "'I switched to coffee last week.' = Gives the value.   'Can you suggest a good mug for hot drinks?' = Same topic, no value.   "
         "'I might try coffee someday.' = Same topic, no value (rencana bukan nilai).   'My cat is sick.' = Different topic.", "ex"),
        ("", ""),
        ("Langkah 2 (kolom 'Step 2'). Hanya kalau Step 1 = 'Gives the value': apakah itu nilai yang tepat untuk pertanyaan ini?", "h2"),
        ("Kosongkan Step 2 untuk 'Same topic, no value' dan 'Different topic'.", ""),
        ("Nilai bisa berubah. Baca semua pesan yang memberi nilai, dari yang paling lama ke yang paling baru. Sebuah nilai tetap "
         "berlaku sampai ada pesan lebih baru yang memberi nilai berbeda. Lama tidak berarti salah; hanya nilai berbeda yang "
         "lebih baru yang menggantikannya.", ""),
        ("Kalau kolom 'Asks about' = NOW (sekarang):   Latest value = tidak ada pesan lebih baru yang menggantikannya.   "
         "Older value, replaced = pesan yang lebih baru memberi nilai berbeda.", ""),
        ("Kalau kolom 'Asks about' = BEFORE (sebelumnya):   The earlier value asked for = nilai yang berlaku sebelum perubahan terakhir.   "
         "Not that earlier value = misalnya nilai terbaru, atau nilai dari periode lain.", ""),
        ("Pilihan ketiga, Value that never changes: pakai hanya kalau pesan memberi nilainya dan nilai itu memang bukan hal "
         "yang berubah seiring waktu, sehingga 'terbaru' atau 'lama' tidak masuk akal. Ini jarang.", ""),
        ("Contoh. Teh di Januari, kopi sejak Maret.   Pertanyaan tentang NOW: kopi = Latest value; teh = Older value, replaced.   "
         "Pertanyaan tentang BEFORE: teh = The earlier value asked for; kopi = Not that earlier value.", "ex"),
        ("", ""),
        ("Aturan kecil", "h2"),
        ("Nilai yang sama di beberapa pesan: tandai semuanya 'Gives the value'.", ""),
        ("Hitungan yang bertambah ('I've read 120 pages', lalu 'I'm at page 250'): total yang lebih baru menggantikan yang lama.", ""),
        ("Pesan bisa panjang. Yang penting hanya bagian yang menyangkut pertanyaan.", ""),
        ("Label ini harus dari penilaianmu sendiri sebagai manusia. Jangan minta AI (ChatGPT, Claude, dll.) mengisinya; "
         "kalau AI yang mengisi, hasilnya tidak bisa dipakai.", ""),
        ("Kalau sudah selesai, tulis namamu di sel B1 sheet 'Labels', simpan filenya, lalu kirim ke Sulthan.", ""),
    ]
    g.column_dimensions["A"].width = 120
    for i, (txt, kind) in enumerate(guide, 1):
        c = g.cell(row=i, column=1, value=txt)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(size=18, bold=True) if kind == "h" else Font(size=13, bold=True) if kind == "h2" else Font(size=11)
        if kind == "ex":
            c.fill = PatternFill("solid", fgColor="E2F3F1")

    s = wb.create_sheet("Labels")
    s["A1"], s["B1"] = "Nama kamu:", ""
    s["A1"].font = Font(bold=True)
    head = ["Pertanyaan", "Asks about", "No.", "Tanggal pesan", "Pesan", "Step 1: membantu menjawab?",
            "Step 2: nilai yang tepat? (hanya untuk 'Gives the value')", "Catatan (opsional)", "question_id", "mid"]
    for j, h in enumerate(head, 1):
        c = s.cell(row=3, column=j, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0B6E69")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGHIJ", (34, 20, 5, 22, 90, 24, 30, 30, 12, 24)):
        s.column_dimensions[col].width = w
    s.column_dimensions["I"].hidden = s.column_dimensions["J"].hidden = True
    s.freeze_panes = "A4"

    dv_r = DataValidation(type="list", formula1='"' + ",".join(PLAIN_R) + '"', allow_blank=True)
    s.add_data_validation(dv_r)
    dv_t = {}
    for intent, m in PLAIN_T.items():
        dv_t[intent] = DataValidation(type="list", formula1='"' + ",".join(m) + '"', allow_blank=True)
        s.add_data_validation(dv_t[intent])

    row = 4
    for n, (qid, rs) in enumerate(ordered(rows)):
        band = PatternFill("solid", fgColor="F6F5F1" if n % 2 else "FFFFFF")
        for i, r in enumerate(rs, 1):
            intent = r["intent"].strip()
            vals = [f"Q{n + 1}. {r['question']}  (asked {r['question_date']})", ASKS[intent], i, r["memory_date"],
                    r["memory_text"], "", "", "", qid, r["mid"]]
            for j, v in enumerate(vals, 1):
                c = s.cell(row=row, column=j, value=v)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.fill = band
            dv_r.add(s.cell(row=row, column=6))
            dv_t[intent].add(s.cell(row=row, column=7))
            row += 1
    out = KIT / "labelling_sheet.xlsx"
    wb.save(out)
    print(f"wrote {out} ({row - 4} rows)")


def import_xlsx(path):
    from openpyxl import load_workbook

    s = load_workbook(path, data_only=True)["Labels"]
    name = str(s["B1"].value or "").strip()
    got = {}
    for r in s.iter_rows(min_row=4, values_only=True):
        if r[8]:
            got[(r[8], r[9])] = (str(r[5] or "").strip(), str(r[6] or "").strip(), str(r[7] or "").strip())
    rows, bad = load(), []
    for r in rows:
        p_r, p_t, note = got.get((r["question_id"], r["mid"]), ("", "", ""))
        intent = r["intent"].strip()
        R = PLAIN_R.get(p_r, "")
        T = PLAIN_T[intent].get(p_t, "") if R == "required" else ("time-irrelevant" if R else "")
        if (p_r and not R) or (R == "required" and not T) or (R and R != "required" and p_t):
            bad.append((r["question_id"], r["mid"], p_r, p_t))
        r.update(R_gold=R, T_gold=T, annotator=name if R and T else "", conflict="", notes=note)
    out = KIT / "annotator2_from_xlsx.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out}: {sum(bool(r['R_gold'] and r['T_gold']) for r in rows)}/{len(rows)} rows labelled, annotator '{name}'")
    for b in bad:
        print("  CHECK (not converted silently):", b)


if __name__ == "__main__":
    if "--import-xlsx" in sys.argv:
        import_xlsx(sys.argv[sys.argv.index("--import-xlsx") + 1])
    else:
        data = load()
        assert len(data) == 100 and not any(r["R_gold"].strip() or r["T_gold"].strip() for r in data), "sample must be blank"
        build_html(data)
        build_xlsx(data)

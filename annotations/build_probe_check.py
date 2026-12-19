"""Second annotator's check of the historical probe (human task): build the sheet, then import the answers.

  python annotations/build_probe_check.py                          # writes annotator2/probe_check.html and .xlsx
  python annotations/build_probe_check.py --import F               # F = the page's .csv or the .xlsx; writes checked_by_2nd_annotator in historical_probe_sheet.csv

A row counts as checked only if both answers are "Ya". Every other row stays unchecked (src/run.py skips it) and is
listed for the author and the annotator to settle. Needs openpyxl, except for the .csv import.
"""
import csv
import json
import re
import sys
from pathlib import Path

ANN = Path(__file__).resolve().parent
SHEET = ANN / "historical_probe_sheet.csv"
OUT = ANN / "annotator2/probe_check.xlsx"
PAGE = ANN / "annotator2/probe_check.html"
GUIDE = [
    "Cek pertanyaan (sekitar 30 menit)",
    "Seseorang mengobrol dengan asisten AI. Sebuah nilai berubah seiring waktu (misalnya jumlah koleksi dari 17 menjadi 25). "
    "Pertanyaan di sheet 'Cek' menanyakan nilai yang berlaku PADA TANGGAL TERTENTU di masa lalu, bukan nilai terbaru.",
    "Untuk tiap baris, baca pesan-pesannya (tanggalnya ada di depan pesan), lalu pilih Ya atau Tidak di dua kolom:",
    "1. Pertanyaan jelas?  Ya = kamu paham apa yang ditanyakan dan hanya ada satu jawaban yang mungkin.",
    "2. Jawaban benar?  Ya = jawaban itu sesuai dengan pesan pada tanggal yang ditanyakan.",
    "Kalau memilih Tidak, tulis alasannya di kolom Catatan.",
    "Contoh. Pesan 1 Maret: 'I have 3 cats.' Pesan 1 Juni: 'I now have 5 cats.' Pertanyaan: 'Back on March 1, how many cats did I have?' "
    "Jawaban '3' = Ya. Jawaban '5' = Tidak, karena itu nilai bulan Juni.",
    "Tolong kerjakan sendiri dan jangan pakai AI (ChatGPT, Claude, dll.); kalau AI yang mengisi, hasilnya tidak bisa dipakai.",
    "Kalau sudah selesai, tulis namamu di sel B1 sheet 'Cek', simpan, lalu kirim filenya ke Sulthan.",
]


def load():
    with SHEET.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def probes():
    return [r for r in load() if r["probe_question"].strip() and r["probe_gold_answer"].strip()]


def build_page():
    data = []
    for r in probes():
        ev = r["evidence_turns_by_date"].replace("\r\n", "\n").split("\n---\n")
        data.append({"id": r["question_id"], "q": r["probe_question"], "a": r["probe_gold_answer"],
                     "ev": [re.fullmatch(r"\[([^\]]+)\] (.*)", e.strip(), re.S).groups() for e in ev]})
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = (ANN / "annotator2/probe_check_template.html").read_text(encoding="utf-8")
    PAGE.write_text(html.replace("/*DATA*/[]", js), encoding="utf-8")
    print(f"wrote {PAGE} ({len(data)} questions)")


def build():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    wrap = Alignment(wrap_text=True, vertical="top")
    g = wb.active
    g.title = "Baca dulu"
    g.column_dimensions["A"].width = 110
    for i, txt in enumerate(GUIDE, 1):
        c = g.cell(row=i, column=1, value=txt)
        c.alignment, c.font = wrap, Font(size=18 if i == 1 else 12, bold=i == 1)
    s = wb.create_sheet("Cek")
    s["A1"] = "Nama kamu:"
    s["A1"].font = Font(bold=True)
    head = ["No.", "Pesan (tanggal di depan)", "Pertanyaan", "Jawaban", "1. Pertanyaan jelas?", "2. Jawaban benar?", "Catatan", "question_id"]
    for j, (h, w) in enumerate(zip(head, (12, 90, 45, 28, 14, 14, 35, 12)), 1):
        c = s.cell(row=3, column=j, value=h)
        c.alignment, c.font, c.fill = wrap, Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0B6E69")
        s.column_dimensions[c.column_letter].width = w
    s.column_dimensions["H"].hidden = True
    s.freeze_panes = "A4"
    dv = DataValidation(type="list", formula1='"Ya,Tidak"', allow_blank=True)
    s.add_data_validation(dv)
    rows = probes()
    for i, r in enumerate(rows, 1):
        ev = r["evidence_turns_by_date"].replace("\r\n", "\n").replace("\n---\n", "\n\n")
        for j, v in enumerate([i, ev, r["probe_question"], r["probe_gold_answer"], None, None, None, r["question_id"]], 1):
            c = s.cell(row=i + 3, column=j, value=v)
            c.alignment = wrap
            if j == 4:
                c.number_format = "@"  # keep "3-2" as text
        dv.add(f"E{i + 3}:F{i + 3}")
    wb.save(OUT)
    print(f"wrote {OUT} ({len(rows)} rows)")


def read_answers(path):
    """Return the annotator's name and {question_id: [question, answer, clear, right, note]}."""
    if path.lower().endswith(".csv"):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        return rows[0]["annotator"].strip(), {r["question_id"]: [r[c].strip() for c in ("question", "answer", "clear", "right", "note")] for r in rows}
    from openpyxl import load_workbook

    s = load_workbook(path, data_only=True)["Cek"]
    return str(s["B1"].value or "").strip(), {r[7]: [str(v or "").strip() for v in r[2:7]] for r in s.iter_rows(min_row=4, max_col=8, values_only=True) if r[7]}


def import_answers(path):
    name, got = read_answers(path)
    if not name:
        sys.exit("No annotator name in the file; nothing written.")
    rows, ok = load(), 0
    for r in rows:
        if not r["probe_question"].strip():
            continue
        q, a, clear, right, note = got.get(r["question_id"], [""] * 5)
        same = (q, a) == (r["probe_question"].strip(), r["probe_gold_answer"].strip())
        passed = same and clear == right == "Ya"
        r["checked_by_2nd_annotator"] = name if passed else ""
        ok += passed
        if not passed:
            print(f"  NOT CHECKED {r['question_id']}: jelas={clear or '-'} benar={right or '-'} text_unchanged={same} note={note}")
        elif note:
            print(f"  note {r['question_id']}: {note}")
    with SHEET.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{ok} rows checked by {name}")


if __name__ == "__main__":
    if "--import" in sys.argv:
        import_answers(sys.argv[sys.argv.index("--import") + 1])
    else:
        build_page()
        build()

#!/usr/bin/env python3
"""So sánh AI Ollama với đối chứng 'dò tên phòng + ngày cuối' trên 30 mẫu.

Ví dụ:
    python scripts/evaluate_ai.py --baseline-only
    python scripts/evaluate_ai.py --model qwen2.5:3b-instruct
    python scripts/evaluate_ai.py --output ket_qua_ai.json

Chấm đúng tuyệt đối sau chuẩn hóa hoa/thường và khoảng trắng cho từng trường:
viec, don_vi, han. Một mẫu chỉ 'đúng cả mẫu' khi cả ba trường đều đúng.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

DEPARTMENTS = [
    "Phòng Kế hoạch",
    "Phòng Tài chính",
    "Phòng Nhân sự",
    "Phòng Kỹ thuật",
    "Ban Giám đốc",
]


def normalize(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold().strip(" .")


def parse_date(day, month, year):
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def baseline_extract(text):
    """Đối chứng cố ý đơn giản: phòng đầu tiên tìm thấy + ngày cuối cùng trong đoạn."""
    found = []
    for department in DEPARTMENTS:
        position = normalize(text).find(normalize(department))
        if position >= 0:
            found.append((position, department))
    department = min(found)[1] if found else ""

    dates = []
    for match in re.finditer(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b", text):
        day, month, year = match.groups()
        if not year:
            full_years = re.findall(r"\b\d{1,2}/\d{1,2}/(\d{4})\b", text)
            year = full_years[0] if full_years else str(date.today().year)
        parsed = parse_date(day, month, year)
        if parsed:
            dates.append(parsed)
    for match in re.finditer(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", text, re.I):
        parsed = parse_date(*match.groups())
        if parsed:
            dates.append(parsed)
    return {"viec": "", "don_vi": department, "han": dates[-1] if dates else None, "cau_nguon": ""}


def ai_extract(text, base_url, model, timeout):
    prompt = f"""
Bạn trích xuất nhiệm vụ từ công văn tiếng Việt. Chỉ trả một JSON object:
{{"viec":"...","don_vi":"...","han":"YYYY-MM-DD hoặc null","cau_nguon":"..."}}
- viec là cụm hành động + đối tượng, chép gần nguyên văn.
- don_vi ưu tiên khớp một tên trong {DEPARTMENTS}; nếu văn bản viết "Kế hoạch" thì trả "Phòng Kế hoạch".
- han chỉ khi câu nguồn nói rõ hạn/chậm nhất/trước ngày/hoàn thành trước.
- Không lấy ngày ký, ngày họp, ngày ban hành hoặc ngày sự kiện làm hạn.
- Không nêu hạn rõ ràng thì han là null.
- cau_nguon chép nguyên văn một câu chứa việc, đơn vị và hạn nếu có.
- Không bịa thông tin.

Công văn:
---
{text}
---
""".strip()
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": "Bạn là bộ trích xuất dữ liệu chính xác, chỉ trả JSON."},
            {"role": "user", "content": prompt},
        ],
    }
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        outer = json.loads(response.read().decode("utf-8"))
    return json.loads(outer["message"]["content"])


def score_one(expected, actual):
    actual = actual or {}
    checks = {
        "viec": normalize(expected.get("viec")) == normalize(actual.get("viec")),
        "don_vi": normalize(expected.get("don_vi")) == normalize(actual.get("don_vi")),
        "han": (expected.get("han") or None) == (actual.get("han") or None),
    }
    checks["dung_ca_mau"] = all(checks.values())
    return checks


def summarize(rows, key):
    total = len(rows)
    result = {}
    for field in ("viec", "don_vi", "han", "dung_ca_mau"):
        correct = sum(1 for row in rows if row[key][field])
        result[field] = {"dung": correct, "tong": total, "ty_le": round(correct / total, 4) if total else 0}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", default=str(Path(__file__).resolve().parents[1] / "data" / "ai_samples_30.json"))
    parser.add_argument("--url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5:3b-instruct")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    samples = json.loads(Path(args.samples).read_text(encoding="utf-8"))
    rows = []
    ai_error = ""
    for sample in samples:
        expected = sample["expected"]
        baseline = baseline_extract(sample["text"])
        ai = None
        if not args.baseline_only and not ai_error:
            try:
                ai = ai_extract(sample["text"], args.url, args.model, args.timeout)
            except (urllib.error.URLError, TimeoutError, OSError, KeyError, json.JSONDecodeError) as error:
                ai_error = str(error)
        rows.append(
            {
                "id": sample["id"],
                "expected": expected,
                "baseline": baseline,
                "baseline_score": score_one(expected, baseline),
                "ai": ai,
                "ai_score": score_one(expected, ai) if ai is not None else None,
            }
        )

    report = {
        "so_mau": len(samples),
        "mo_hinh_ai": None if args.baseline_only else args.model,
        "loi_ai": ai_error or None,
        "doi_chung": summarize(rows, "baseline_score"),
        "ai": summarize([row for row in rows if row["ai_score"]], "ai_score") if any(row["ai_score"] for row in rows) else None,
        "chi_tiet": rows,
    }
    print(json.dumps({key: report[key] for key in ("so_mau", "mo_hinh_ai", "loi_ai", "doi_chung", "ai")}, ensure_ascii=False, indent=2))
    if args.output:
        Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã ghi chi tiết: {args.output}")
    if ai_error:
        print("AI chưa chạy được; kết quả trên chỉ có đối chứng.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

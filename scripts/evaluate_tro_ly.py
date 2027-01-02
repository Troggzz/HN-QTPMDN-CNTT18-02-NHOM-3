"""Measure the real assistant over HTTP on an explicitly isolated local database.

No response is automatically rated as factually correct. Mode agreement is only
a routing check; the four quality dimensions require a separate reviewer.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
from pathlib import Path
import time
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=8086, choices=[8086])
    parser.add_argument("--password-file", required=True, type=Path)
    parser.add_argument("--split", required=True, choices=["development", "validation"])
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--runtime-source", type=Path,
                        help="Bản tro_ly.py thực chạy; nếu cung cấp phải khớp SHA256 với repo.")
    args = parser.parse_args()
    if not args.db.startswith("test_dt17_assistant_"):
        parser.error("Chỉ chấp nhận DB thử test_dt17_assistant_*; không dùng DB chính.")
    repo = Path(__file__).resolve().parents[1]
    cases_path = repo / "addons/phe_duyet_van_ban/tests/assistant_quality_cases.json"
    dataset = json.loads(cases_path.read_text(encoding="utf-8"))
    source = repo / "addons/phe_duyet_van_ban/models/tro_ly.py"
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    if args.runtime_source and hashlib.sha256(args.runtime_source.read_bytes()).hexdigest() != source_hash:
        parser.error("Mã runtime khác mã trong repo; không ghi kết quả dưới mã băm sai.")
    result = {
        "utc": datetime.now(timezone.utc).isoformat(), "db": args.db,
        "split": args.split, "dataset_sha256": hashlib.sha256(cases_path.read_bytes()).hexdigest(),
        "source_sha256": source_hash, "runtime_source_verified": bool(args.runtime_source),
        "scope": dataset["scope"], "rubric": dataset["rubric"], "results": [],
        "warning": "Mode agreement is NOT AI accuracy. Quality scores intentionally unreviewed.",
    }
    password = args.password_file.read_text().strip()
    for case in dataset["cases"]:
        if case["split"] != args.split:
            continue
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

        def rpc(path, params):
            request = urllib.request.Request(
                f"http://127.0.0.1:{args.port}" + path,
                data=json.dumps({"jsonrpc": "2.0", "params": params}).encode(),
                headers={"Content-Type": "application/json"})
            with opener.open(request, timeout=90) as response:
                body = json.load(response)
            if "error" in body:
                # Do not print RPC traces, credentials or private server configuration.
                raise RuntimeError("RPC failed; inspect isolated server logs locally.")
            return body["result"]

        auth = rpc("/web/session/authenticate", {
            "db": args.db, "login": case["login"], "password": password})
        if not auth.get("uid"):
            raise RuntimeError("Authentication failed on isolated DB.")
        start = time.monotonic()
        answer = rpc("/web/dataset/call_kw", {
            "model": "phe_duyet.tro_ly", "method": "hoi", "args": [case["question"]], "kwargs": {}})
        row = {**case, "seconds": round(time.monotonic() - start, 3), "answer": answer,
               "mode_agrees": answer["che_do"] == case["mode"],
               "quality_scores": {name: None for name in dataset["rubric"]}}
        result["results"].append(row)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(case["id"], answer["che_do"], row["seconds"], "mode_agrees=" + str(row["mode_agrees"]), flush=True)
    print("Routing only:", sum(r["mode_agrees"] for r in result["results"]), "/", len(result["results"]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Validate e-invoices (XRechnung, ZUGFeRD/Factur-X, Peppol BIS, EN 16931, French BR-FR)
with the InvoLayer API (involayer.com). Standard library only.

    python involayer.py invoice.xml invoices/*.pdf
    INVOLAYER_API_KEY=invo_... python involayer.py --format json invoice.xml
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

__version__ = "1.1.0"
DEFAULT_URL = "https://api.involayer.com"
SITE = "https://involayer.com"  # where the rule pages are


def validate(path: str, api_url: str, key: str | None) -> dict:
    boundary = uuid.uuid4().hex
    with open(path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(path).replace('"', "")
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}",
               "User-Agent": f"involayer-action/{__version__}"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(api_url.rstrip("/") + "/v1/invoices/validate", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read())
        except Exception:
            detail = {}
        msg = detail.get("message") or detail.get("detail") or e.reason
        return {"error": f"HTTP {e.code}", "message": str(msg)}
    except urllib.error.URLError as e:
        return {"error": "network", "message": str(e.reason)}


def expand(patterns: list[str]) -> list[str]:
    files: list[str] = []
    for p in patterns:
        for part in p.replace(",", "\n").split():
            matches = sorted(glob.glob(part, recursive=True)) or ([part] if os.path.exists(part) else [])
            files.extend(m for m in matches if os.path.isfile(m) and m not in files)
    return files


def _esc(s: str) -> str:  # GitHub workflow command escaping
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="involayer", description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+", help="files or glob patterns (XML or PDF)")
    ap.add_argument("--format", choices=["text", "json", "github"], default="text")
    ap.add_argument("--fail-on-warnings", action="store_true", help="treat warnings as failures")
    ap.add_argument("--api-url", default=os.environ.get("INVOLAYER_API_URL", DEFAULT_URL))
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)
    key = os.environ.get("INVOLAYER_API_KEY") or None

    files = expand(args.files)
    if not files:
        print("No files matched.", file=sys.stderr)
        return 2

    results, failed = [], 0
    for path in files:
        r = validate(path, args.api_url, key)
        r["file"] = path
        results.append(r)
        bad = "error" in r or not r.get("valid") or (args.fail_on_warnings and r.get("warning_count"))
        failed += bool(bad)

    if args.format == "json":
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for r in results:
            if "error" in r:
                line = f"{r['file']}: could not be checked: {r['message']}"
                print(f"::error file={r['file']}::{_esc(line)}" if args.format == "github" else line)
                continue
            status = "valid" if r["valid"] else "INVALID"
            rules = ", ".join(p["name"] for p in r["profiles"])
            print(f"{r['file']}: {status} ({r['error_count']} errors, {r['warning_count']} warnings) [{rules}]")
            for f in r["findings"]:
                url = SITE + (f.get("rule_url") or "")
                text = f"{f['rule']}: {f.get('title') or f['message']}"
                if args.format == "github":
                    level = "error" if f["severity"] == "error" else "warning"
                    detail = f"{text}\n{f.get('fix') or f['message']}\n{url}"
                    print(f"::{level} file={r['file']},title={_esc(f['rule'])}::{_esc(detail)}")
                else:
                    print(f"  {f['severity']:<7} {text}")
                    if f.get("fix"):
                        print(f"          fix: {f['fix']}")
                    print(f"          {url}")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if args.format == "github" and summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write("### E-invoice validation\n\n| File | Result | Errors | Warnings |\n|---|---|---|---|\n")
                for r in results:
                    if "error" in r:
                        fh.write(f"| `{r['file']}` | not checked: {r['message']} | | |\n")
                    else:
                        fh.write(f"| `{r['file']}` | {'✅ valid' if r['valid'] else '❌ invalid'} | "
                                 f"{r['error_count']} | {r['warning_count']} |\n")
                fh.write("\nChecked with [InvoLayer](https://involayer.com).\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

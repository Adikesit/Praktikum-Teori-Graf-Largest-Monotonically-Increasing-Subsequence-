#!/usr/bin/env python3
"""
Web Server Lokal untuk LMIS Interactive Visualizer
Menggunakan Python standard library (http.server) tanpa dependensi eksternal.

Jalankan:
  python3 server.py
  python3 server.py --port 8080 --no-browser
"""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from lmis_engine import (
    PRESETS,
    compare_algorithms,
    export_svg_tree,
    format_number,
    format_report_text,
    generate_random_sequence,
    parse_sequence,
    solve_binary_search,
    solve_dp,
    solve_tree,
)

WEB_DIR = Path(__file__).resolve().parent / "web"


def _build_api_payload(raw_sequence: Any, strict: bool, max_nodes: int = 3000) -> Dict[str, Any]:
    if isinstance(raw_sequence, str):
        seq = parse_sequence(raw_sequence)
    elif isinstance(raw_sequence, list):
        seq = [float(x) if (isinstance(x, float) and not x.is_integer()) else int(x) for x in raw_sequence]
    else:
        raise ValueError("Format 'sequence' harus berupa string atau list bilangan.")

    comp = compare_algorithms(seq, strict=strict, max_tree_nodes=max_nodes)
    res_tree = comp["results"]["tree"]
    res_dp = comp["results"]["dp"]
    res_bs = comp["results"]["binary_search"]

    # Jika pohon terpotong karena ukuran input besar, gunakan hasil DP eksak sebagai solusi utama
    primary = res_dp if comp["tree_truncated"] else res_tree

    return {
        "sequence": seq,
        "strict": strict,
        "consistent": comp["consistent"],
        "tree_truncated": comp["tree_truncated"],
        "length": primary.length,
        "subsequences": primary.subsequences,
        "subsequence_indices": primary.subsequence_indices,
        "total_optimal_count": primary.total_optimal_count,
        "truncated_solutions": primary.truncated_solutions,
        "tree": res_tree.tree_root.to_dict() if res_tree.tree_root else None,
        "tree_metrics": res_tree.tree_metrics.to_dict() if res_tree.tree_metrics else None,
        "dp_table": [e.to_dict() for e in (res_dp.dp_table or [])],
        "comparison": comp["summary"],
        "notes": list(dict.fromkeys(res_tree.notes + res_dp.notes)),
        "report_text": format_report_text(res_tree, include_tree_ascii=True),
        "binary_search_solution": {
            "length": res_bs.length,
            "subsequence": res_bs.subsequences[0] if res_bs.subsequences else [],
            "indices": res_bs.subsequence_indices[0] if res_bs.subsequence_indices else [],
        },
    }


class LMISRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        # Ringkas log agar terminal bersih saat demo
        return

    def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json({"status": "ok", "engine": "python"})
            return

        if path == "/api/presets":
            self._send_json({"presets": PRESETS})
            return

        if path in ("/", "/index.html"):
            index_file = WEB_DIR / "index.html"
            if not index_file.exists():
                self._send_json({"error": "web/index.html tidak ditemukan"}, HTTPStatus.NOT_FOUND)
                return
            self._send_bytes(index_file.read_bytes(), "text/html; charset=utf-8")
            return

        self._send_json({"error": f"Endpoint tidak ditemukan: {path}"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"JSON tidak valid: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            if path == "/api/solve":
                strict = bool(body.get("strict", True))
                max_nodes = int(body.get("max_nodes", 3000))
                payload = _build_api_payload(body.get("sequence", ""), strict=strict, max_nodes=max_nodes)
                self._send_json(payload)
                return

            if path == "/api/random":
                seq = generate_random_sequence(
                    length=int(body.get("length", 9)),
                    low=int(body.get("low", 0)),
                    high=int(body.get("high", 15)),
                    seed=body.get("seed"),
                    allow_float=bool(body.get("allow_float", False)),
                    pattern=str(body.get("pattern", "random")),
                )
                self._send_json({"sequence": seq, "formatted": ", ".join(format_number(x) for x in seq)})
                return

            if path == "/api/export-svg":
                raw_seq = body.get("sequence", "")
                seq = parse_sequence(raw_seq) if isinstance(raw_seq, str) else list(raw_seq)
                strict = bool(body.get("strict", True))
                res = solve_tree(seq, strict=strict, max_nodes=1500)
                assert res.tree_root is not None
                svg = export_svg_tree(
                    res.tree_root,
                    title=f"LMIS Tree | Input: {', '.join(format_number(x) for x in seq[:15])}",
                )
                self._send_bytes(svg.encode("utf-8"), "image/svg+xml; charset=utf-8")
                return

            self._send_json({"error": f"Endpoint tidak ditemukan: {path}"}, HTTPStatus.NOT_FOUND)
        except ValueError as err:
            self._send_json({"error": str(err)}, HTTPStatus.BAD_REQUEST)
        except Exception as err:
            self._send_json({"error": f"Kesalahan internal: {err}"}, HTTPStatus.INTERNAL_SERVER_ERROR)


def create_server(host: str = "127.0.0.1", port: int = 8080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), LMISRequestHandler)


def run_server(host: str = "127.0.0.1", port: int = 8080, open_browser: bool = True) -> None:
    httpd = create_server(host, port)
    url = f"http://{host}:{port}"
    print("=" * 64)
    print("  LMIS Interactive Web Visualizer — Tugas Praktikum 1 Teori Graph")
    print(f"  Server aktif di : {url}")
    print("  Tekan Ctrl+C untuk menghentikan server.")
    print("=" * 64)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Jalankan Web Visualizer LMIS")
    ap.add_argument("--host", default="127.0.0.1", help="Host bind (default: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8080, help="Port server (default: 8080)")
    ap.add_argument("--no-browser", action="store_true", help="Jangan buka browser otomatis")
    cli_args = ap.parse_args()
    run_server(host=cli_args.host, port=cli_args.port, open_browser=not cli_args.no_browser)

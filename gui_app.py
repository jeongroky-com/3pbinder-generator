#!/usr/bin/env python3
"""3P 바인더 굿노트 PDF 자동 생성기 — 네이티브 WebView 데스크톱 GUI (macOS WKWebView / Windows Edge WebView2).

macOS 다크모드 Tkinter(Tk 8.5) 검은 화면 버그를 100% 제거하고,
직관적인 3단계 UI · 실시간 미니 표지 미리보기 · 변환 진행 막대 · 완료 모달을 제공합니다.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.editions import EDITIONS
from core.pdf_builder import BuildOptions, generate_binder_pdf, verify_pdf_integrity
from core.pdf_primitives import resource_base_dir


def default_output_dir() -> Path:
    candidates = [
        Path.home() / "Desktop" / "3P바인더_굿노트_PDF",
        BASE_DIR / "output",
        Path.home() / "3P바인더_굿노트_PDF",
    ]
    for cand in candidates:
        try:
            cand.mkdir(parents=True, exist_ok=True)
            test_file = cand / ".write_check"
            test_file.write_text("ok", encoding="utf-8")
            test_file.unlink(missing_ok=True)
            return cand
        except Exception:
            continue
    return BASE_DIR / "output"


def open_path_in_os(target: Path) -> None:
    if not target.exists():
        if target.suffix == "":
            target.mkdir(parents=True, exist_ok=True)
        else:
            return
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", str(target)])
    elif system == "Windows":
        os.startfile(str(target))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(target)])


class GeneratorBackendAPI:
    """Exposed directly to pywebview JS (`window.pywebview.api`) and HTTP preview mode."""

    def __init__(self) -> None:
        self._window: Any = None
        self._lock = threading.Lock()
        self._state: Dict[str, Any] = {
            "running": False,
            "done": False,
            "percent": 0.0,
            "message": "대기 중",
            "error": "",
            "out_dir": str(default_output_dir()),
            "edition_statuses": {},
            "results": [],
        }

    def attach_window(self, win: Any) -> None:
        self._window = win

    def get_init_info(self) -> Dict[str, Any]:
        return {
            "default_out_dir": str(default_output_dir()),
            "platform": platform.system(),
        }

    def choose_folder(self, current_dir: str = "") -> Dict[str, str]:
        if self._window is not None:
            try:
                import webview

                dlg_type = getattr(webview, "FileDialog", None)
                folder_mode = dlg_type.FOLDER if dlg_type else webview.FOLDER_DIALOG
                chosen = self._window.create_file_dialog(
                    folder_mode,
                    directory=current_dir if current_dir and os.path.isdir(current_dir) else str(Path.home()),
                )
                if chosen and len(chosen) > 0:
                    return {"folder": str(chosen[0])}
            except Exception:
                pass
        # macOS AppleScript fallback if called outside webview dialog
        if platform.system() == "Darwin":
            try:
                res = subprocess.run(
                    ["osascript", "-e", 'POSIX path of (choose folder with prompt "PDF 저장 폴더를 선택하세요")'],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if res.returncode == 0 and res.stdout.strip():
                    return {"folder": res.stdout.strip().rstrip("/")}
            except Exception:
                pass
        return {"folder": current_dir or str(default_output_dir())}

    def open_folder(self, folder_path: str = "") -> Dict[str, bool]:
        target = Path(folder_path) if folder_path else default_output_dir()
        open_path_in_os(target)
        return {"ok": True}

    def open_file(self, file_path: str) -> Dict[str, bool]:
        if file_path:
            open_path_in_os(Path(file_path))
            return {"ok": True}
        return {"ok": False}

    def get_progress(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def start_build(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            if self._state["running"]:
                return {"started": False, "error": "이미 PDF 생성이 진행 중입니다."}
            year = int(payload.get("year", 2027))
            week_start = str(payload.get("week_start", "auto"))
            out_dir = Path(str(payload.get("out_dir") or default_output_dir()))
            jobs: List[Dict[str, str]] = list(payload.get("jobs") or [])
            if not jobs:
                return {"started": False, "error": "생성할 에디션을 선택해 주세요."}

            try:
                out_dir.mkdir(parents=True, exist_ok=True)
            except Exception as exc:
                return {"started": False, "error": f"저장 폴더에 쓸 수 없습니다: {exc}"}

            statuses = {
                j["edition_id"]: {"text": "대기 중...", "kind": "working"} for j in jobs
            }
            self._state = {
                "running": True,
                "done": False,
                "percent": 2.0,
                "message": f"{year}년 굿노트 PDF {len(jobs)}종 변환을 시작합니다...",
                "error": "",
                "out_dir": str(out_dir),
                "edition_statuses": statuses,
                "results": [],
            }

        t = threading.Thread(
            target=self._run_worker,
            args=(year, week_start, out_dir, jobs),
            daemon=True,
        )
        t.start()
        return {"started": True}

    def _run_worker(
        self,
        year: int,
        week_start: str,
        out_dir: Path,
        jobs: List[Dict[str, str]],
    ) -> None:
        total = len(jobs)
        results: List[Dict[str, Any]] = []
        try:
            for idx, job in enumerate(jobs):
                eid = job["edition_id"]
                owner = (job.get("owner_name") or "").strip()
                org = (job.get("org_name") or "").strip()
                ed = EDITIONS[eid]
                suffix = f"_{owner}" if owner else ""
                fname = f"디지털_3P바인더_{year}년_{ed.short_name}(아이패드_굿노트용){suffix}.pdf"
                out_path = out_dir / fname

                with self._lock:
                    self._state["edition_statuses"][eid] = {"text": "변환 중...", "kind": "working"}

                def on_prog(ratio: float, msg: str, base_idx: int = idx, cur_eid: str = eid) -> None:
                    overall = ((base_idx + ratio) / total) * 100.0
                    with self._lock:
                        self._state["percent"] = round(overall, 1)
                        self._state["message"] = f"({base_idx + 1}/{total}) {msg}"
                        self._state["edition_statuses"][cur_eid] = {
                            "text": f"변환 중 {int(ratio * 100)}%",
                            "kind": "working",
                        }

                res = generate_binder_pdf(
                    BuildOptions(
                        year=year,
                        edition_id=eid,
                        output_path=str(out_path),
                        owner_name=owner,
                        org_name=org,
                        week_start=week_start,
                    ),
                    progress_cb=on_prog,
                )
                rep = verify_pdf_integrity(res.output_path, year)
                rep["full_path"] = res.output_path
                rep["author_label"] = owner if owner else "(비움)"
                results.append(rep)

                with self._lock:
                    self._state["edition_statuses"][eid] = {
                        "text": f"✓ 완료 ({rep['pages']}p · {rep['size_mb']}MB)",
                        "kind": "done",
                    }
                    self._state["results"] = list(results)

            with self._lock:
                self._state["running"] = False
                self._state["done"] = True
                self._state["percent"] = 100.0
                self._state["message"] = f"🎉 완료! 총 {len(results)}개 PDF 생성 및 링크 검증 통과"
        except Exception as exc:
            with self._lock:
                self._state["running"] = False
                self._state["done"] = True
                self._state["error"] = str(exc)


def _start_local_http_server(api: GeneratorBackendAPI, ui_html: str, port: int = 0) -> ThreadingHTTPServer:
    """Starts a lightweight loopback HTTP server (used for --web-preview or browser fallback)."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            body = ui_html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if not self.path.startswith("/api/"):
                self.send_response(404)
                self.end_headers()
                return
            method_name = self.path[len("/api/") :]
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            data = json.loads(raw.decode("utf-8"))
            args = data.get("args", [])
            fn = getattr(api, method_name, None)
            if fn is None:
                self.send_response(404)
                self.end_headers()
                return
            try:
                result = fn(*args)
                resp = json.dumps(result, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)
            except Exception as exc:
                resp = json.dumps({"started": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="3P 바인더 PDF 생성기 GUI")
    parser.add_argument(
        "--web-preview",
        type=int,
        default=0,
        help="지정 포트로 로컬 웹 미리보기 서버 실행 (예: --web-preview 5188)",
    )
    args, _ = parser.parse_known_args()

    ui_path = resource_base_dir() / "assets" / "ui" / "index.html"
    ui_html = ui_path.read_text(encoding="utf-8")
    api = GeneratorBackendAPI()

    if args.web_preview > 0:
        srv = _start_local_http_server(api, ui_html, port=args.web_preview)
        print(f"GUI Preview listening at http://127.0.0.1:{args.web_preview}/", flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        return

    try:
        import webview

        win = webview.create_window(
            "디지털 3P 바인더 · 굿노트 PDF 자동 생성기",
            html=ui_html,
            js_api=api,
            width=1020,
            height=820,
            min_size=(880, 720),
            background_color="#F3F5F9",
        )
        api.attach_window(win)
        webview.start()
    except Exception:
        # Seamless fallback: open crisp local web UI in system browser if WebView isn't available
        srv = _start_local_http_server(api, ui_html, port=0)
        port = srv.server_address[1]
        webbrowser.open(f"http://127.0.0.1:{port}/")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

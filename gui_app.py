#!/usr/bin/env python3
"""3P 바인더 굿노트 PDF 자동 생성기 — macOS & Windows 공용 데스크톱 앱 (Tkinter/ttk)."""
from __future__ import annotations

import os
import platform
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.editions import EDITION_ORDER, EDITIONS
from core.pdf_builder import BuildOptions, generate_binder_pdf, verify_pdf_integrity


def default_output_dir() -> Path:
    desktop = Path.home() / "Desktop"
    if desktop.exists():
        return desktop / "3P바인더_굿노트_PDF"
    return Path.home() / "3P바인더_굿노트_PDF"


def open_folder_in_os(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", str(folder)])
    elif system == "Windows":
        os.startfile(str(folder))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(folder)])


class ThreePBinderGeneratorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("디지털 3P 바인더 · 굿노트 PDF 자동 생성기 (macOS / Windows)")
        self.geometry("720x700")
        self.minsize(660, 640)
        self.configure(bg="#F4F6FA")

        self._is_running = False
        self._last_output_dir = default_output_dir()

        # State vars
        self.year_var = tk.IntVar(value=2027)
        self.owner_var = tk.StringVar(value="")
        self.org_var = tk.StringVar(value="")
        self.week_start_var = tk.StringVar(value="auto")
        self.out_dir_var = tk.StringVar(value=str(self._last_output_dir))
        self.edition_vars: Dict[str, tk.BooleanVar] = {
            eid: tk.BooleanVar(value=True) for eid in EDITION_ORDER
        }

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        for theme in ("aqua", "vista", "clam"):
            if theme in style.theme_names():
                style.theme_use(theme)
                break
        base_font = "Apple SD Gothic Neo" if platform.system() == "Darwin" else "Malgun Gothic"
        self.base_font = base_font
        style.configure("TFrame", background="#F4F6FA")
        style.configure("Card.TFrame", background="#FFFFFF")
        style.configure("TLabel", background="#F4F6FA", foreground="#222832", font=(base_font, 11))
        style.configure("Card.TLabel", background="#FFFFFF", foreground="#222832", font=(base_font, 11))
        style.configure("Muted.TLabel", background="#FFFFFF", foreground="#687282", font=(base_font, 10))
        style.configure("TCheckbutton", background="#FFFFFF", foreground="#222832", font=(base_font, 11))
        style.configure("TRadiobutton", background="#FFFFFF", foreground="#222832", font=(base_font, 10))

    def _build_ui(self) -> None:
        # Header Banner
        header = tk.Frame(self, bg="#233247", padx=22, pady=16)
        header.pack(fill="x")
        tk.Label(
            header,
            text="디지털 3P 바인더 · 굿노트 PDF 자동 생성기",
            bg="#233247",
            fg="#FFFFFF",
            font=(self.base_font, 17, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            header,
            text="매년 원하는 연도의 목회자용 · 일반용 · 고등학생용 · 대학생용 하이퍼링크 PDF(18개월·66주·한국 공휴일/음력/24절기)를 자동 생성합니다.",
            bg="#233247",
            fg="#D6DEE8",
            font=(self.base_font, 10),
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        body = tk.Frame(self, bg="#F4F6FA", padx=18, pady=14)
        body.pack(fill="both", expand=True)

        # Card 1: Year & Editions
        card1 = tk.LabelFrame(
            body,
            text="  1. 연도 및 생성할 에디션 선택  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=14,
            pady=10,
            bd=1,
            relief="solid",
        )
        card1.pack(fill="x", pady=(0, 10))

        yr_row = tk.Frame(card1, bg="#FFFFFF")
        yr_row.pack(fill="x", pady=(0, 8))
        tk.Label(yr_row, text="생성 연도:", bg="#FFFFFF", fg="#222832", font=(self.base_font, 11, "bold")).pack(side="left")
        tk.Spinbox(
            yr_row,
            from_=2024,
            to=2050,
            textvariable=self.year_var,
            width=7,
            font=(self.base_font, 12, "bold"),
            justify="center",
        ).pack(side="left", padx=(8, 12))

        for quick_y in (2027, 2028, 2029, 2030):
            tk.Button(
                yr_row,
                text=f"{quick_y}년",
                command=lambda y=quick_y: self.year_var.set(y),
                bg="#EEF2F7",
                fg="#233247",
                font=(self.base_font, 10),
                padx=8,
                pady=2,
                relief="flat",
                cursor="hand2",
            ).pack(side="left", padx=3)

        ed_grid = tk.Frame(card1, bg="#FFFFFF")
        ed_grid.pack(fill="x")
        ed_descriptions = {
            "pastoral": "목회자용 (주일시작 기본 · 교회/예배/심방/양육 · 네이비 골드)",
            "business": "일반·비즈니스용 (월요일시작 기본 · 회사/직무/고객/성과 · 클래식 차콜)",
            "highschool": "고등학생용 (월요일시작 기본 · 국/영/수/탐구/모의성적표 · 로즈 블러시)",
            "university": "대학생용 (월요일시작 기본 · 전공/교양/팀플/GPA 4.5 · 라벤더 모브)",
        }
        for eid in EDITION_ORDER:
            row = tk.Frame(ed_grid, bg="#FFFFFF")
            row.pack(fill="x", pady=2)
            ttk.Checkbutton(
                row,
                text=ed_descriptions[eid],
                variable=self.edition_vars[eid],
            ).pack(side="left")

        # Card 2: Owner / Org / Week Start
        card2 = tk.LabelFrame(
            body,
            text="  2. 표지 이름 · 소속 · 주간 시작 요일 (선택)  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=14,
            pady=10,
            bd=1,
            relief="solid",
        )
        card2.pack(fill="x", pady=(0, 10))

        row_owner = tk.Frame(card2, bg="#FFFFFF")
        row_owner.pack(fill="x", pady=3)
        tk.Label(row_owner, text="소유자 이름:", width=11, anchor="w", bg="#FFFFFF", fg="#222832", font=(self.base_font, 10, "bold")).pack(side="left")
        tk.Entry(row_owner, textvariable=self.owner_var, width=22, font=(self.base_font, 11)).pack(side="left", padx=(0, 12))
        tk.Label(row_owner, text="소속(교회/학교):", width=12, anchor="w", bg="#FFFFFF", fg="#222832", font=(self.base_font, 10, "bold")).pack(side="left")
        tk.Entry(row_owner, textvariable=self.org_var, width=22, font=(self.base_font, 11)).pack(side="left")

        tk.Label(
            card2,
            text="※ 비워두면 각 에디션의 기본 표지 이름(목회자용: 이정록 목사/늘행복한교회 등)이 자동 적용됩니다.",
            bg="#FFFFFF",
            fg="#6B7484",
            font=(self.base_font, 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 6))

        row_wk = tk.Frame(card2, bg="#FFFFFF")
        row_wk.pack(fill="x")
        tk.Label(row_wk, text="주간 시작 요일:", width=11, anchor="w", bg="#FFFFFF", fg="#222832", font=(self.base_font, 10, "bold")).pack(side="left")
        for val, lbl in (
            ("auto", "자동 (목회=주일 / 기타=월요일)"),
            ("sun", "모두 주일 시작 (SUN)"),
            ("mon", "모두 월요일 시작 (MON)"),
        ):
            ttk.Radiobutton(row_wk, text=lbl, value=val, variable=self.week_start_var).pack(side="left", padx=(0, 10))

        # Card 3: Output Directory
        card3 = tk.LabelFrame(
            body,
            text="  3. PDF 저장 폴더  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=14,
            pady=8,
            bd=1,
            relief="solid",
        )
        card3.pack(fill="x", pady=(0, 10))
        row_dir = tk.Frame(card3, bg="#FFFFFF")
        row_dir.pack(fill="x")
        tk.Entry(row_dir, textvariable=self.out_dir_var, font=(self.base_font, 10)).pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Button(
            row_dir,
            text="폴더 변경",
            command=self._choose_dir,
            bg="#EEF2F7",
            fg="#233247",
            font=(self.base_font, 10, "bold"),
            padx=10,
            pady=3,
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            row_dir,
            text="폴더 열기",
            command=lambda: open_folder_in_os(Path(self.out_dir_var.get())),
            bg="#E6F1EC",
            fg="#245C49",
            font=(self.base_font, 10, "bold"),
            padx=10,
            pady=3,
            relief="flat",
            cursor="hand2",
        ).pack(side="left")

        # Action Bar + Progress
        act_row = tk.Frame(body, bg="#F4F6FA")
        act_row.pack(fill="x", pady=(2, 8))
        self.generate_btn = tk.Button(
            act_row,
            text="  선택한 에디션 굿노트 PDF 생성 시작  ",
            command=self._on_start_generate,
            bg="#233247",
            fg="#FFFFFF",
            activebackground="#344966",
            activeforeground="#FFFFFF",
            font=(self.base_font, 12, "bold"),
            padx=18,
            pady=8,
            relief="flat",
            cursor="hand2",
        )
        self.generate_btn.pack(side="left")

        self.status_label = tk.Label(
            act_row,
            text="준비 완료 · 생성 버튼을 누르세요.",
            bg="#F4F6FA",
            fg="#495362",
            font=(self.base_font, 10),
        )
        self.status_label.pack(side="left", padx=14)

        self.progress = ttk.Progressbar(body, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 8))

        # Live Verification Log
        log_frame = tk.Frame(body, bg="#FFFFFF", bd=1, relief="solid")
        log_frame.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_frame,
            height=8,
            bg="#1C222B",
            fg="#E5ECF5",
            font=("Menlo" if platform.system() == "Darwin" else "Consolas", 10),
            padx=10,
            pady=8,
            state="disabled",
            wrap="word",
        )
        self.log_text.pack(fill="both", expand=True)
        self._append_log("✓ 디지털 3P 바인더 PDF 생성기 준비 완료 (아이패드 굿노트 완벽 호환 442.2×615.12pt 벡터 엔진)")

    def _choose_dir(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.out_dir_var.get() or str(Path.home()))
        if chosen:
            self.out_dir_var.set(chosen)

    def _append_log(self, msg: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _on_start_generate(self) -> None:
        if self._is_running:
            return
        selected = [eid for eid in EDITION_ORDER if self.edition_vars[eid].get()]
        if not selected:
            messagebox.showwarning("에디션 선택", "최소 1개 이상의 에디션을 선택해 주세요.")
            return
        try:
            year = int(self.year_var.get())
            if year < 1950 or year > 2099:
                raise ValueError
        except ValueError:
            messagebox.showerror("연도 오류", "올바른 연도(1950~2099)를 입력해 주세요.")
            return

        out_dir = Path(self.out_dir_var.get().strip() or str(default_output_dir()))
        out_dir.mkdir(parents=True, exist_ok=True)
        self._last_output_dir = out_dir

        self._is_running = True
        self.generate_btn.configure(state="disabled", text="  생성 중... 잠시만 기다려 주세요  ")
        self.progress["value"] = 0
        self._append_log(f"\n=== {year}년 3P 바인더 PDF 생성 시작 ({len(selected)}종) ===")

        t = threading.Thread(
            target=self._worker_generate,
            args=(year, selected, out_dir, self.owner_var.get().strip(), self.org_var.get().strip(), self.week_start_var.get()),
            daemon=True,
        )
        t.start()

    def _worker_generate(
        self,
        year: int,
        selected: List[str],
        out_dir: Path,
        owner_input: str,
        org_input: str,
        week_start: str,
    ) -> None:
        total = len(selected)
        created_files: List[str] = []
        try:
            for idx, eid in enumerate(selected):
                ed = EDITIONS[eid]
                owner = owner_input if owner_input else ed.default_owner
                suffix = f"_{owner}" if owner else ""
                fname = f"디지털_3P바인더_{year}년_{ed.short_name}(아이패드_굿노트용){suffix}.pdf"
                out_path = out_dir / fname

                def on_prog(r: float, msg: str, base_idx: int = idx) -> None:
                    overall = ((base_idx + r) / total) * 100.0
                    self.after(0, lambda v=overall, m=msg: self._update_progress(v, m))

                res = generate_binder_pdf(
                    BuildOptions(
                        year=year,
                        edition_id=eid,
                        output_path=str(out_path),
                        owner_name=owner,
                        org_name=org_input,
                        week_start=week_start,
                    ),
                    progress_cb=on_prog,
                )
                rep = verify_pdf_integrity(res.output_path, year)
                created_files.append(fname)
                self.after(
                    0,
                    lambda f=fname, r=rep: self._append_log(
                        f"  ✓ {f}\n"
                        f"    → {r['pages']}p | 하이퍼링크 {r['total_links']:,}개 (오류 {r['broken_links']}건) | 목차 {r['outline_entries']}개 | {r['size_mb']}MB"
                    ),
                )

            self.after(0, lambda: self._on_finish(True, created_files, out_dir))
        except Exception as exc:
            self.after(0, lambda e=exc: self._on_finish(False, [], out_dir, str(e)))

    def _update_progress(self, pct: float, msg: str) -> None:
        self.progress["value"] = pct
        self.status_label.configure(text=msg)

    def _on_finish(self, ok: bool, files: List[str], out_dir: Path, error: str = "") -> None:
        self._is_running = False
        self.generate_btn.configure(state="normal", text="  선택한 에디션 굿노트 PDF 생성 시작  ")
        if ok:
            self.progress["value"] = 100
            self.status_label.configure(text=f"완료! 총 {len(files)}개 PDF 생성 및 검증 통과")
            self._append_log(f"=== 모든 작업 완료! 저장 위치: {out_dir} ===")
            if messagebox.askyesno(
                "생성 완료",
                f"총 {len(files)}개의 굿노트용 3P 바인더 PDF 생성과 링크 검증을 완료했습니다!\n\n저장 폴더를 바로 여시겠습니까?",
            ):
                open_folder_in_os(out_dir)
        else:
            self.status_label.configure(text="오류 발생")
            self._append_log(f"✗ 오류: {error}")
            messagebox.showerror("생성 오류", f"PDF 생성 중 오류가 발생했습니다:\n{error}")


def main() -> None:
    app = ThreePBinderGeneratorApp()
    app.mainloop()


if __name__ == "__main__":
    main()

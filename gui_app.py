#!/usr/bin/env python3
"""3P 바인더 굿노트 PDF 자동 생성기 — macOS & Windows 공용 데스크톱 앱 (Tkinter/ttk).

지원 기능:
- 연도 자유 선택 (2024~2050, 한국 공휴일·대체공휴일·음력·24절기 자동 계산)
- 저자 이름 [비워두기(공용/배포용)] 또는 [직접 지정(공통 일괄 / 에디션별 개별)] 선택
- 4종(목회자용·일반용·고등학생용·대학생용) 한꺼번에 생성 또는 각 에디션별 [단독 생성]
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Tuple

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
        self.geometry("820x780")
        self.minsize(760, 720)
        self.configure(bg="#F4F6FA")

        self._is_running = False
        self._last_output_dir = default_output_dir()

        # Core state vars
        self.year_var = tk.IntVar(value=2027)
        self.author_mode_var = tk.StringVar(value="custom")  # 'blank' | 'custom'
        self.common_owner_var = tk.StringVar(value="")
        self.week_start_var = tk.StringVar(value="auto")
        self.out_dir_var = tk.StringVar(value=str(self._last_output_dir))

        # Per-edition vars (checkbox, custom owner, custom org)
        self.edition_vars: Dict[str, tk.BooleanVar] = {}
        self.owner_vars: Dict[str, tk.StringVar] = {}
        self.org_vars: Dict[str, tk.StringVar] = {}
        self.owner_entries: Dict[str, tk.Entry] = {}
        self.org_entries: Dict[str, tk.Entry] = {}
        self.solo_buttons: Dict[str, tk.Button] = {}

        for eid in EDITION_ORDER:
            ed = EDITIONS[eid]
            self.edition_vars[eid] = tk.BooleanVar(value=True)
            self.owner_vars[eid] = tk.StringVar(value=ed.default_owner)
            self.org_vars[eid] = tk.StringVar(value=ed.default_org)

        self._setup_styles()
        self._build_ui()
        self._sync_author_mode_ui()
        self._update_batch_button_label()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        for theme in ("aqua", "vista", "clam"):
            if theme in style.theme_names():
                style.theme_use(theme)
                break
        base_font = "Apple SD Gothic Neo" if platform.system() == "Darwin" else "Malgun Gothic"
        self.base_font = base_font
        style.configure("TFrame", background="#F4F6FA")
        style.configure("TLabel", background="#F4F6FA", foreground="#222832", font=(base_font, 11))
        style.configure("TCheckbutton", background="#FFFFFF", foreground="#222832", font=(base_font, 10, "bold"))
        style.configure("TRadiobutton", background="#FFFFFF", foreground="#222832", font=(base_font, 10))

    def _build_ui(self) -> None:
        # Header Banner
        header = tk.Frame(self, bg="#233247", padx=22, pady=14)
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
            text="저자 이름 비우기/직접 지정 · 4종 일괄 생성 또는 에디션별 단독 생성 · 매년 공휴일/음력/24절기 자동 반영",
            bg="#233247",
            fg="#D6DEE8",
            font=(self.base_font, 10),
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        body = tk.Frame(self, bg="#F4F6FA", padx=16, pady=12)
        body.pack(fill="both", expand=True)

        # Card 1: Year & Week Start
        card1 = tk.LabelFrame(
            body,
            text="  1. 연도 및 주간 시작 요일  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=12,
            pady=8,
            bd=1,
            relief="solid",
        )
        card1.pack(fill="x", pady=(0, 8))

        yr_row = tk.Frame(card1, bg="#FFFFFF")
        yr_row.pack(fill="x", pady=(0, 6))
        tk.Label(yr_row, text="생성 연도:", bg="#FFFFFF", fg="#222832", font=(self.base_font, 10, "bold")).pack(side="left")
        tk.Spinbox(
            yr_row,
            from_=2024,
            to=2050,
            textvariable=self.year_var,
            width=7,
            font=(self.base_font, 12, "bold"),
            justify="center",
        ).pack(side="left", padx=(8, 10))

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
            ).pack(side="left", padx=2)

        row_wk = tk.Frame(card1, bg="#FFFFFF")
        row_wk.pack(fill="x")
        tk.Label(row_wk, text="주간 시작:", bg="#FFFFFF", fg="#222832", font=(self.base_font, 10, "bold")).pack(side="left", padx=(0, 8))
        for val, lbl in (
            ("auto", "자동 (목회=주일 / 기타=월요일)"),
            ("sun", "모두 주일 시작 (SUN)"),
            ("mon", "모두 월요일 시작 (MON)"),
        ):
            ttk.Radiobutton(row_wk, text=lbl, value=val, variable=self.week_start_var).pack(side="left", padx=(0, 10))

        # Card 2: Author Name Mode + Per-Edition Solo & Batch Controls
        card2 = tk.LabelFrame(
            body,
            text="  2. 바인더 저자 이름 설정 & 에디션별 단독/일괄 생성  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=12,
            pady=8,
            bd=1,
            relief="solid",
        )
        card2.pack(fill="x", pady=(0, 8))

        # Author mode radio bar
        mode_row = tk.Frame(card2, bg="#F6F8FB", padx=8, pady=6)
        mode_row.pack(fill="x", pady=(0, 8))
        tk.Label(mode_row, text="저자 표기 방식:", bg="#F6F8FB", fg="#233247", font=(self.base_font, 10, "bold")).pack(side="left", padx=(0, 8))
        ttk.Radiobutton(
            mode_row,
            text="저자 이름 비워두기 (공용·배포·선물용)",
            value="blank",
            variable=self.author_mode_var,
            command=self._sync_author_mode_ui,
        ).pack(side="left", padx=(0, 14))
        ttk.Radiobutton(
            mode_row,
            text="저자 이름 직접 지정 (비운 칸만 자동 생략)",
            value="custom",
            variable=self.author_mode_var,
            command=self._sync_author_mode_ui,
        ).pack(side="left")

        # Quick helper toolbar (Select All / Deselect / Apply Common Name / Clear Names)
        helper_row = tk.Frame(card2, bg="#FFFFFF")
        helper_row.pack(fill="x", pady=(0, 8))

        tk.Button(
            helper_row,
            text="전체 선택 (4종)",
            command=self._select_all_editions,
            bg="#EEF2F7",
            fg="#233247",
            font=(self.base_font, 9, "bold"),
            padx=8,
            pady=2,
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            helper_row,
            text="전체 해제",
            command=self._deselect_all_editions,
            bg="#F3F4F6",
            fg="#4B5563",
            font=(self.base_font, 9),
            padx=8,
            pady=2,
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=(0, 12))

        tk.Label(helper_row, text="공통 저자명:", bg="#FFFFFF", fg="#4B5563", font=(self.base_font, 9, "bold")).pack(side="left", padx=(0, 4))
        self.common_owner_entry = tk.Entry(helper_row, textvariable=self.common_owner_var, width=15, font=(self.base_font, 10))
        self.common_owner_entry.pack(side="left", padx=(0, 4))
        self.apply_common_btn = tk.Button(
            helper_row,
            text="4종 일괄 적용",
            command=self._apply_common_owner,
            bg="#E6EEF8",
            fg="#1F4A7C",
            font=(self.base_font, 9, "bold"),
            padx=8,
            pady=2,
            relief="flat",
            cursor="hand2",
        )
        self.apply_common_btn.pack(side="left", padx=(0, 4))
        self.clear_names_btn = tk.Button(
            helper_row,
            text="저자명 모두 비우기",
            command=self._clear_all_owners,
            bg="#FDF0EE",
            fg="#9C3830",
            font=(self.base_font, 9, "bold"),
            padx=8,
            pady=2,
            relief="flat",
            cursor="hand2",
        )
        self.clear_names_btn.pack(side="left")

        # Table header for 4 editions
        tbl = tk.Frame(card2, bg="#FFFFFF")
        tbl.pack(fill="x")
        tbl.columnconfigure(0, weight=0, minsize=130)
        tbl.columnconfigure(1, weight=1, minsize=165)
        tbl.columnconfigure(2, weight=1, minsize=165)
        tbl.columnconfigure(3, weight=0, minsize=95)

        headers = ["에디션 (선택)", "저자 이름 (비우면 미표기)", "소속 / 교회 / 학교명", "개별 생성"]
        for ci, htxt in enumerate(headers):
            tk.Label(
                tbl,
                text=htxt,
                bg="#EEF2F7",
                fg="#334155",
                font=(self.base_font, 9, "bold"),
                anchor="w" if ci < 3 else "center",
                padx=6,
                pady=4,
            ).grid(row=0, column=ci, sticky="ew", padx=2, pady=(0, 4))

        ed_labels = {
            "pastoral": "목회자용 (주일)",
            "business": "일반·비즈니스",
            "highschool": "고등학생용",
            "university": "대학생용",
        }
        ed_btn_colors = {
            "pastoral": "#233247",
            "business": "#4E4C52",
            "highschool": "#9B566C",
            "university": "#5E4A75",
        }

        for r_idx, eid in enumerate(EDITION_ORDER, start=1):
            ttk.Checkbutton(
                tbl,
                text=ed_labels[eid],
                variable=self.edition_vars[eid],
                command=self._update_batch_button_label,
            ).grid(row=r_idx, column=0, sticky="w", padx=4, pady=3)

            owner_e = tk.Entry(tbl, textvariable=self.owner_vars[eid], font=(self.base_font, 10))
            owner_e.grid(row=r_idx, column=1, sticky="ew", padx=4, pady=3)
            self.owner_entries[eid] = owner_e

            org_e = tk.Entry(tbl, textvariable=self.org_vars[eid], font=(self.base_font, 10))
            org_e.grid(row=r_idx, column=2, sticky="ew", padx=4, pady=3)
            self.org_entries[eid] = org_e

            solo_btn = tk.Button(
                tbl,
                text="단독 생성",
                command=lambda target_id=eid: self._start_generate([target_id]),
                bg=ed_btn_colors[eid],
                fg="#FFFFFF",
                activebackground="#3B4D66",
                activeforeground="#FFFFFF",
                font=(self.base_font, 9, "bold"),
                padx=10,
                pady=3,
                relief="flat",
                cursor="hand2",
            )
            solo_btn.grid(row=r_idx, column=3, sticky="ew", padx=4, pady=3)
            self.solo_buttons[eid] = solo_btn

        # Card 3: Output Directory
        card3 = tk.LabelFrame(
            body,
            text="  3. PDF 저장 폴더  ",
            bg="#FFFFFF",
            fg="#233247",
            font=(self.base_font, 11, "bold"),
            padx=12,
            pady=7,
            bd=1,
            relief="solid",
        )
        card3.pack(fill="x", pady=(0, 8))
        row_dir = tk.Frame(card3, bg="#FFFFFF")
        row_dir.pack(fill="x")
        tk.Entry(row_dir, textvariable=self.out_dir_var, font=(self.base_font, 10)).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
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

        # Main Action Bar (Selected Batch + All 4 One-Click)
        act_row = tk.Frame(body, bg="#F4F6FA")
        act_row.pack(fill="x", pady=(2, 6))

        self.generate_selected_btn = tk.Button(
            act_row,
            text="  선택한 4종 일괄 생성  ",
            command=self._on_generate_selected,
            bg="#233247",
            fg="#FFFFFF",
            activebackground="#344966",
            activeforeground="#FFFFFF",
            font=(self.base_font, 11, "bold"),
            padx=16,
            pady=7,
            relief="flat",
            cursor="hand2",
        )
        self.generate_selected_btn.pack(side="left", padx=(0, 8))

        self.generate_all_btn = tk.Button(
            act_row,
            text="  4종 모두 한번에 생성  ",
            command=lambda: self._start_generate(list(EDITION_ORDER)),
            bg="#2F6F63",
            fg="#FFFFFF",
            activebackground="#23574D",
            activeforeground="#FFFFFF",
            font=(self.base_font, 11, "bold"),
            padx=14,
            pady=7,
            relief="flat",
            cursor="hand2",
        )
        self.generate_all_btn.pack(side="left")

        self.status_label = tk.Label(
            act_row,
            text="준비 완료 · 개별 [단독 생성] 또는 일괄 생성을 누르세요.",
            bg="#F4F6FA",
            fg="#495362",
            font=(self.base_font, 10),
        )
        self.status_label.pack(side="left", padx=12)

        self.progress = ttk.Progressbar(body, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 6))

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
        self._append_log(
            "✓ 준비 완료 — [저자 이름 비워두기]로 공용 배포본을 만들거나, 에디션별 이름을 지정해 단독/일괄 생성할 수 있습니다."
        )

    def _sync_author_mode_ui(self) -> None:
        is_blank = self.author_mode_var.get() == "blank"
        state = "disabled" if is_blank else "normal"
        self.common_owner_entry.configure(state=state)
        self.apply_common_btn.configure(state=state)
        self.clear_names_btn.configure(state=state)
        for eid in EDITION_ORDER:
            self.owner_entries[eid].configure(state=state)

    def _select_all_editions(self) -> None:
        for eid in EDITION_ORDER:
            self.edition_vars[eid].set(True)
        self._update_batch_button_label()

    def _deselect_all_editions(self) -> None:
        for eid in EDITION_ORDER:
            self.edition_vars[eid].set(False)
        self._update_batch_button_label()

    def _apply_common_owner(self) -> None:
        val = self.common_owner_var.get().strip()
        for eid in EDITION_ORDER:
            self.owner_vars[eid].set(val)
        self._append_log(f"• 4종 공통 저자명 적용: '{val or '(비움)'}'")

    def _clear_all_owners(self) -> None:
        self.common_owner_var.set("")
        for eid in EDITION_ORDER:
            self.owner_vars[eid].set("")
        self._append_log("• 4종 저자명을 모두 비웠습니다 (표지·하단 저자명 미표기).")

    def _update_batch_button_label(self) -> None:
        cnt = sum(1 for eid in EDITION_ORDER if self.edition_vars[eid].get())
        self.generate_selected_btn.configure(text=f"  선택한 {cnt}종 일괄 생성  ")

    def _choose_dir(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.out_dir_var.get() or str(Path.home()))
        if chosen:
            self.out_dir_var.set(chosen)

    def _append_log(self, msg: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_controls_running(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        self.generate_selected_btn.configure(state=state)
        self.generate_all_btn.configure(state=state)
        for btn in self.solo_buttons.values():
            btn.configure(state=state)

    def _on_generate_selected(self) -> None:
        selected = [eid for eid in EDITION_ORDER if self.edition_vars[eid].get()]
        if not selected:
            messagebox.showwarning("에디션 선택", "일괄 생성할 에디션을 1개 이상 체크하거나, 각 줄의 [단독 생성] 버튼을 눌러주세요.")
            return
        self._start_generate(selected)

    def _start_generate(self, target_editions: List[str]) -> None:
        if self._is_running:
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

        is_blank_mode = self.author_mode_var.get() == "blank"
        jobs: List[Tuple[str, str, str]] = []
        for eid in target_editions:
            owner_val = "" if is_blank_mode else self.owner_vars[eid].get().strip()
            org_val = self.org_vars[eid].get().strip()
            jobs.append((eid, owner_val, org_val))

        self._is_running = True
        self._set_controls_running(True)
        self.progress["value"] = 0
        mode_desc = "저자명 비움" if is_blank_mode else "지정/개별 저자명"
        names = ", ".join(EDITIONS[eid].short_name for eid in target_editions)
        self._append_log(f"\n=== {year}년 PDF 생성 시작 [{names}] ({mode_desc}) ===")

        t = threading.Thread(
            target=self._worker_generate,
            args=(year, jobs, out_dir, self.week_start_var.get()),
            daemon=True,
        )
        t.start()

    def _worker_generate(
        self,
        year: int,
        jobs: List[Tuple[str, str, str]],
        out_dir: Path,
        week_start: str,
    ) -> None:
        total = len(jobs)
        created_files: List[str] = []
        try:
            for idx, (eid, owner, org) in enumerate(jobs):
                ed = EDITIONS[eid]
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
                        owner_name=owner,  # "" = 저자명 비움, "이름" = 지정 이름
                        org_name=org,
                        week_start=week_start,
                    ),
                    progress_cb=on_prog,
                )
                rep = verify_pdf_integrity(res.output_path, year)
                created_files.append(fname)
                author_tag = f"저자: {owner}" if owner else "저자: (비움)"
                self.after(
                    0,
                    lambda f=fname, r=rep, at=author_tag: self._append_log(
                        f"  ✓ {f}\n"
                        f"    → {at} | {r['pages']}p | 하이퍼링크 {r['total_links']:,}개 (오류 {r['broken_links']}건) | {r['size_mb']}MB"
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
        self._set_controls_running(False)
        self._update_batch_button_label()
        if ok:
            self.progress["value"] = 100
            self.status_label.configure(text=f"완료! {len(files)}개 PDF 생성 및 링크 검증 통과")
            self._append_log(f"=== 완료! 저장 폴더: {out_dir} ===")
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

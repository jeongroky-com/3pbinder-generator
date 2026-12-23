"""Full Hyperlinked Digital 3P Binder PDF Builder for GoodNotes (iPad / Tablet / Desktop).

Generates ~255-page crisp vector PDFs with exact 442.2 x 615.12 pt iPad 3P Binder dimensions,
5,000+ working internal hyperlinks, hierarchical GoodNotes outlines, dynamic Korean holidays,
lunar 1st/15th markers, 24 solar terms, and full 4-edition customization for ANY year.
"""
from __future__ import annotations

import calendar
import datetime as dt
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from core.calendar_kr import (
    KoreanYearCalendarData,
    MONTH_NAMES_EN,
    MONTH_SHORT_EN,
)
from core.editions import EDITIONS, EditionSpec
from core.pdf_primitives import (
    CONTENT_L,
    CONTENT_R,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SERIF,
    FONT_SERIF_BOLD,
    PAGE_H,
    PAGE_W,
    SHEET_RIGHT,
    SHEET_TOP,
    add_internal_link,
    draw_3p_emblem,
    draw_binder_chrome,
    draw_five_symbol_legend,
    draw_geometric_medallion,
    draw_line_top,
    draw_rect_top,
    draw_text_top,
    ensure_fonts_registered,
    hex_alpha,
    ty,
)

DAY_EN_MON = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
DAY_EN_SUN = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]


@dataclass
class BuildOptions:
    year: int
    edition_id: str  # 'pastoral' | 'business' | 'highschool' | 'university'
    output_path: str
    owner_name: Optional[str] = None  # None = 에디션 기본값, "" = 저자 이름 비워두기, "홍길동" = 지정 이름
    org_name: Optional[str] = None  # None = 에디션 기본값, "" = 소속 비워두기, "늘행복한교회" = 지정 소속
    week_start: str = "auto"  # 'auto' | 'sun' | 'mon'


@dataclass
class BuildResult:
    output_path: str
    edition_id: str
    year: int
    total_pages: int
    total_links: int
    outline_count: int
    file_size_bytes: int


class ThreePBinderPDFBuilder:
    def __init__(
        self,
        options: BuildOptions,
        progress_cb: Optional[Callable[[float, str], None]] = None,
    ) -> None:
        ensure_fonts_registered()
        if options.edition_id not in EDITIONS:
            raise ValueError(f"알 수 없는 에디션: {options.edition_id}")
        self.opt = options
        self.edition: EditionSpec = EDITIONS[options.edition_id]
        self.year = int(options.year)
        self.week_start = (
            self.edition.default_week_start if options.week_start == "auto" else options.week_start
        )
        self.owner_name = (
            self.edition.default_owner if options.owner_name is None else options.owner_name
        ).strip()
        self.org_name = (
            self.edition.default_org if options.org_name is None else options.org_name
        ).strip()
        self.owner_footer = (
            f"나는 이 바인더의 저자 {self.owner_name} 입니다."
            if self.owner_name
            else f"{self.year} {self.edition.name_ko}"
        )
        self.cal = KoreanYearCalendarData(self.year, self.week_start)
        self.progress_cb = progress_cb
        self.dest_map: Dict[str, str] = {}
        self._page_count = 0
        self._link_count = 0
        self._init_dest_map()

    def _init_dest_map(self) -> None:
        """All named destinations are registered deterministically so forward/backward links never break."""
        keys = [
            "cover",
            "declaration",
            "guide",
            "menu",
            "stickers",
            "top_custom",
            "l1_knowhow",
            "l1_dream_q",
            "l1_dream_list",
            "l1_mission",
            "l1_vision",
            "l1_lifeplan",
            "yearly_cal",
            "l1_yearly_h1",
            "l1_yearly_h2",
            "l1_anniversary",
            "l1_yearly_plan",
            "l1_yearly_oate",
            "l2_manual",
            "l3_todo",
            "l3_3p",
            "l3_grid",
            "l3_lined",
            "l3_blank",
            "l4_idea",
            "l4_think",
            "l4_thanks",
            "l4_yearly_thanks",
            "l5_booklist",
            "l5_recommend",
            "l5_bkj1",
            "l5_bkj2",
            "l5_quotes",
            "l6_schedule",
            "l7_sub0",
            "l7_sub1",
            "l7_sub2",
            "l8_personal",
            "l8_career",
            "l8_culture",
            "l8_ledger",
            "back_cover",
        ]
        for i in range(8):
            keys.append(f"top_{i}")
            keys.append(f"life_{i}")
        for y, m in self.cal.months_18:
            keys.append(f"month_{y}_{m:02d}")
        for wk in self.cal.weeks:
            keys.append(f"week_{wk.index}_L")
            keys.append(f"week_{wk.index}_R")
        self.dest_map = {k: k for k in keys}

    def _emit_progress(self, ratio: float, msg: str) -> None:
        if self.progress_cb:
            self.progress_cb(max(0.0, min(1.0, ratio)), msg)

    def _begin_page(
        self,
        c: Canvas,
        dest: Optional[str] = None,
        outline_title: Optional[str] = None,
        outline_level: int = 0,
        active_top_idx: Optional[int] = None,
        active_life_idx: Optional[int] = None,
        all_life_colored: bool = False,
        menu_active: bool = False,
        calendar_active: bool = False,
        sheet_bg: str = "#FFFFFF",
    ) -> None:
        if self._page_count > 0:
            c.showPage()
        self._page_count += 1
        if dest:
            c.bookmarkPage(dest)
            if outline_title:
                c.addOutlineEntry(outline_title, dest, level=outline_level, closed=(outline_level == 0))
        draw_binder_chrome(
            c=c,
            edition=self.edition,
            year=self.year,
            dest_map=self.dest_map,
            active_top_idx=active_top_idx,
            active_life_idx=active_life_idx,
            all_life_colored=all_life_colored,
            menu_active=menu_active,
            calendar_active=calendar_active,
            sheet_bg=sheet_bg,
            owner_footer=self.owner_footer,
        )

    def build(self) -> BuildResult:
        out_path = Path(self.opt.output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        c = Canvas(str(out_path), pagesize=(PAGE_W, PAGE_H), pageCompression=1)
        c.setTitle(f"{self.year} {self.edition.name_ko}")
        c.setAuthor(self.owner_name or "3P Binder Generator")
        c.setSubject(f"GoodNotes Hyperlinked 3P Binder ({self.edition.short_name}, {self.year})")

        self._emit_progress(0.03, f"[{self.edition.short_name}] 표지 및 전체 메뉴 생성 중...")
        self._page_front_cover(c)
        self._page_declaration(c)
        self._page_quick_guide(c)
        self._page_menu(c)
        self._page_stickers(c)

        self._emit_progress(0.10, f"[{self.edition.short_name}] 상단 8+1 인덱스 속지 생성 중...")
        self._build_top_sections(c)

        self._emit_progress(0.18, f"[{self.edition.short_name}] 1. {self.edition.life_tabs[0].label} · 18개월 월간계획 생성 중...")
        self._build_life1_section(c)

        self._emit_progress(0.42, f"[{self.edition.short_name}] 2. {self.edition.life_tabs[1].label} · {len(self.cal.weeks)}주(15개월) 주간계획 생성 중...")
        self._build_life2_weekly(c)

        self._emit_progress(0.80, f"[{self.edition.short_name}] 3~5. 메모 · 생각 · 지식 속지 생성 중...")
        self._build_life3_memo(c)
        self._build_life4_think(c)
        self._build_life5_knowledge(c)

        self._emit_progress(0.90, f"[{self.edition.short_name}] 6~8. 프로젝트 · 커뮤니티 · 나의역사 생성 중...")
        self._build_life6_project(c)
        self._build_life7_community(c)
        self._build_life8_mystory(c)

        self._page_back_cover(c)

        self._emit_progress(0.97, f"[{self.edition.short_name}] PDF 저장 및 최종 검증 중...")
        c.save()

        # Verify cleanly with PyMuPDF
        import fitz

        doc = fitz.open(str(out_path))
        total_pages = len(doc)
        total_links = sum(len(p.get_links()) for p in doc)
        outline_count = len(doc.get_toc())
        doc.close()

        self._emit_progress(1.0, f"[{self.edition.short_name}] 완료! ({total_pages}p · 하이퍼링크 {total_links:,}개)")
        return BuildResult(
            output_path=str(out_path),
            edition_id=self.edition.id,
            year=self.year,
            total_pages=total_pages,
            total_links=total_links,
            outline_count=outline_count,
            file_size_bytes=out_path.stat().st_size,
        )

    # =========================================================================
    # FRONT MATTER: COVER, DECLARATION, QUICK GUIDE, MENU (85+ LINKS), STICKERS
    # =========================================================================
    def _page_front_cover(self, c: Canvas) -> None:
        e = self.edition
        self._begin_page(
            c,
            dest="cover",
            outline_title=f"{self.year} {e.name_ko} 표지",
            outline_level=0,
            all_life_colored=True,
            sheet_bg=e.cover_bg,
        )
        # 4x6 Geometric medallion grid matching original p.1 (leaving center 2x2 open for title!)
        cols_x = [72.0, 162.0, 254.0, 344.0]
        rows_y = [112.0, 194.0, 276.0, 358.0, 440.0, 514.0]
        idx = 0
        for r, cy in enumerate(rows_y):
            for col_i, cx in enumerate(cols_x):
                if r in (2, 3) and col_i in (1, 2):
                    continue
                draw_geometric_medallion(
                    c,
                    cx,
                    cy,
                    radius=18.5,
                    kind=idx,
                    color=e.cover_accent if idx % 3 == 0 else e.cover_pattern_color,
                    alpha=0.58 if idx % 3 == 0 else 0.72,
                )
                idx += 1

        cx = SHEET_RIGHT / 2.0
        # Dynamic Year (large bold center)
        draw_text_top(c, cx, 266.0, str(self.year), font=FONT_SANS_BOLD, size=24.0, color=e.cover_accent, align="center")
        # Title line 1 (outlined/light serif elegance)
        draw_text_top(
            c,
            cx,
            302.0,
            e.cover_title_line1,
            font=FONT_SERIF_BOLD,
            size=24.0 if len(e.cover_title_line1) <= 10 else 19.0,
            color="#FFFFFF",
            align="center",
        )
        # Title line 2 (bold strong identity)
        draw_text_top(
            c,
            cx,
            336.0,
            e.cover_title_line2,
            font=FONT_SANS_BOLD,
            size=26.0 if len(e.cover_title_line2) <= 10 else 21.0,
            color="#FFFFFF",
            align="center",
        )
        # Edition Korean Subtitle & Tagline
        draw_line_top(c, cx - 72, 350.0, cx + 72, 350.0, color=e.cover_accent, width=0.8)
        draw_text_top(c, cx, 366.0, e.cover_tagline, font=FONT_SANS, size=7.2, color="#EEF1F6", align="center")

        # Owner / Organization badge
        owner_line = " · ".join(x for x in (self.org_name, self.owner_name) if x)
        if owner_line:
            draw_text_top(c, cx, 385.0, owner_line, font=FONT_SERIF_BOLD, size=9.2, color=e.cover_accent, align="center")

        # Bottom emblem
        draw_3p_emblem(c, cx, 574.0, color="#FFFFFF", scale=1.05)

    def _page_declaration(self, c: Canvas) -> None:
        e = self.edition
        self._begin_page(
            c,
            dest="declaration",
            outline_title="저자 선언 · 연간 표어",
            outline_level=1,
            all_life_colored=True,
            sheet_bg="#FAFBFD",
        )
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx, 98.0, f"{self.year}  {e.short_name} 3P BINDER", font=FONT_SANS_BOLD, size=10.5, color=e.yearly_accent, align="center")
        draw_text_top(
            c,
            cx,
            134.0,
            f"나는 이 바인더의 저자  {self.owner_name or '____________'}  입니다.",
            font=FONT_SERIF_BOLD,
            size=14.0,
            color="#242930",
            align="center",
        )
        draw_line_top(c, 58.0, 148.0, 358.0, 148.0, color=e.yearly_accent, width=0.8)

        # Info cards
        fields = [
            ("올해의 표어 / 핵심 말씀 · 좌우명", 64.0),
            (f"{self.year}년 반드시 이루고 싶은 3가지 핵심 목표", 104.0),
            ("소속 · 연락처 · 비상 시 분실 안내", 82.0),
            ("이 바인더를 펼칠 때마다 기억할 나의 다짐", 92.0),
        ]
        y = 176.0
        for label, h in fields:
            draw_rect_top(c, 36.0, y, 344.0, h, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.65, radius=6.0)
            draw_rect_top(c, 36.0, y, 344.0, 18.0, fill=e.blue_zone_fill, stroke="#CFD5DF", stroke_w=0.5, radius=4.0)
            draw_text_top(c, 46.0, y + 12.2, label, font=FONT_SANS_BOLD, size=7.3, color=e.yearly_accent)
            # Ruled lines inside card
            ly = y + 34.0
            while ly < y + h - 8:
                draw_line_top(c, 46.0, ly, 370.0, ly, color="#E4E8EE", width=0.45, dash=[2, 2])
                ly += 18.0
            y += h + 14.0

        draw_3p_emblem(c, cx, 578.0, color="#6A727E", scale=0.85)

    def _page_quick_guide(self, c: Canvas) -> None:
        e = self.edition
        self._begin_page(
            c,
            dest="guide",
            outline_title="3P 바인더 · 굿노트 활용 가이드",
            outline_level=1,
            all_life_colored=True,
            sheet_bg="#FFFFFF",
        )
        draw_text_top(c, CONTENT_L, 52.0, f"{self.year} 3P BINDER & GOODNOTES GUIDE", font=FONT_SANS_BOLD, size=12.0, color=e.yearly_accent)
        draw_text_top(c, CONTENT_L, 66.0, e.manual_headline, font=FONT_SANS, size=7.2, color="#5C6470")
        draw_line_top(c, CONTENT_L, 74.0, CONTENT_R, 74.0, color=e.yearly_accent, width=0.8)

        # 1. GoodNotes Hyperlink Navigation Guide
        draw_text_top(c, CONTENT_L, 92.0, "1. 굿노트 하이퍼링크 100% 활용법", font=FONT_SANS_BOLD, size=8.6, color="#232830")
        tips = [
            "• 굿노트 상단 [읽기 모드(펜 아이콘 해제)] 또는 손가락 터치로 상단 8개 탭·우측 8개 세로 탭을 누르면 즉시 이동합니다.",
            "• 우측 상단 [≡] 아이콘은 전체 메뉴(MENU)로, [달력 YYYY] 아이콘은 18개월 연간 캘린더로 어디서나 바로 점프합니다.",
            "• 연간 캘린더에서 원하는 월을 누르면 월간계획으로, 월간계획의 주간 행을 누르면 해당 주차 주간계획으로 이동합니다.",
            "• 주간계획 왼쪽 상단 [월/Review Monthly]를 누르면 해당 월간계획으로 즉시 돌아옵니다.",
            "• 굿노트 왼쪽 [개요(Outline)] 패널에 모든 섹션과 월간/주간 북마크가 정리되어 있습니다.",
        ]
        y = 107.0
        for t in tips:
            draw_text_top(c, CONTENT_L + 4, y, t, font=FONT_SANS, size=6.6, color="#424954")
            y += 13.0

        # 2. Recommended 5-Color Highlighter Presets
        y += 10.0
        draw_text_top(c, CONTENT_L, y, "2. 굿노트 권장 5색 형광펜 컬러 체크 (매뉴얼 표준 HEX)", font=FONT_SANS_BOLD, size=8.6, color="#232830")
        y += 12.0
        for hex_col, title, meaning, tip in e.manual_colors:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 26.0, fill="#F9FAFC", stroke="#E1E5EC", stroke_w=0.5, radius=4.0)
            draw_rect_top(c, CONTENT_L + 6, y + 6, 26.0, 14.0, fill=hex_col, radius=3.0)
            draw_text_top(c, CONTENT_L + 38, y + 11.5, f"{title}  ({hex_col})", font=FONT_SANS_BOLD, size=6.9, color="#252A32")
            draw_text_top(c, CONTENT_L + 38, y + 21.5, f"{meaning}  |  {tip}", font=FONT_SANS, size=6.0, color="#58606B")
            y += 30.0

        # 3. GoodNotes Pen & Feedback Symbol Presets
        y += 8.0
        draw_text_top(c, CONTENT_L, y, "3. 권장 펜 프리셋 & 5종 피드백 기호", font=FONT_SANS_BOLD, size=8.6, color="#232830")
        y += 14.0
        draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 48.0, fill=e.blue_zone_fill, stroke="#CFD8E3", stroke_w=0.5, radius=5.0)
        draw_text_top(c, CONTENT_L + 10, y + 14.0, "• 펜 설정: 만년필 (굵기 0.25mm / 0.5mm / 1.0mm) · 색상 검정(#000000), 빨강(#D20000), 파랑(#007AFF)", font=FONT_SANS, size=6.5, color="#333C48")
        draw_text_top(c, CONTENT_L + 10, y + 27.0, "• 형광펜 설정: 직선으로 그리기 ON (굵기 1.0mm / 3.0mm / 7.0mm) · 지우개: 획 지우개 권장", font=FONT_SANS, size=6.5, color="#333C48")
        draw_text_top(c, CONTENT_L + 10, y + 40.0, "• 5종 기호: □ 중요한 일   / 진행중   X 완료   — 취소   → 연기·위임 (다음날/다음주로 이월)", font=FONT_SANS_BOLD, size=6.6, color=e.yearly_accent)

        # 4. 2027 Key Korean Calendar Info
        y += 62.0
        draw_text_top(c, CONTENT_L, y, f"4. {self.year}년 바인더 구성 요약", font=FONT_SANS_BOLD, size=8.6, color="#232830")
        y += 13.0
        week_mode_label = "주일 시작 (SUN~WED / THU~SAT)" if self.week_start == "sun" else "월요일 시작 (MON~WED / THU~SUN)"
        summary_lines = [
            f"• 수록 기간: {self.year - 1}년 10월 ~ {self.year + 1}년 3월 (18개월 월간계획) / {self.year - 1}년 10월 ~ {self.year}년 12월 ({len(self.cal.weeks)}주 주간계획)",
            f"• 주간 배열: {week_mode_label} · 한국 공휴일 + 대체공휴일 + 24절기 + 음력(1일·15일) 자동 표기",
            "• 스티커 페이지(p.5): 굿노트 올가미 도구로 원하는 스티커를 감싼 뒤 [복사 → 붙여넣기]하여 자유롭게 꾸미세요.",
        ]
        for ln in summary_lines:
            draw_text_top(c, CONTENT_L + 4, y, ln, font=FONT_SANS, size=6.5, color="#424954")
            y += 13.5

    def _page_menu(self, c: Canvas) -> None:
        """Exact replica of original p.4 MENU (전체 메뉴) with 80+ clickable internal hyperlinks!"""
        e = self.edition
        self._begin_page(
            c,
            dest="menu",
            outline_title="MENU (전체 메뉴)",
            outline_level=0,
            all_life_colored=True,
            menu_active=True,
            sheet_bg=e.menu_bg,
        )
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx - 18.0, 62.0, "MENU", font=FONT_SANS_BOLD, size=18.0, color="#23262C", align="center")
        draw_text_top(c, cx + 38.0, 61.0, "(전체 메뉴)", font=FONT_SANS_BOLD, size=9.0, color="#3E434C", align="center")
        draw_line_top(c, 42.0, 72.0, 374.0, 72.0, color="#9FA5AF", width=0.6)
        draw_text_top(c, cx, 89.0, "각 주제를 누르시면 해당 페이지로 바로 이동합니다.", font=FONT_SANS_BOLD, size=8.0, color="#2E323A", align="center")

        # Work / Ministry / Study Index Section (8 + 1 Custom)
        work_heading = {
            "pastoral": "Ministry Style 인덱스 바로가기",
            "business": "Work Style 인덱스 바로가기",
            "highschool": "Study Subject 인덱스 바로가기",
            "university": "Campus Major 인덱스 바로가기",
        }[e.id]
        draw_text_top(c, 74.0, 120.0, work_heading, font=FONT_SANS_BOLD, size=9.2, color=e.menu_work_accent)

        pill_w = 62.0
        pill_h = 18.0
        pill_gap_x = 8.0
        pill_start_x = 74.0
        for i, tab in enumerate(e.top_tabs):
            row = i // 4
            col = i % 4
            px = pill_start_x + col * (pill_w + pill_gap_x)
            py = 130.0 + row * 23.0
            draw_rect_top(c, px, py, pill_w, pill_h, fill="#FFFFFF", stroke="#9EA4AE", stroke_w=0.6, radius=5.0)
            draw_text_top(c, px + pill_w / 2.0, py + 11.8, tab.label, font=FONT_SANS_BOLD, size=7.2, color="#292D34", align="center")
            add_internal_link(c, self.dest_map[f"top_{i}"], px, py, px + pill_w, py + pill_h)

        # 9th Custom blank tab pill
        cpx, cpy = pill_start_x, 176.0
        draw_rect_top(c, cpx, cpy, pill_w, pill_h, fill="#FFFFFF", stroke="#9EA4AE", stroke_w=0.6, radius=5.0)
        draw_text_top(c, cpx + pill_w / 2.0, cpy + 11.8, "나만의 인덱스", font=FONT_SANS, size=6.2, color="#78808C", align="center")
        add_internal_link(c, self.dest_map["top_custom"], cpx, cpy, cpx + pill_w, cpy + pill_h)
        draw_text_top(c, cpx + pill_w + 8.0, cpy + 7.5, "▶ 내가 원하는 주제를 직접 넣어 사용할 수 있는 ‘나만의 인덱스’입니다.", font=FONT_SANS, size=5.4, color="#5E6570")
        draw_text_top(c, cpx + pill_w + 15.0, cpy + 15.5, "터치하면 나만의 인덱스 표지 및 3P 노트로 이동합니다.", font=FONT_SANS, size=5.4, color="#757D8A")

        # Life Style Index 8 Colored Cards (2 rows x 4 cols)
        draw_text_top(c, 74.0, 222.0, "Life Style 인덱스 구성 속지 바로가기", font=FONT_SANS_BOLD, size=9.2, color=e.menu_life_accent)

        card_w = 64.0
        card_gap = 7.0
        card_x0 = 74.0

        life_sub_links: List[List[Tuple[str, str]]] = [
            [
                ("목표 설정법", "l1_knowhow"),
                ("꿈 리스트", "l1_dream_list"),
                ("미션 / 비전", "l1_mission"),
                ("평생계획", "l1_lifeplan"),
                ("기념일", "l1_anniversary"),
                ("연간계획", "l1_yearly_plan"),
            ],
            [],  # Weekly card gets 15 circular Month pills!
            [
                ("TO-DO 노트", "l3_todo"),
                ("3P 노트", "l3_3p"),
                ("격자노트", "l3_grid"),
                ("유선노트", "l3_lined"),
                ("무선노트", "l3_blank"),
            ],
            [
                ("IDEA 노트", "l4_idea"),
                ("THINK 노트", "l4_think"),
                ("THANKS 노트", "l4_thanks"),
                ("YEARLY THANKS", "l4_yearly_thanks"),
            ],
            [
                ("북리스트", "l5_booklist"),
                ("추천도서", "l5_recommend"),
                ("본깨적 노트 I", "l5_bkj1"),
                ("본깨적 노트 II", "l5_bkj2"),
                ("좋은 글", "l5_quotes"),
            ],
            [
                ("프로젝트 스케줄", "l6_schedule"),
            ],
            [
                (e.community_pages[0][1][:9], "l7_sub0"),
                (e.community_pages[1][1][:9], "l7_sub1"),
                (e.community_pages[2][1][:9], "l7_sub2"),
            ],
            [
                ("개인·가족정보", "l8_personal"),
                ("경력·학력관리", "l8_career"),
                ("문화·여행기록", "l8_culture"),
                ("금전출납", "l8_ledger"),
            ],
        ]

        for idx, ltab in enumerate(e.life_tabs):
            row = idx // 4
            col = idx % 4
            kx = card_x0 + col * (card_w + card_gap)
            ky = 232.0 if row == 0 else 380.0
            kh = 138.0 if row == 0 else 132.0

            # Card body
            draw_rect_top(c, kx, ky + 14.0, card_w, kh - 14.0, fill="#FFFFFF", stroke="#B4BAC3", stroke_w=0.55)
            # Card header pill
            draw_rect_top(c, kx, ky, card_w, 17.0, fill=ltab.color, stroke=ltab.color, stroke_w=0.5, radius=4.0)
            draw_text_top(c, kx + card_w / 2.0, ky + 11.4, ltab.label, font=FONT_SANS_BOLD, size=7.2, color="#FFFFFF", align="center")
            add_internal_link(c, self.dest_map[f"life_{idx}"], kx, ky, kx + card_w, ky + 17.0)

            if idx == 1:
                # Special Weekly card: Guide link + 15 circular Month pills (Oct Y-1 .. Dec Y)!
                draw_text_top(c, kx + card_w / 2.0, ky + 28.5, "3P 활용 가이드", font=FONT_SANS_BOLD, size=6.2, color="#4A525D", align="center")
                add_internal_link(c, self.dest_map["l2_manual"], kx + 4, ky + 20, kx + card_w - 4, ky + 32)
                for mi, (my, mm) in enumerate(self.cal.months_15):
                    mr = mi // 3
                    mc = mi % 3
                    mcx = kx + 12.5 + mc * 19.5
                    mcy = ky + 45.0 + mr * 18.5
                    is_prev_y = my < self.year
                    circle_fill = "#FBF5E6" if is_prev_y else "#E6E8EE"
                    c.saveState()
                    c.setFillColor(HexColor(circle_fill))
                    c.setStrokeColor(HexColor("#D0D4DC"))
                    c.setLineWidth(0.35)
                    c.circle(mcx, ty(mcy), 7.9, stroke=1, fill=1)
                    c.restoreState()
                    if (my == self.year - 1 and mm == 10) or (my == self.year and mm == 1):
                        draw_text_top(c, mcx, mcy - 1.5, str(my), font=FONT_SANS, size=3.8, color="#6B7280", align="center")
                        draw_text_top(c, mcx, mcy + 4.0, f"{mm}월", font=FONT_SANS_BOLD, size=5.6, color="#2D3138", align="center")
                    else:
                        draw_text_top(c, mcx, mcy + 2.2, f"{mm}월", font=FONT_SANS_BOLD, size=5.8, color="#2D3138", align="center")
                    wk_idx = self.cal.month_first_week.get((my, mm), 0)
                    add_internal_link(c, self.dest_map[f"week_{wk_idx}_L"], mcx - 8.5, mcy - 8.5, mcx + 8.5, mcy + 8.5)
            else:
                sy = ky + 32.0
                for label, dest_key in life_sub_links[idx]:
                    draw_text_top(c, kx + card_w / 2.0, sy, label, font=FONT_SANS, size=6.3, color="#373C45", align="center")
                    draw_line_top(c, kx + 10.0, sy + 3.0, kx + card_w - 10.0, sy + 3.0, color="#EBEEF2", width=0.35)
                    add_internal_link(c, self.dest_map[dest_key], kx + 3, sy - 9, kx + card_w - 3, sy + 4)
                    sy += 16.8

        # Bottom 4 Quick Cards (matching original p.4!)
        bottom_cards = [
            ("사용 가이드", "3P & 굿노트 매뉴얼", "#EEF4FA", "guide"),
            (f"{self.year} 캘린더", "18개월 연간 보기", "#EDF6F4", "yearly_cal"),
            ("꾸미기 스티커", "올가미 복사 26종", "#FDF5EA", "stickers"),
            ("바인더 표지", "첫 화면(홈) 이동", "#F8F3F6", "cover"),
        ]
        by = 530.0
        bh = 44.0
        for bi, (btitle, bsub, bbg, bdest) in enumerate(bottom_cards):
            bx = card_x0 + bi * (card_w + card_gap)
            draw_rect_top(c, bx, by, card_w, bh, fill=bbg, stroke="#AAB2BE", stroke_w=0.55, radius=4.0)
            draw_text_top(c, bx + 6.0, by + 16.0, btitle, font=FONT_SANS_BOLD, size=6.8, color="#242930")
            draw_text_top(c, bx + 6.0, by + 28.0, bsub, font=FONT_SANS, size=5.3, color="#636B77")
            add_internal_link(c, self.dest_map[bdest], bx, by, bx + card_w, by + bh)

    def _page_stickers(self, c: Canvas) -> None:
        e = self.edition
        self._begin_page(
            c,
            dest="stickers",
            outline_title="꾸미기 스티커 (26종)",
            outline_level=1,
            all_life_colored=True,
            sheet_bg="#FFFFFF",
        )
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx, 56.0, f"{e.short_name} 3P BINDER DESIGN STICKER", font=FONT_SANS_BOLD, size=11.5, color="#252A32", align="center")
        draw_line_top(c, 40.0, 65.0, 376.0, 65.0, color="#C3C8D1", width=0.6)
        draw_text_top(c, cx, 79.0, "굿노트 올가미 도구로 원하는 스티커를 선택해 [복사 → 붙여넣기]하여 꾸며보세요!", font=FONT_SANS, size=6.6, color="#5C6470", align="center")

        # 18 motivational badge stickers (3 cols x 6 rows)
        col_w = 108.0
        gap_x = 12.0
        start_x = 34.0
        row_h = 56.0
        gap_y = 11.0
        start_y = 98.0

        for idx, (title, sub, accent) in enumerate(e.stickers[:18]):
            r = idx // 3
            col = idx % 3
            sx = start_x + col * (col_w + gap_x)
            sy = start_y + r * (row_h + gap_y)
            style_mod = idx % 3
            if style_mod == 0:
                draw_rect_top(c, sx, sy, col_w, row_h, fill=accent, fill_alpha=0.11, stroke=accent, stroke_w=0.9, radius=10.0)
            elif style_mod == 1:
                draw_rect_top(c, sx, sy, col_w, row_h, fill="#FFFFFF", stroke=accent, stroke_w=1.0, radius=18.0, dash=[3, 2])
            else:
                draw_rect_top(c, sx, sy, col_w, row_h, fill=accent, fill_alpha=0.07, stroke=accent, stroke_w=0.8, radius=6.0)
                draw_rect_top(c, sx, sy, col_w, 12.0, fill=accent, fill_alpha=0.82, radius=4.0)

            sub_col = "#FFFFFF" if style_mod == 2 else accent
            sub_y = sy + 8.6 if style_mod == 2 else sy + 17.5
            draw_text_top(c, sx + col_w / 2.0, sub_y, sub, font=FONT_SANS_BOLD, size=5.6, color=sub_col, align="center")
            draw_text_top(
                c,
                sx + col_w / 2.0,
                sy + (34.5 if style_mod == 2 else 33.0),
                title,
                font=FONT_SERIF_BOLD if idx % 2 == 0 else FONT_SANS_BOLD,
                size=7.4 if len(title) <= 13 else 6.6,
                color="#262B33",
                align="center",
            )
            draw_text_top(c, sx + col_w / 2.0, sy + 47.0, "·   ·   ·", font=FONT_SANS_BOLD, size=6.2, color=accent, align="center")

        # Bottom row: 8 Mini Icons (pure vector graphics so zero missing Unicode glyphs!)
        mini_y = 532.0
        mini_labels = [
            ("star", "중요", "#E0A42B"),
            ("heart", "감사", "#D06458"),
            ("check", "완료", "#5B845B"),
            ("dot", "핵심", "#B8556B"),
            ("tri", "일정", "#52759A"),
            ("sq", "개인", "#6E658C"),
            ("sparkle", "아이디어", "#D88F41"),
            ("ring", "목표", "#469686"),
        ]
        for mi, (kind, lbl, col) in enumerate(mini_labels):
            mx = 46.0 + mi * 46.0
            my_rl = ty(mini_y)
            c.saveState()
            c.setFillColor(hex_alpha(col, 0.14))
            c.setStrokeColor(HexColor(col))
            c.setLineWidth(0.95)
            c.circle(mx, my_rl, 14.0, stroke=1, fill=1)
            c.setFillColor(HexColor(col))
            c.setStrokeColor(HexColor(col))
            if kind == "check":
                c.setLineWidth(2.0)
                c.setLineCap(1)
                c.setLineJoin(1)
                p = c.beginPath()
                p.moveTo(mx - 5.2, my_rl + 0.2)
                p.lineTo(mx - 1.3, my_rl - 4.0)
                p.lineTo(mx + 5.8, my_rl + 4.4)
                c.drawPath(p, stroke=1, fill=0)
            elif kind == "sparkle":
                p = c.beginPath()
                p.moveTo(mx, my_rl + 7.2)
                p.curveTo(mx + 0.6, my_rl + 1.5, mx + 1.5, my_rl + 0.6, mx + 7.2, my_rl)
                p.curveTo(mx + 1.5, my_rl - 0.6, mx + 0.6, my_rl - 1.5, mx, my_rl - 7.2)
                p.curveTo(mx - 0.6, my_rl - 1.5, mx - 1.5, my_rl - 0.6, mx - 7.2, my_rl)
                p.curveTo(mx - 1.5, my_rl + 0.6, mx - 0.6, my_rl + 1.5, mx, my_rl + 7.2)
                p.close()
                c.drawPath(p, stroke=0, fill=1)
            elif kind == "dot":
                c.circle(mx, my_rl, 4.8, stroke=0, fill=1)
            elif kind == "tri":
                p = c.beginPath()
                p.moveTo(mx, my_rl + 5.4)
                p.lineTo(mx + 5.6, my_rl - 4.4)
                p.lineTo(mx - 5.6, my_rl - 4.4)
                p.close()
                c.drawPath(p, stroke=0, fill=1)
            elif kind == "sq":
                c.roundRect(mx - 4.5, my_rl - 4.5, 9.0, 9.0, 1.4, stroke=0, fill=1)
            elif kind == "ring":
                c.setLineWidth(1.5)
                c.circle(mx, my_rl, 5.5, stroke=1, fill=0)
                c.circle(mx, my_rl, 2.2, stroke=0, fill=1)
            else:
                sym = "★" if kind == "star" else "♥"
                c.setFont(FONT_SANS_BOLD, 12.0)
                c.drawCentredString(mx, my_rl - 4.2, sym)
            c.restoreState()
            draw_text_top(c, mx, mini_y + 24.5, lbl, font=FONT_SANS_BOLD, size=6.0, color="#4A525D", align="center")

    # =========================================================================
    # TOP 8 + 1 WORK / MINISTRY / STUDY SECTIONS
    # =========================================================================
    def _build_top_sections(self, c: Canvas) -> None:
        e = self.edition
        medallion_palette = ["#D06458", "#6E658C", "#D88F41", "#5C99B3", "#85A04E", "#B8556B", "#55779E", "#5B845B"]
        for i, tab in enumerate(e.top_tabs):
            # Section cover
            self._begin_page(
                c,
                dest=f"top_{i}",
                outline_title=f"[상단 {i+1}] {tab.label} ({tab.en_label})",
                outline_level=0,
                active_top_idx=i,
                all_life_colored=True,
                sheet_bg="#FFFFFF",
            )
            cols_x = [72.0, 162.0, 254.0, 344.0]
            rows_y = [108.0, 192.0, 424.0, 508.0]
            m_idx = i * 3
            for cy in rows_y:
                for cx in cols_x:
                    draw_geometric_medallion(
                        c, cx, cy, radius=18.0, kind=m_idx, color=medallion_palette[m_idx % len(medallion_palette)], alpha=0.62
                    )
                    m_idx += 1
            cx = SHEET_RIGHT / 2.0
            draw_text_top(c, cx, 304.0, tab.subtitle, font=FONT_SERIF_BOLD, size=20.0, color="#23272E", align="center")
            draw_text_top(c, cx, 330.0, f"{tab.label}  ( {tab.en_label} )", font=FONT_SANS_BOLD, size=9.2, color=tab.color, align="center")
            draw_3p_emblem(c, cx, 574.0, color="#5A606B", scale=0.95)

            # Matching 3P Note page
            self._page_3p_note(c, title=f"{tab.label} · 3P NOTE", active_top_idx=i, all_life_colored=True)

        # 9th Custom Index (reachable from MENU)
        self._begin_page(
            c,
            dest="top_custom",
            outline_title="[상단 9] 나만의 인덱스 (CUSTOM)",
            outline_level=0,
            all_life_colored=True,
            sheet_bg="#FFFFFF",
        )
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx, 290.0, "나만의 인덱스 노트", font=FONT_SERIF_BOLD, size=20.0, color="#23272E", align="center")
        draw_text_top(c, cx, 316.0, "CUSTOM INDEX  ·  원하는 주제를 자유롭게 적어 사용하세요", font=FONT_SANS, size=7.8, color="#6B7280", align="center")
        draw_line_top(c, 90.0, 348.0, 326.0, 348.0, color="#C3C8D1", width=0.6, dash=[3, 2])
        draw_3p_emblem(c, cx, 574.0, color="#5A606B", scale=0.95)
        self._page_3p_note(c, title="나만의 인덱스 · 3P NOTE", all_life_colored=True)

    # =========================================================================
    # SECTION COVER HELPER (LIFE 1..8)
    # =========================================================================
    def _page_life_cover(self, c: Canvas, life_idx: int) -> None:
        tab = self.edition.life_tabs[life_idx]
        self._begin_page(
            c,
            dest=f"life_{life_idx}",
            outline_title=f"{life_idx + 1}. {tab.label} ({tab.en_label})",
            outline_level=0,
            active_life_idx=life_idx,
            sheet_bg=tab.color,
        )
        cols_x = [72.0, 162.0, 254.0, 344.0]
        rows_y = [108.0, 192.0, 424.0, 508.0]
        m_idx = life_idx * 5
        for cy in rows_y:
            for cx in cols_x:
                draw_geometric_medallion(c, cx, cy, radius=18.0, kind=m_idx, color="#FFFFFF", alpha=0.35)
                m_idx += 1
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx, 304.0, tab.subtitle, font=FONT_SERIF_BOLD, size=21.0, color="#FFFFFF", align="center")
        draw_text_top(c, cx, 330.0, f"{tab.label} ( {tab.en_label} )", font=FONT_SANS_BOLD, size=9.2, color="#F7F8FA", align="center")
        draw_3p_emblem(c, cx, 574.0, color="#FFFFFF", scale=0.95)

    # =========================================================================
    # LIFE 1: LIFE PLAN / CALLING / VISION + 18-MONTH CALENDAR + 18 MONTHLY PLANS
    # =========================================================================
    def _build_life1_section(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 0)

        # 1) Goal Setting KNOW-HOW
        self._begin_page(c, dest="l1_knowhow", outline_title="목표 설정 KNOW-HOW", outline_level=1, active_life_idx=0)
        self._header_bar(c, "목표 설정 KNOW-HOW", "Alignment · SMART · OATE 목표 설계 원칙", e.life_tabs[0].color)
        steps = [
            ("1. Alignment (일치의 피라미드)", "사명(Mission) → 비전(Vision) → 핵심가치 → 평생계획 → 연간 → 월간 → 주간 → 오늘의 실행까지 하나의 선으로 연결합니다."),
            ("2. SMART 목표 공식", "Specific(구체적) · Measurable(측정가능) · Achievable(실현가능) · Relevant(가치일치) · Time-bound(기한명시)"),
            ("3. OATE 실행 프레임", "Objective(목표) → Action(실행전략) → Target(측정지표/기한) → Evaluation(주간·월간 피드백)"),
            ("4. 종이 위에 쓰는 기적", "목표는 머릿속에 둘 때 막연한 소망이지만, 바인더에 적고 매주 점검할 때 현실이 됩니다."),
        ]
        y = 88.0
        for heading, desc in steps:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 54.0, fill="#FAFBFD", stroke="#DCE1E8", stroke_w=0.55, radius=5.0)
            draw_text_top(c, CONTENT_L + 10, y + 16.0, heading, font=FONT_SANS_BOLD, size=8.0, color=e.life_tabs[0].color)
            self._draw_wrapped(c, CONTENT_L + 10, y + 30.0, desc, max_chars=48, line_h=12.0, size=6.8, color="#424954")
            y += 64.0
        # Alignment Pyramid Diagram
        py_top = 360.0
        pyramid = ["사명 (MISSION)", "비전 · 핵심가치 (VISION)", "10년 평생계획 (LIFE PLAN)", f"{self.year} 연간계획 (YEARLY)", "월간 · 주간 · 오늘 실행 (3P)"]
        for idx, label in enumerate(pyramid):
            pw = 110.0 + idx * 52.0
            px = (SHEET_RIGHT - pw) / 2.0
            py = py_top + idx * 36.0
            draw_rect_top(c, px, py, pw, 28.0, fill=e.life_tabs[0].color, fill_alpha=0.14 + idx * 0.14, stroke=e.life_tabs[0].color, stroke_w=0.6, radius=4.0)
            txt_c = "#FFFFFF" if idx >= 3 else "#2A2E35"
            draw_text_top(c, SHEET_RIGHT / 2.0, py + 17.5, label, font=FONT_SANS_BOLD, size=7.6, color=txt_c, align="center")

        # 2) Dream List Questions
        self._begin_page(c, dest="l1_dream_q", outline_title="꿈 LIST 질문지", outline_level=1, active_life_idx=0)
        self._header_bar(c, "꿈 LIST 질문지", "내 안의 소망과 부르심을 발견하는 8가지 질문", e.life_tabs[0].color)
        qs = [
            "1. 시간과 돈의 제약이 전혀 없다면, 나는 무엇을 하며 살고 싶은가?",
            "2. 내 인생의 마지막 날, 사람들에게 어떤 사람으로 기억되고 싶은가?",
            "3. 지금 가장 설레고 가슴 뛰는 일, 혹은 꼭 배우고 싶은 분야는?",
            "4. 사랑하는 가족·공동체와 함께 꼭 가보고 싶은 곳과 경험은?",
            "5. 앞으로 3년 안에 내가 꼭 이루고 싶은 가장 큰 변화는?",
            "6. 나의 재능과 경험으로 세상과 이웃에게 나누고 싶은 선한 영향력은?",
        ]
        y = 82.0
        for q in qs:
            draw_text_top(c, CONTENT_L, y, q, font=FONT_SANS_BOLD, size=7.2, color="#2D323A")
            for k in range(3):
                draw_line_top(c, CONTENT_L, y + 18.0 + k * 19.0, CONTENT_R, y + 18.0 + k * 19.0, color="#DCE0E7", width=0.45, dash=[2, 2])
            y += 82.0

        # 3) Dream List (6 Areas)
        self._begin_page(c, dest="l1_dream_list", outline_title="꿈 LIST (6대 영역)", outline_level=1, active_life_idx=0)
        self._header_bar(c, "꿈 LIST (6대 영역)", "하고 싶은 · 가고 싶은 · 배우고 싶은 · 갖고 싶은 · 되고 싶은 · 나누고 싶은 것", e.life_tabs[0].color)
        areas = [
            "01. 하고 싶은 것 (DO)",
            "02. 가 보고 싶은 곳 (GO)",
            "03. 배우고 싶은 것 (LEARN)",
            "04. 갖고 싶은 것 (HAVE)",
            "05. 되고 싶은 모습 (BE)",
            "06. 나누어 주고 싶은 것 (SHARE)",
        ]
        bw = (CONTENT_R - CONTENT_L - 10.0) / 2.0
        bh = 158.0
        for idx, title in enumerate(areas):
            r, col = idx // 2, idx % 2
            bx = CONTENT_L + col * (bw + 10.0)
            by = 80.0 + r * (bh + 10.0)
            draw_rect_top(c, bx, by, bw, bh, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.6, radius=5.0)
            draw_rect_top(c, bx, by, bw, 18.0, fill=e.life_tabs[0].color, fill_alpha=0.14, stroke="#CFD5DF", stroke_w=0.4)
            draw_text_top(c, bx + 7.0, by + 12.0, title, font=FONT_SANS_BOLD, size=7.0, color=e.life_tabs[0].color)
            for ln in range(7):
                ly = by + 35.0 + ln * 18.0
                draw_rect_top(c, bx + 7.0, ly - 5.5, 5.5, 5.5, fill="#FFFFFF", stroke="#B6BCC6", stroke_w=0.45)
                draw_line_top(c, bx + 16.0, ly, bx + bw - 7.0, ly, color="#E4E8EE", width=0.4)

        # 4) Mission & Roles
        self._begin_page(c, dest="l1_mission", outline_title="MISSION & 역할기술", outline_level=1, active_life_idx=0)
        self._header_bar(c, "MISSION & 역할기술", "나의 사명 선언문과 각 역할별 핵심 책임", e.life_tabs[0].color)
        draw_rect_top(c, CONTENT_L, 80.0, CONTENT_R - CONTENT_L, 118.0, fill="#FDF8FA", stroke=e.life_tabs[0].color, stroke_w=0.7, radius=6.0)
        draw_text_top(c, CONTENT_L + 10.0, 96.0, "MY MISSION STATEMENT (나의 사명 선언문)", font=FONT_SANS_BOLD, size=7.4, color=e.life_tabs[0].color)
        for ln in range(4):
            draw_line_top(c, CONTENT_L + 10, 120.0 + ln * 21.0, CONTENT_R - 10, 120.0 + ln * 21.0, color="#E4D2D8", width=0.45, dash=[2, 2])
        draw_text_top(c, CONTENT_L, 218.0, "역할기술 (MY ROLES & RESPONSIBILITIES)", font=FONT_SANS_BOLD, size=7.8, color="#2A2E35")
        role_cols = [("역할 (Role)", 95.0), ("핵심 책임 및 올해의 실천 기준", CONTENT_R - CONTENT_L - 95.0)]
        self._draw_simple_table(c, CONTENT_L, 226.0, role_cols, rows=12, row_h=28.0, header_fill=e.blue_zone_fill)

        # 5) Vision & Core Values
        self._begin_page(c, dest="l1_vision", outline_title="VISION & 핵심가치", outline_level=1, active_life_idx=0)
        self._header_bar(c, "VISION & 핵심가치", "5년·10년 뒤 내가 그려가는 비전과 타협하지 않을 핵심가치", e.life_tabs[0].color)
        draw_rect_top(c, CONTENT_L, 80.0, CONTENT_R - CONTENT_L, 180.0, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.65, radius=6.0)
        draw_text_top(c, CONTENT_L + 10.0, 96.0, f"VISION ({self.year + 5} ~ {self.year + 10} 비전 선언)", font=FONT_SANS_BOLD, size=7.6, color=e.life_tabs[0].color)
        for ln in range(7):
            draw_line_top(c, CONTENT_L + 10, 120.0 + ln * 21.0, CONTENT_R - 10, 120.0 + ln * 21.0, color="#E5E8EE", width=0.45, dash=[2, 2])
        draw_text_top(c, CONTENT_L, 280.0, "CORE VALUES (나의 5대 핵심가치)", font=FONT_SANS_BOLD, size=7.8, color="#2A2E35")
        y = 290.0
        for idx in range(5):
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 52.0, fill="#FAFBFD", stroke="#DCE1E8", stroke_w=0.55, radius=5.0)
            draw_text_top(c, CONTENT_L + 10, y + 15.0, f"VALUE 0{idx+1}", font=FONT_SANS_BOLD, size=7.2, color=e.life_tabs[0].color)
            draw_line_top(c, CONTENT_L + 60, y + 16.0, CONTENT_R - 10, y + 16.0, color="#D5DBE3", width=0.5)
            draw_line_top(c, CONTENT_L + 10, y + 36.0, CONTENT_R - 10, y + 36.0, color="#E6E9EF", width=0.45, dash=[2, 2])
            y += 58.0

        # 6) 10-Year Life Plan Matrix
        self._begin_page(c, dest="l1_lifeplan", outline_title="LIFE PLAN (평생계획)", outline_level=1, active_life_idx=0)
        self._header_bar(c, "LIFE PLAN (평생계획 매트릭스)", "5대 인생 영역 × 생애 10년 단위 장기 로드맵", e.life_tabs[0].color)
        cols = [
            ("영역", 56.0),
            ("20대", 64.0),
            ("30대", 64.0),
            ("40대", 64.0),
            ("50대", 64.0),
            ("60대+", 64.0),
        ]
        domains = ["일 · 사명\n직업·전공", "자기계발\n학업·독서", "가정 · 재정\n경제관리", "신체 · 건강\n체력·습관", "신앙 · 나눔\n사회봉사"]
        self._draw_labeled_matrix(c, CONTENT_L, 80.0, cols, domains, row_h=96.0, header_fill=e.blue_zone_fill)

        # 7) 18-MONTH YEARLY CALENDAR (Exact replica of original p.37 with ALL 18 clickable month links!)
        self._page_yearly_calendar_18m(c)

        # 8) At-a-Glance Yearly Plan H1 (1~6월) & H2 (7~12월)
        self._page_yearly_glance(c, half=1)
        self._page_yearly_glance(c, half=2)

        # 9) Anniversary (1~12월)
        self._begin_page(c, dest="l1_anniversary", outline_title="ANNIVERSARY (기념일)", outline_level=1, active_life_idx=0)
        self._header_bar(c, f"{self.year} ANNIVERSARY (기념일)", "소중한 가족 · 동역자 · 친구의 생일과 기념일 (양력/음력)", e.life_tabs[0].color)
        bw = (CONTENT_R - CONTENT_L - 10.0) / 2.0
        bh = 76.0
        for m in range(1, 13):
            r = (m - 1) // 2
            col = (m - 1) % 2
            bx = CONTENT_L + col * (bw + 10.0)
            by = 80.0 + r * (bh + 8.0)
            draw_rect_top(c, bx, by, bw, bh, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.55, radius=4.0)
            draw_rect_top(c, bx, by, bw, 15.0, fill=e.blue_zone_fill)
            draw_text_top(c, bx + 6.0, by + 10.5, f"{m:02d}  {MONTH_SHORT_EN[m]}", font=FONT_SANS_BOLD, size=6.8, color=e.yearly_accent)
            for ln in range(3):
                ly = by + 31.0 + ln * 18.0
                draw_line_top(c, bx + 6.0, ly, bx + bw - 6.0, ly, color="#E4E8EE", width=0.4)

        # 10) Yearly Plan & OATE (2 pages)
        self._begin_page(c, dest="l1_yearly_plan", outline_title=f"{self.year} YEARLY PLAN", outline_level=1, active_life_idx=0)
        self._header_bar(c, f"{self.year} YEARLY PLAN", "한 해의 핵심 목표와 영역별 실행 계획", e.life_tabs[0].color)
        cards = [
            ("DON'T FORGET (올해 반드시 기억할 것)", 86.0),
            (f"{e.work_obj_label.upper()} (핵심 사역·업무·학업 목표)", 132.0),
            (f"{e.personal_obj_label.upper()} (개인 · 가정 · 영성 · 건강 목표)", 132.0),
            (f"{e.study_label.upper()} (올해 완독 도서 · 배움 · 연구)", 116.0),
        ]
        y = 80.0
        for label, ch in cards:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, ch, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.6, radius=5.0)
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 17.0, fill=e.blue_zone_fill)
            draw_text_top(c, CONTENT_L + 8.0, y + 11.8, label, font=FONT_SANS_BOLD, size=7.0, color=e.yearly_accent)
            ly = y + 34.0
            while ly < y + ch - 6:
                draw_rect_top(c, CONTENT_L + 8.0, ly - 5.5, 5.5, 5.5, fill="#FFFFFF", stroke="#B6BCC6", stroke_w=0.45)
                draw_line_top(c, CONTENT_L + 18.0, ly, CONTENT_R - 8.0, ly, color="#E4E8EE", width=0.45)
                ly += 20.0
            y += ch + 12.0

        self._begin_page(c, dest="l1_yearly_oate", outline_title=f"{self.year} OATE 목표 실행표", outline_level=1, active_life_idx=0)
        self._header_bar(c, f"{self.year} YEARLY OATE TABLE", "Objective(목표) · Action(실행) · Target(지표/기한) · Evaluation(평가)", e.life_tabs[0].color)
        oate_cols = [
            ("No", 22.0),
            ("Objective (목표)", 96.0),
            ("Action (구체적 실행)", 126.0),
            ("Target (기한/수치)", 66.0),
            ("Eval (평가)", 66.0),
        ]
        self._draw_simple_table(c, CONTENT_L, 80.0, oate_cols, rows=16, row_h=30.0, header_fill=e.blue_zone_fill)

        # 11) 18 MONTHLY PLANS (Oct Y-1 .. Dec Y .. Mar Y+1) — EVERY ONE WITH CLICKABLE WEEK-ROW JUMPS!
        for idx, (my, mm) in enumerate(self.cal.months_18):
            prev_dest = f"month_{self.cal.months_18[idx-1][0]}_{self.cal.months_18[idx-1][1]:02d}" if idx > 0 else None
            next_dest = f"month_{self.cal.months_18[idx+1][0]}_{self.cal.months_18[idx+1][1]:02d}" if idx < len(self.cal.months_18) - 1 else None
            self._page_monthly_plan(c, my, mm, prev_dest=prev_dest, next_dest=next_dest)

    def _page_yearly_calendar_18m(self, c: Canvas) -> None:
        """Exact replica of original p.37 (18-Month Yearly Calendar) with 18 clickable month links!"""
        e = self.edition
        self._begin_page(
            c,
            dest="yearly_cal",
            outline_title=f"{self.year} 연간 캘린더 (18개월)",
            outline_level=1,
            active_life_idx=0,
            calendar_active=True,
            sheet_bg=e.yearly_bg,
        )
        cx = SHEET_RIGHT / 2.0
        draw_text_top(c, cx, 66.0, f"{self.year}  C A L E N D A R", font=FONT_SANS_BOLD, size=18.5, color=e.yearly_accent, align="center")
        draw_text_top(c, cx, 81.0, "원하는 월을 터치하면 해당 월간계획표로 바로 이동합니다.", font=FONT_SANS, size=6.2, color="#6A7382", align="center")

        # Top mini row: Oct, Nov, Dec (Year - 1)
        for i, mm in enumerate((10, 11, 12)):
            bx = 34.0 + i * 80.0
            self._draw_mini_month(c, self.year - 1, mm, bx, 96.0, 68.0, 72.0, show_year=True, small=True)

        # Main 3x4 grid: Jan..Dec (Year)
        for m in range(1, 13):
            r = (m - 1) // 4
            col = (m - 1) % 4
            bx = 32.0 + col * 92.0
            by = 182.0 + r * 95.0
            self._draw_mini_month(c, self.year, m, bx, by, 80.0, 84.0, show_year=False, small=False)

        # Bottom mini row: Jan, Feb, Mar (Year + 1)
        for i, mm in enumerate((1, 2, 3)):
            bx = 166.0 + i * 80.0
            self._draw_mini_month(c, self.year + 1, mm, bx, 474.0, 68.0, 72.0, show_year=True, small=True)

        draw_text_top(c, cx, 574.0, f"{self.year} {e.name_ko}  ·  18개월 통합 캘린더", font=FONT_SANS, size=6.0, color="#6D7684", align="center")

    def _draw_mini_month(
        self,
        c: Canvas,
        year: int,
        month: int,
        x: float,
        y: float,
        w: float,
        h: float,
        show_year: bool,
        small: bool,
    ) -> None:
        e = self.edition
        # Clickable rect covering the entire mini month -> jumps to that Monthly Plan!
        add_internal_link(c, self.dest_map[f"month_{year}_{month:02d}"], x - 2, y - 2, x + w + 2, y + h + 2)

        num_sz = 10.5 if small else 13.0
        en_sz = 5.2 if small else 6.0
        day_sz = 5.2 if small else 6.2

        if show_year:
            draw_text_top(c, x + w / 2.0 - 11.0, y + 12.0, str(year), font=FONT_SANS, size=5.5, color="#6B7280", align="right")
            draw_text_top(c, x + w / 2.0 + 4.0, y + 12.5, str(month), font=FONT_SANS_BOLD, size=num_sz, color="#232830", align="center")
        else:
            draw_text_top(c, x + w / 2.0, y + 13.5, str(month), font=FONT_SANS_BOLD, size=num_sz, color="#232830", align="center")
        draw_line_top(c, x + w * 0.25, y + 16.5, x + w * 0.75, y + 16.5, color="#8D95A2", width=0.5)
        draw_text_top(c, x + w / 2.0, y + 23.0, MONTH_SHORT_EN[month], font=FONT_SANS_BOLD, size=en_sz, color="#4A525D", align="center")

        col_w = w / 7.0
        dow_y = y + 32.5
        for di, dch in enumerate(("S", "M", "T", "W", "T", "F", "S")):
            col_c = "#D05A66" if di == 0 else ("#3F88C5" if di == 6 else "#6E7684")
            draw_text_top(c, x + (di + 0.5) * col_w, dow_y, dch, font=FONT_SANS_BOLD, size=day_sz - 0.6, color=col_c, align="center")

        grid = self.cal.month_grid_sunday_first(year, month)
        row_step = 7.6 if small else 8.8
        # If 6 rows, merge row 5 & 6 into 5th row compactly or slightly tighten step so it never overflows
        if len(grid) == 6:
            row_step = 6.6 if small else 7.7
        for ri, row in enumerate(grid):
            ry = dow_y + 8.5 + ri * row_step
            for ci, d in enumerate(row):
                if d is None:
                    continue
                info = self.cal.day_info(d)
                dcol = "#D05A66" if info.is_red else ("#3F88C5" if info.is_saturday else "#323740")
                draw_text_top(c, x + (ci + 0.5) * col_w, ry, str(d.day), font=FONT_SANS, size=day_sz, color=dcol, align="center")

    def _page_yearly_glance(self, c: Canvas, half: int) -> None:
        e = self.edition
        months = list(range(1, 7)) if half == 1 else list(range(7, 13))
        dest = "l1_yearly_h1" if half == 1 else "l1_yearly_h2"
        label = f"{self.year} 한눈에 보는 YEARLY PLAN ({'상반기 1~6월' if half == 1 else '하반기 7~12월'})"
        self._begin_page(c, dest=dest, outline_title=label, outline_level=1, active_life_idx=0)
        self._header_bar(c, label, "날짜별 핵심 일정·행사·시험·휴가를 한눈에 조망합니다", e.life_tabs[0].color)

        top_y = 76.0
        col_w = (CONTENT_R - CONTENT_L) / 6.0
        row_h = 15.8
        for ci, m in enumerate(months):
            mx = CONTENT_L + ci * col_w
            draw_rect_top(c, mx, top_y, col_w, 17.0, fill=e.blue_zone_fill, stroke="#BFC6D1", stroke_w=0.5)
            draw_text_top(c, mx + col_w / 2.0, top_y + 11.5, f"{m}월 ({MONTH_SHORT_EN[m]})", font=FONT_SANS_BOLD, size=6.8, color=e.yearly_accent, align="center")
            add_internal_link(c, self.dest_map[f"month_{self.year}_{m:02d}"], mx, top_y, mx + col_w, top_y + 17.0)
            days_in_m = calendar.monthrange(self.year, m)[1]
            for day in range(1, 32):
                ry = top_y + 17.0 + (day - 1) * row_h
                if day > days_in_m:
                    draw_rect_top(c, mx, ry, col_w, row_h, fill="#F3F5F8", stroke="#DCE0E7", stroke_w=0.35)
                    continue
                d = dt.date(self.year, m, day)
                info = self.cal.day_info(d)
                bg = "#FDEFF1" if info.is_red else ("#EFF5FB" if info.is_saturday else "#FFFFFF")
                draw_rect_top(c, mx, ry, col_w, row_h, fill=bg, stroke="#DCE0E7", stroke_w=0.35)
                dcol = "#C84B59" if info.is_red else ("#3F88C5" if info.is_saturday else "#353B45")
                dow_ko = "월화수목금토일"[d.weekday()]
                draw_text_top(c, mx + 3.0, ry + 10.8, f"{day:2d} {dow_ko}", font=FONT_SANS_BOLD if info.is_red else FONT_SANS, size=5.3, color=dcol)
                if info.holiday:
                    draw_text_top(c, mx + col_w - 2.5, ry + 10.8, info.holiday[:4], font=FONT_SANS, size=4.6, color="#C84B59", align="right")

    def _page_monthly_plan(
        self,
        c: Canvas,
        year: int,
        month: int,
        prev_dest: Optional[str],
        next_dest: Optional[str],
    ) -> None:
        """Exact replica of original p.46 Monthly Plan with Korean holidays, lunar 1/15, 24 solar terms,
        3-band ●▲■ rows, diagonal 6th-week split, AND clickable week-row jumps to Weekly Left/Right!
        """
        e = self.edition
        dest = f"month_{year}_{month:02d}"
        self._begin_page(
            c,
            dest=dest,
            outline_title=f"{year}년 {month:02d}월 월간계획",
            outline_level=2,
            active_life_idx=0,
            sheet_bg="#FFFFFF",
        )

        # Header: Month Number + English Month + Year + Prev/Next links + 5-Symbol Legend
        draw_text_top(c, 24.0, 56.0, str(month), font=FONT_SANS_BOLD, size=20.0, color="#2A2F38")
        num_off = 52.0 if month >= 10 else 41.0
        draw_text_top(c, num_off, 55.0, MONTH_NAMES_EN[month], font=FONT_SANS, size=8.4, color="#3A404A")
        draw_text_top(c, num_off + len(MONTH_NAMES_EN[month]) * 5.2 + 4.0, 55.0, str(year), font=FONT_SANS_BOLD, size=8.6, color=e.yearly_accent)

        # Prev / Next month quick arrows cleanly placed above legend (zero overlap on any month!)
        if prev_dest:
            draw_text_top(c, 355.0, 38.5, "◀ 이전달", font=FONT_SANS_BOLD, size=5.8, color="#6A7382", align="right")
            add_internal_link(c, prev_dest, 322.0, 30.0, 358.0, 42.0)
        if next_dest:
            draw_text_top(c, CONTENT_R, 38.5, "다음달 ▶", font=FONT_SANS_BOLD, size=5.8, color="#6A7382", align="right")
            add_internal_link(c, next_dest, 362.0, 30.0, 400.0, 42.0)

        draw_five_symbol_legend(c, CONTENT_R, 56.0)
        draw_line_top(c, CONTENT_L, 64.0, CONTENT_R, 64.0, color="#8D95A2", width=0.7)

        # Top 4 Summary Columns (Don't Forget | Work Objectives | Personal Objectives | Study & Books)
        sum_y = 66.0
        sum_h = 84.0
        col_xs = [22.0, 114.0, 208.0, 302.0, 398.0]
        sum_titles = [
            "Don't Forget",
            e.work_obj_label.split("(")[0].strip(),
            e.personal_obj_label.split("(")[0].strip(),
            e.study_label,
        ]
        for i in range(4):
            draw_text_top(c, col_xs[i] + 3.0, sum_y + 11.0, sum_titles[i], font=FONT_SANS_BOLD, size=6.4, color=e.blue_zone_text)
            if i > 0:
                draw_line_top(c, col_xs[i], sum_y + 4.0, col_xs[i], sum_y + sum_h - 4.0, color="#D3D8E0", width=0.45, dash=[1.5, 1.5])
                for box_i in range(4):
                    by = sum_y + 19.0 + box_i * 15.5
                    draw_rect_top(c, col_xs[i] + 3.0, by, 7.0, 7.0, fill="#E2E5EB", stroke=None)

        # Calendar Grid (Sunday First, 5 visible rows — 6th row diagonally split just like original p.46!)
        grid_top = 156.0
        header_h = 16.0
        grid_bottom = 588.0
        row_h = (grid_bottom - (grid_top + header_h)) / 5.0  # 83.2 pt per row
        grid_l = 22.0
        grid_r = 398.0
        col_w = (grid_r - grid_l) / 7.0

        draw_line_top(c, grid_l, grid_top, grid_r, grid_top, color="#737B88", width=0.75)
        draw_line_top(c, grid_l, grid_top + header_h, grid_r, grid_top + header_h, color="#737B88", width=0.65)
        for ci, dow in enumerate(DAY_EN_SUN):
            cx = grid_l + (ci + 0.5) * col_w
            dcol = "#647E9E" if ci == 0 else ("#3F88C5" if ci == 6 else "#2F343D")
            draw_text_top(c, cx, grid_top + 11.5, dow, font=FONT_SANS_BOLD, size=7.4, color=dcol, align="center")

        # Left margin 3-band ● ▲ ■ indicators on Row 0
        r0_y = grid_top + header_h
        for band_i, sym in enumerate(("●", "▲", "■")):
            draw_text_top(c, 15.0, r0_y + (band_i + 0.5) * (row_h / 3.0) + 2.0, sym, font=FONT_SANS, size=4.6, color="#ADB4BF", align="center")

        raw_weeks = self.cal.month_grid_sunday_first(year, month)
        has_6th = len(raw_weeks) == 6

        for ri in range(5):
            ry = grid_top + header_h + ri * row_h
            week_row = raw_weeks[ri] if ri < len(raw_weeks) else [None] * 7
            extra_row = raw_weeks[5] if (ri == 4 and has_6th) else None

            for ci in range(7):
                cx0 = grid_l + ci * col_w
                d = week_row[ci]
                d2 = extra_row[ci] if extra_row else None

                # Background shading for Sunday, Saturday, or Holiday
                info = self.cal.day_info(d) if d else None
                cell_bg = None
                if ci == 0 or (info and info.holiday):
                    cell_bg = e.blue_zone_fill
                elif ci == 6:
                    cell_bg = "#EFF0F2"
                if cell_bg:
                    draw_rect_top(c, cx0, ry, col_w, row_h, fill=cell_bg)

                # 3 dotted horizontal bands inside each cell (● / ▲ / ■)
                for b in (1, 2):
                    by = ry + b * (row_h / 3.0)
                    draw_line_top(c, cx0 + 1.0, by, cx0 + col_w - 1.0, by, color="#D8DDE5", width=0.35, dash=[1.2, 1.5])

                # Cell border
                draw_rect_top(c, cx0, ry, col_w, row_h, stroke="#AEB5C0", stroke_w=0.45)

                if d and info:
                    dcol = "#597599" if info.is_red else "#2F343D"
                    draw_text_top(c, cx0 + 3.5, ry + 11.5, str(d.day), font=FONT_SANS_BOLD if info.is_red else FONT_SANS, size=8.2, color=dcol)
                    # Holiday / Solar term / Lunar 1st&15th annotations
                    meta_parts: List[str] = []
                    if info.holiday:
                        meta_parts.append(info.holiday)
                    elif info.solar_term:
                        meta_parts.append(info.solar_term)
                    if info.lunar_marker:
                        meta_parts.append(info.lunar_marker)
                    if meta_parts:
                        meta_txt = " ".join(meta_parts)
                        m_col = "#C84B59" if info.holiday else "#7D8592"
                        draw_text_top(c, cx0 + (15.5 if d.day >= 10 else 11.5), ry + 10.6, meta_txt[:10], font=FONT_SANS, size=4.8, color=m_col)

                    # Clickable jump straight to exact Weekly Left or Right page!
                    wk_target = self.cal.date_to_week.get(d)
                    if wk_target:
                        wk_idx, side = wk_target
                        add_internal_link(c, self.dest_map[f"week_{wk_idx}_{side}"], cx0 + 1, ry + 1, cx0 + col_w - 1, ry + 16.0)

                # Diagonal split for 6th week (e.g. 23/30, 24/31) just like original p.46!
                if d2:
                    info2 = self.cal.day_info(d2)
                    draw_line_top(c, cx0, ry + row_h, cx0 + col_w, ry, color="#737B88", width=0.5)
                    dcol2 = "#597599" if info2.is_red else "#2F343D"
                    draw_text_top(c, cx0 + col_w - 4.0, ry + row_h - 4.5, str(d2.day), font=FONT_SANS_BOLD if info2.is_red else FONT_SANS, size=8.0, color=dcol2, align="right")
                    if info2.holiday:
                        draw_text_top(c, cx0 + col_w - 16.5, ry + row_h - 5.0, info2.holiday[:4], font=FONT_SANS, size=4.6, color="#C84B59", align="right")
                    wk_target2 = self.cal.date_to_week.get(d2)
                    if wk_target2:
                        wk_idx2, side2 = wk_target2
                        add_internal_link(c, self.dest_map[f"week_{wk_idx2}_{side2}"], cx0 + 1, ry + row_h - 16.0, cx0 + col_w - 1, ry + row_h - 1)

        # Bottom legend: ● 주업무  ▲ 조직  ■ 개인
        draw_text_top(
            c,
            grid_l,
            598.5,
            f"● {e.monthly_sym1}    ▲ {e.monthly_sym2}    ■ {e.monthly_sym3}     (날짜 상단을 터치하면 해당 주간계획으로 이동합니다)",
            font=FONT_SANS,
            size=5.3,
            color="#7E8694",
        )
        draw_3p_emblem(c, 260.0, 597.5, color="#6A727E", scale=0.52)

    # =========================================================================
    # LIFE 2: WEEKLY PLAN (MANUAL + ~66 WEEKS x 2 PAGES = ~132 PAGES!)
    # =========================================================================
    def _build_life2_weekly(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 1)

        # Edition-Tailored 3P Weekly Time Management Manual
        self._begin_page(c, dest="l2_manual", outline_title="3P 시간관리 매뉴얼", outline_level=1, active_life_idx=1)
        self._header_bar(c, f"{e.short_name} 3P 시간관리 매뉴얼", e.manual_headline, e.life_tabs[1].color)
        steps = [
            ("STEP 1 · 주간 핵심 목표 고정", f"상단 Don't Forget과 {e.work_obj_label} / {e.personal_obj_label}을 먼저 적고 한 주를 시작하세요."),
            ("STEP 2 · 블루존(05~09, 12~13, 18~24) 선점", "남에게 방해받지 않는 자기주도 시간대(음영 구간)에 가장 중요한 핵심 과제·독서·운동을 먼저 잠급니다."),
            ("STEP 3 · 좌측 Plan(견적) vs 우측 Do(가계부)", "아침에 좌측 Plan에 시간 계획을 세우고, 실행 후 우측 Do에 실제 기록 + 5색 형광펜 컬러 체크를 남깁니다."),
            ("STEP 4 · 매일 밤 5분 피드백 & 7일 습관 체크", "할 일 기호(□ / X — →)를 정리하고, 좌측 하단 Check/Habit 7일 격자와 22시 Thanks 감사 한 줄을 기록합니다."),
        ]
        y = 82.0
        for t, d in steps:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 46.0, fill="#FAFBFD", stroke="#DCE1E8", stroke_w=0.55, radius=5.0)
            draw_text_top(c, CONTENT_L + 10.0, y + 14.5, t, font=FONT_SANS_BOLD, size=7.6, color=e.life_tabs[1].color)
            self._draw_wrapped(c, CONTENT_L + 10.0, y + 27.5, d, max_chars=52, line_h=11.0, size=6.4, color="#464E59")
            y += 53.0

        draw_text_top(c, CONTENT_L, y + 10.0, "5색 형광펜 밸런스 진단 기준", font=FONT_SANS_BOLD, size=8.2, color="#232830")
        y += 20.0
        for hex_col, title, meaning, tip in e.manual_colors:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 25.0, fill="#FFFFFF", stroke="#E1E5EC", stroke_w=0.5, radius=4.0)
            draw_rect_top(c, CONTENT_L + 6.0, y + 6.0, 22.0, 13.0, fill=hex_col, radius=3.0)
            draw_text_top(c, CONTENT_L + 34.0, y + 11.2, title, font=FONT_SANS_BOLD, size=6.8, color="#252A32")
            draw_text_top(c, CONTENT_L + 34.0, y + 20.8, f"{meaning} · {tip}", font=FONT_SANS, size=5.9, color="#5C6470")
            y += 29.0

        # Render all ~66 Weekly Spreads (Left + Right pages)
        total_w = len(self.cal.weeks)
        seen_months: set = set()
        for wk in self.cal.weeks:
            m_key = (wk.anchor_year, wk.anchor_month)
            add_outline = m_key not in seen_months
            if add_outline:
                seen_months.add(m_key)
                self._emit_progress(
                    0.42 + 0.36 * (wk.index / max(1, total_w)),
                    f"[{e.short_name}] 주간계획 {wk.anchor_year}년 {wk.anchor_month}월 생성 중...",
                )
            self._page_weekly_left(c, wk, add_month_outline=add_outline)
            self._page_weekly_right(c, wk)

    def _page_weekly_left(self, c: Canvas, wk, add_month_outline: bool) -> None:
        """Exact replica of original p.76 Weekly Left Page (Don't Forget + Weekly Meeting + Check/Habit + 3 or 4 Day Columns)."""
        e = self.edition
        dest = f"week_{wk.index}_L"
        outline_t = f"{wk.anchor_year}년 {wk.anchor_month:02d}월 주간계획" if add_month_outline else None
        self._begin_page(c, dest=dest, outline_title=outline_t, outline_level=2, active_life_idx=1)

        month_dest = self.dest_map[f"month_{wk.anchor_year}_{wk.anchor_month:02d}"]

        # Top Header: Month + Review Monthly link + 5-Symbol Legend
        draw_text_top(c, 22.0, 52.0, str(wk.anchor_month), font=FONT_SANS_BOLD, size=18.5, color="#2A2F38")
        off = 48.0 if wk.anchor_month >= 10 else 38.0
        draw_text_top(c, off, 51.0, MONTH_NAMES_EN[wk.anchor_month], font=FONT_SANS, size=7.8, color="#3A404A")
        draw_text_top(c, off + len(MONTH_NAMES_EN[wk.anchor_month]) * 4.8 + 4.0, 51.0, str(wk.anchor_year), font=FONT_SANS_BOLD, size=8.0, color=e.yearly_accent)
        # Clickable Month Header -> Monthly Plan
        add_internal_link(c, month_dest, 20.0, 34.0, 122.0, 55.0)

        # Review Monthly checkbox & link
        draw_rect_top(c, 124.0, 44.5, 6.8, 6.8, fill="#FFFFFF", stroke="#4C525C", stroke_w=0.6)
        draw_text_top(c, 134.0, 50.5, "Review Monthly", font=FONT_SANS_BOLD, size=6.0, color=e.blue_zone_text)
        add_internal_link(c, month_dest, 122.0, 40.0, 195.0, 55.0)

        draw_five_symbol_legend(c, CONTENT_R, 51.5)

        # Top Objectives Strip (y=56..114)
        top_y = 56.0
        top_h = 58.0
        draw_rect_top(c, CONTENT_L, top_y, CONTENT_R - CONTENT_L, top_h, stroke="#88909C", stroke_w=0.6)
        sidebar_w = 88.0 if len(wk.left_days) == 3 else 76.0
        day_area_l = CONTENT_L + sidebar_w
        day_area_w = CONTENT_R - day_area_l

        draw_line_top(c, day_area_l, top_y, day_area_l, top_y + top_h, color="#C3C9D2", width=0.5, dash=[2, 2])
        draw_text_top(c, CONTENT_L + 4.0, top_y + 10.5, "Don't Forget", font=FONT_SANS_BOLD, size=6.3, color=e.blue_zone_text)

        half_w = day_area_w / 2.0
        for bi, label in enumerate((e.work_obj_label.split("(")[0].strip(), e.personal_obj_label.split("(")[0].strip())):
            bx = day_area_l + bi * half_w
            draw_text_top(c, bx + 4.0, top_y + 10.5, label, font=FONT_SANS_BOLD, size=6.3, color=e.blue_zone_text)
            for k in range(3):
                draw_rect_top(c, bx + 4.0, top_y + 16.5 + k * 12.5, 6.4, 6.4, fill="#E2E5EB")

        # Main Body (y=114..592)
        body_y = top_y + top_h
        body_bottom = 592.0
        draw_rect_top(c, CONTENT_L, body_y, sidebar_w, body_bottom - body_y, stroke="#88909C", stroke_w=0.6)

        # Left Sidebar: Weekly Meeting (top) + Check / Habit 7-day grid (bottom y=424..592)
        draw_text_top(c, CONTENT_L + 4.0, body_y + 11.5, e.meeting_label, font=FONT_SANS_BOLD, size=6.3, color=e.blue_zone_text)
        draw_line_top(c, CONTENT_L + 4.0, 268.0, CONTENT_L + sidebar_w - 4.0, 268.0, color="#D5DAE2", width=0.45, dash=[1.5, 1.5])

        habit_top = 424.0
        draw_line_top(c, CONTENT_L, habit_top, CONTENT_L + sidebar_w, habit_top, color="#88909C", width=0.6)
        draw_text_top(c, CONTENT_L + 4.0, habit_top + 11.5, "Check / Habit", font=FONT_SANS_BOLD, size=6.3, color=e.blue_zone_text)
        # 7-day x 11-row habit dot/dashed grid
        hg_top = habit_top + 18.0
        hg_h = body_bottom - hg_top
        h_rows = 10
        h_cols = 7
        for r in range(1, h_rows):
            ry = hg_top + r * (hg_h / h_rows)
            draw_line_top(c, CONTENT_L + 2.0, ry, CONTENT_L + sidebar_w - 2.0, ry, color="#CFD5DF", width=0.35, dash=[1.2, 1.4])
        for col in range(1, h_cols):
            hx = CONTENT_L + col * (sidebar_w / h_cols)
            draw_line_top(c, hx, hg_top, hx, body_bottom, color="#CFD5DF", width=0.35, dash=[1.2, 1.4])

        # Day Columns (3 cols MON-WED or 4 cols SUN-WED)
        self._draw_weekly_day_columns(c, wk.left_days, day_area_l, CONTENT_R, body_y, body_bottom, show_left_hours=True)
        draw_3p_emblem(c, 210.0, 600.0, color="#6A727E", scale=0.52)

    def _page_weekly_right(self, c: Canvas, wk) -> None:
        """Exact replica of original p.75 Weekly Right Page (3-col Top Objectives + 4 or 3 Day Columns)."""
        e = self.edition
        dest = f"week_{wk.index}_R"
        self._begin_page(c, dest=dest, active_life_idx=1)

        month_dest = self.dest_map[f"month_{wk.anchor_year}_{wk.anchor_month:02d}"]
        draw_text_top(c, 22.0, 52.0, str(wk.anchor_month), font=FONT_SANS_BOLD, size=18.5, color="#2A2F38")
        off = 48.0 if wk.anchor_month >= 10 else 38.0
        draw_text_top(c, off, 51.0, MONTH_NAMES_EN[wk.anchor_month], font=FONT_SANS, size=7.8, color="#3A404A")
        draw_text_top(c, off + len(MONTH_NAMES_EN[wk.anchor_month]) * 4.8 + 4.0, 51.0, str(wk.anchor_year), font=FONT_SANS_BOLD, size=8.0, color=e.yearly_accent)
        add_internal_link(c, month_dest, 20.0, 34.0, 130.0, 55.0)

        draw_text_top(c, CONTENT_R, 50.5, f"3P BINDER · {e.short_name} Weekly", font=FONT_SANS_BOLD, size=6.2, color=e.blue_zone_text, align="right")

        # Top 3-col Objectives Strip (Work | Personal | Study & Book)
        top_y = 56.0
        top_h = 58.0
        draw_rect_top(c, CONTENT_L, top_y, CONTENT_R - CONTENT_L, top_h, stroke="#88909C", stroke_w=0.6)
        third_w = (CONTENT_R - CONTENT_L) / 3.0
        titles = [
            e.work_obj_label.split("(")[0].strip(),
            e.personal_obj_label.split("(")[0].strip(),
            e.study_label,
        ]
        for bi, label in enumerate(titles):
            bx = CONTENT_L + bi * third_w
            if bi > 0:
                draw_line_top(c, bx, top_y + 3.0, bx, top_y + top_h - 3.0, color="#D3D8E0", width=0.45, dash=[1.5, 1.5])
            draw_text_top(c, bx + 4.0, top_y + 10.5, label, font=FONT_SANS_BOLD, size=6.3, color=e.blue_zone_text)
            for k in range(3):
                draw_rect_top(c, bx + 4.0, top_y + 16.5 + k * 12.5, 6.4, 6.4, fill="#E2E5EB")

        body_y = top_y + top_h
        body_bottom = 592.0
        self._draw_weekly_day_columns(c, wk.right_days, CONTENT_L, CONTENT_R, body_y, body_bottom, show_left_hours=True)
        draw_text_top(c, CONTENT_R, 599.5, f"© 3P BINDER  ·  {self.year} {e.short_name}", font=FONT_SANS, size=5.2, color="#7A828F", align="right")

    def _draw_weekly_day_columns(
        self,
        c: Canvas,
        days: List[dt.date],
        x_left: float,
        x_right: float,
        y_top: float,
        y_bottom: float,
        show_left_hours: bool = True,
    ) -> None:
        """Draws the iconic 3P Weekly day columns: Header + Event + 7 To-Do boxes + 05:00..24:00 plan|do + Blue Zone!"""
        e = self.edition
        n = len(days)
        col_w = (x_right - x_left) / n
        hdr_h = 16.5
        event_h = 16.5
        todo_h = 122.0
        tl_top = y_top + hdr_h + event_h + todo_h  # 269.0
        tl_h = y_bottom - tl_top  # 323.0 -> 19 hours (5..24) = 17.0 pt/hour!
        hour_h = tl_h / 19.0

        # Blue Zone shading bands across all day columns: 05-09 (h 0..4), 12-13 (h 7..8), 18-24 (h 13..19)
        for h_start, h_end in ((0, 4), (7, 8), (13, 19)):
            draw_rect_top(
                c,
                x_left,
                tl_top + h_start * hour_h,
                x_right - x_left,
                (h_end - h_start) * hour_h,
                fill=e.blue_zone_fill,
            )

        # Header band background
        draw_rect_top(c, x_left, y_top, x_right - x_left, hdr_h, fill=e.blue_zone_fill)

        # Hour labels & horizontal lines (5..12, 1..12)
        hour_labels = ["5", "6", "7", "8", "9", "10", "11", "12", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"]
        for hi in range(20):
            hy = tl_top + hi * hour_h
            is_major = hi in (0, 4, 7, 8, 13, 19)
            draw_line_top(c, x_left, hy, x_right, hy, color="#8A929F" if is_major else "#B9C0CB", width=0.55 if is_major else 0.35)
            # Half-hour dotted guide
            if hi < 19:
                draw_line_top(c, x_left, hy + hour_h / 2.0, x_right, hy + hour_h / 2.0, color="#D8DDE5", width=0.28, dash=[1.0, 1.8])
            # Left & right hour digits
            if show_left_hours:
                draw_text_top(c, x_left - 3.5, hy + 2.2, hour_labels[hi], font=FONT_SANS, size=5.5, color="#525A66", align="right")
            draw_text_top(c, x_right + 3.5, hy + 2.2, hour_labels[hi], font=FONT_SANS, size=5.5, color="#525A66", align="left")

        # Day Columns
        for ci, d in enumerate(days):
            cx0 = x_left + ci * col_w
            info = self.cal.day_info(d)
            dow_en = DAY_EN_MON[d.weekday()]
            num_col = "#D05A66" if info.is_red else ("#2E86C1" if info.is_saturday else "#2B3038")
            dow_col = "#D05A66" if info.is_red else ("#2E86C1" if info.is_saturday else "#565E6A")

            # White pill behind day number (exact original look!)
            pill_w = 18.0
            pill_x = cx0 + col_w * 0.28
            draw_rect_top(c, pill_x, y_top + 2.6, pill_w, 11.4, fill="#FFFFFF", radius=1.5)
            draw_text_top(c, pill_x + pill_w / 2.0, y_top + 11.2, str(d.day), font=FONT_SANS_BOLD, size=7.8, color=num_col, align="center")
            draw_text_top(c, pill_x + pill_w + 5.0, y_top + 11.0, dow_en, font=FONT_SANS_BOLD, size=6.8, color=dow_col)

            # Holiday micro-tag inside Event row
            if ci == 0:
                draw_text_top(c, cx0 + 3.0, y_top + hdr_h + 10.5, "Event", font=FONT_SANS, size=5.4, color=e.blue_zone_text)
                draw_text_top(c, cx0 + 3.0, y_top + hdr_h + event_h + 10.0, "To-do", font=FONT_SANS, size=5.4, color=e.blue_zone_text)
            if info.holiday:
                draw_text_top(c, cx0 + col_w - 3.0, y_top + hdr_h + 10.8, info.holiday[:7], font=FONT_SANS_BOLD, size=5.0, color="#C84B59", align="right")

            # 7 To-do checkboxes
            for ti in range(7):
                ty_box = y_top + hdr_h + event_h + 15.0 + ti * 14.8
                draw_rect_top(c, cx0 + 4.5, ty_box, 6.2, 6.2, fill="#E2E5EB")

            # Vertical plan | do divider inside timeline
            plan_w = 11.5
            draw_line_top(c, cx0 + plan_w * 0.5, tl_top, cx0 + plan_w * 0.5, y_bottom, color="#C5CCD6", width=0.35, dash=[1.2, 1.5])
            draw_line_top(c, cx0 + plan_w, tl_top, cx0 + plan_w, y_bottom, color="#8D95A2", width=0.5)
            # Managing line near right of column
            draw_line_top(c, cx0 + col_w - 15.0, tl_top, cx0 + col_w - 15.0, y_bottom, color="#CBD1DA", width=0.35, dash=[1.2, 1.6])

            # Habit (6:00) & Thanks (10:00 PM) markers on first day column
            if ci == 0:
                draw_text_top(c, cx0 + plan_w + 3.0, tl_top + 1.55 * hour_h, "Habit", font=FONT_SANS, size=5.2, color=e.blue_zone_text)
                draw_text_top(c, cx0 + plan_w + 3.0, tl_top + 17.55 * hour_h, "Thanks", font=FONT_SANS, size=5.2, color=e.blue_zone_text)
                draw_text_top(c, cx0 + 2.0, y_bottom + 7.5, "plan", font=FONT_SANS, size=4.6, color="#6D7582")
                draw_text_top(c, cx0 + plan_w + 2.0, y_bottom + 7.5, "do", font=FONT_SANS, size=4.6, color="#6D7582")

            # Column outer border
            draw_line_top(c, cx0, y_top, cx0, y_bottom, color="#88909C", width=0.6)

        # Horizontal dividers for Event & To-do + outer frame
        draw_line_top(c, x_left, y_top + hdr_h + event_h, x_right, y_top + hdr_h + event_h, color="#88909C", width=0.6)
        draw_rect_top(c, x_left, y_top, x_right - x_left, y_bottom - y_top, stroke="#7B8390", stroke_w=0.65)

    # =========================================================================
    # LIFE 3: MEMO / STUDY / LECTURE NOTE
    # =========================================================================
    def _build_life3_memo(self, c: Canvas) -> None:
        self._page_life_cover(c, 2)
        # TO-DO NOTE x2
        for i in range(2):
            self._page_todo_note(c, dest="l3_todo" if i == 0 else None, outline_t="TO-DO NOTE" if i == 0 else None)
        # 3P NOTE x3
        for i in range(3):
            self._page_3p_note(c, title="3P NOTE", active_life_idx=2, dest="l3_3p" if i == 0 else None, outline_t="3P NOTE" if i == 0 else None)
        # Grid Note x2
        for i in range(2):
            self._page_grid_note(c, title="격자노트 (GRID NOTE)", active_life_idx=2, dest="l3_grid" if i == 0 else None, outline_t="격자노트" if i == 0 else None)
        # Lined Note x2
        for i in range(2):
            self._page_lined_note(c, title="유선노트 (LINED NOTE)", active_life_idx=2, dest="l3_lined" if i == 0 else None, outline_t="유선노트" if i == 0 else None)
        # Blank Note x2
        for i in range(2):
            self._page_blank_note(c, title="무선노트 (BLANK NOTE)", active_life_idx=2, dest="l3_blank" if i == 0 else None, outline_t="무선노트" if i == 0 else None)

    def _page_todo_note(self, c: Canvas, dest: Optional[str], outline_t: Optional[str]) -> None:
        e = self.edition
        self._begin_page(c, dest=dest, outline_title=outline_t, outline_level=1, active_life_idx=2)
        self._header_bar(c, "TO-DO NOTE", "3열 실행 체크리스트 + 하단 메모 (주간계획 보조 속지)", e.life_tabs[2].color)
        col_w = (CONTENT_R - CONTENT_L) / 3.0
        for ci in range(3):
            cx0 = CONTENT_L + ci * col_w
            draw_rect_top(c, cx0, 76.0, col_w, 18.0, fill=e.blue_zone_fill, stroke="#B4BCC7", stroke_w=0.5)
            draw_rect_top(c, cx0 + 5.0, 79.5, 22.0, 11.0, fill="#FFFFFF", stroke="#C3C9D2", stroke_w=0.4)
            draw_rect_top(c, cx0, 94.0, col_w, 336.0, stroke="#B4BCC7", stroke_w=0.5)
            for row in range(16):
                ry = 110.0 + row * 20.0
                draw_rect_top(c, cx0 + 6.0, ry - 5.5, 5.8, 5.8, fill="#E2E5EB")
                draw_line_top(c, cx0 + 15.0, ry, cx0 + col_w - 5.0, ry, color="#E4E8EE", width=0.4)
        # Bottom Memo box
        draw_rect_top(c, CONTENT_L, 438.0, CONTENT_R - CONTENT_L, 154.0, stroke="#B4BCC7", stroke_w=0.6)
        draw_text_top(c, CONTENT_L + 6.0, 450.0, "Memo", font=FONT_SANS_BOLD, size=6.8, color=e.life_tabs[2].color)
        for ln in range(6):
            draw_line_top(c, CONTENT_L + 6.0, 470.0 + ln * 21.0, CONTENT_R - 6.0, 470.0 + ln * 21.0, color="#E2E6EC", width=0.45)

    def _page_3p_note(
        self,
        c: Canvas,
        title: str,
        active_top_idx: Optional[int] = None,
        active_life_idx: Optional[int] = None,
        all_life_colored: bool = False,
        dest: Optional[str] = None,
        outline_t: Optional[str] = None,
    ) -> None:
        """Iconic 3P Note: Date header + Left 5mm dot-grid body + Right ㄱ-shaped Key Summary sidebar!"""
        self._begin_page(
            c,
            dest=dest,
            outline_title=outline_t,
            outline_level=1,
            active_top_idx=active_top_idx,
            active_life_idx=active_life_idx,
            all_life_colored=all_life_colored,
        )
        draw_text_top(c, CONTENT_L, 48.0, title, font=FONT_SANS_BOLD, size=9.2, color="#2D323B")
        draw_text_top(c, CONTENT_R, 48.0, f"Date :  {self.year} .      .      .", font=FONT_SANS, size=7.2, color="#6A7382", align="right")
        draw_line_top(c, CONTENT_L, 56.0, CONTENT_R, 56.0, color="#7C8491", width=0.75)

        split_x = 292.0
        top_y = 62.0
        bot_y = 590.0
        # Left Dot Grid (5mm ≈ 14.17pt)
        c.saveState()
        c.setFillColor(HexColor("#B8C0CC"))
        step = 13.5
        gx = CONTENT_L + 6.0
        while gx < split_x - 4.0:
            gy = top_y + 10.0
            while gy < bot_y - 4.0:
                c.circle(gx, ty(gy), 0.55, stroke=0, fill=1)
                gy += step
            gx += step
        c.restoreState()

        # Right Key Summary Sidebar (ㄱ-shape)
        draw_line_top(c, split_x, top_y, split_x, bot_y, color="#8F97A4", width=0.65)
        draw_line_top(c, split_x, top_y + 18.0, CONTENT_R, top_y + 18.0, color="#C3C9D2", width=0.5)
        draw_text_top(c, split_x + 6.0, top_y + 12.2, "KEY SUMMARY", font=FONT_SANS_BOLD, size=6.6, color="#4E5868")
        ly = top_y + 38.0
        while ly < bot_y - 6:
            draw_line_top(c, split_x + 6.0, ly, CONTENT_R - 4.0, ly, color="#E4E8EE", width=0.4, dash=[1.5, 1.5])
            ly += 20.0
        draw_rect_top(c, CONTENT_L, top_y, CONTENT_R - CONTENT_L, bot_y - top_y, stroke="#9FA7B3", stroke_w=0.55)

    def _page_grid_note(self, c: Canvas, title: str, active_life_idx: int, dest: Optional[str], outline_t: Optional[str]) -> None:
        self._begin_page(c, dest=dest, outline_title=outline_t, outline_level=1, active_life_idx=active_life_idx)
        draw_text_top(c, CONTENT_L, 48.0, title, font=FONT_SANS_BOLD, size=8.8, color="#2D323B")
        draw_text_top(c, CONTENT_R, 48.0, f"Date :  {self.year} .      .      .", font=FONT_SANS, size=7.0, color="#6A7382", align="right")
        top_y, bot_y = 60.0, 590.0
        step = 13.5
        x = CONTENT_L
        while x <= CONTENT_R + 0.5:
            draw_line_top(c, x, top_y, x, bot_y, color="#E2E6ED", width=0.35)
            x += step
        y = top_y
        while y <= bot_y + 0.5:
            draw_line_top(c, CONTENT_L, y, CONTENT_R, y, color="#E2E6ED", width=0.35)
            y += step
        draw_rect_top(c, CONTENT_L, top_y, CONTENT_R - CONTENT_L, bot_y - top_y, stroke="#9FA7B3", stroke_w=0.55)

    def _page_lined_note(self, c: Canvas, title: str, active_life_idx: int, dest: Optional[str], outline_t: Optional[str]) -> None:
        self._begin_page(c, dest=dest, outline_title=outline_t, outline_level=1, active_life_idx=active_life_idx)
        draw_text_top(c, CONTENT_L, 48.0, title, font=FONT_SANS_BOLD, size=8.8, color="#2D323B")
        draw_text_top(c, CONTENT_R, 48.0, f"Date :  {self.year} .      .      .", font=FONT_SANS, size=7.0, color="#6A7382", align="right")
        draw_line_top(c, CONTENT_L, 56.0, CONTENT_R, 56.0, color="#7C8491", width=0.7)
        draw_text_top(c, CONTENT_L, 71.0, "Subject :", font=FONT_SANS_BOLD, size=7.2, color="#636B78")
        draw_line_top(c, CONTENT_L, 77.0, CONTENT_R, 77.0, color="#B2B9C5", width=0.55)
        y = 97.0
        while y <= 588.0:
            draw_line_top(c, CONTENT_L, y, CONTENT_R, y, color="#DCE0E8", width=0.45)
            y += 20.0

    def _page_blank_note(self, c: Canvas, title: str, active_life_idx: int, dest: Optional[str], outline_t: Optional[str]) -> None:
        self._begin_page(c, dest=dest, outline_title=outline_t, outline_level=1, active_life_idx=active_life_idx)
        draw_text_top(c, CONTENT_L, 48.0, title, font=FONT_SANS_BOLD, size=8.6, color="#8D95A2")
        draw_text_top(c, CONTENT_R, 48.0, f"{self.year} .      .      .", font=FONT_SANS, size=7.0, color="#9FA7B3", align="right")
        draw_line_top(c, CONTENT_L, 56.0, CONTENT_R, 56.0, color="#E2E6ED", width=0.5)

    # =========================================================================
    # LIFE 4: THINK / MEDITATION / JOURNAL
    # =========================================================================
    def _build_life4_think(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 3)

        # IDEA NOTE x2
        for i in range(2):
            self._begin_page(c, dest="l4_idea" if i == 0 else None, outline_title="IDEA NOTE" if i == 0 else None, outline_level=1, active_life_idx=3)
            self._header_bar(c, "IDEA NOTE", "번뜩이는 영감 · 출처 · 실행 아이디어 기록", e.life_tabs[3].color)
            cols = [("Date", 46.0), ("Source (출처)", 78.0), ("Idea & Action (아이디어 및 적용)", CONTENT_R - CONTENT_L - 124.0)]
            self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=16, row_h=30.0, header_fill=e.blue_zone_fill)

        # THINK NOTE x2 (dot grid)
        for i in range(2):
            self._page_3p_note(c, title="THINK NOTE (묵상·생각정리)", active_life_idx=3, dest="l4_think" if i == 0 else None, outline_t="THINK NOTE" if i == 0 else None)

        # THANKS NOTE x2
        for i in range(2):
            self._begin_page(c, dest="l4_thanks" if i == 0 else None, outline_title="THANKS NOTE (감사노트)" if i == 0 else None, outline_level=1, active_life_idx=3)
            self._header_bar(c, "THANKS NOTE (매일 감사 기록)", "작은 감사 3가지가 마음과 시선을 바꿉니다", e.life_tabs[3].color)
            cols = [("Date", 48.0), ("오늘의 감사 3가지 (Gratitude Log)", CONTENT_R - CONTENT_L - 48.0)]
            self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=14, row_h=34.0, header_fill=e.blue_zone_fill)

        # YEARLY THANKS
        self._begin_page(c, dest="l4_yearly_thanks", outline_title=f"{self.year} YEARLY THANKS", outline_level=1, active_life_idx=3)
        self._header_bar(c, f"{self.year} YEARLY THANKS", "한 해를 돌아보며 남기는 감사 피드백과 새해 다짐", e.life_tabs[3].color)
        blocks = [
            (f"{self.year}년 가장 감사했던 5가지 사건과 사람", 210.0),
            (f"{self.year}년 나를 가장 크게 성장시킨 배움과 깨달음", 145.0),
            (f"{self.year + 1}년 새해를 향한 기대와 기도·다짐", 135.0),
        ]
        y = 80.0
        for label, bh in blocks:
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, bh, fill="#FFFFFF", stroke="#CFD5DF", stroke_w=0.6, radius=5.0)
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 18.0, fill=e.blue_zone_fill)
            draw_text_top(c, CONTENT_L + 8.0, y + 12.2, label, font=FONT_SANS_BOLD, size=7.1, color=e.life_tabs[3].color)
            ly = y + 36.0
            while ly < y + bh - 6:
                draw_line_top(c, CONTENT_L + 8.0, ly, CONTENT_R - 8.0, ly, color="#E4E8EE", width=0.45, dash=[2, 2])
                ly += 21.0
            y += bh + 12.0

    # =========================================================================
    # LIFE 5: KNOWLEDGE / LIBRARY / READING
    # =========================================================================
    def _build_life5_knowledge(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 4)

        # BOOK LIST
        self._begin_page(c, dest="l5_booklist", outline_title=f"{self.year} BOOK LIST", outline_level=1, active_life_idx=4)
        self._header_bar(c, f"{self.year} BOOK LIST (연간 독서 목록)", "목표 권수 : [      권]   |   완독할 때마다 별점과 한 줄 핵심을 기록하세요", e.life_tabs[4].color)
        cols = [("No", 22.0), ("완독일", 48.0), ("도서명", 132.0), ("저자 · 출판사", 84.0), ("핵심 메모", 90.0)]
        self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=20, row_h=24.0, header_fill=e.blue_zone_fill)

        # RECOMMENDED BOOKS
        self._begin_page(c, dest="l5_recommend", outline_title="추천도서 LIST", outline_level=1, active_life_idx=4)
        self._header_bar(c, "추천도서 LIST", "멘토 · 동역자 · 강의에서 추천받은 읽고 싶은 책 목록", e.life_tabs[4].color)
        cols = [("날짜", 46.0), ("도서명", 136.0), ("저자 · 출판사", 84.0), ("추천인", 50.0), ("완독", 60.0)]
        self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=20, row_h=24.0, header_fill=e.blue_zone_fill)

        # 본깨적 NOTE I x2 (4-quadrant)
        for i in range(2):
            self._begin_page(c, dest="l5_bkj1" if i == 0 else None, outline_title="본깨적 NOTE I" if i == 0 else None, outline_level=1, active_life_idx=4)
            self._header_bar(c, "본·깨·적 NOTE I (4분할 독서 노트)", "도서명 : _________________________   저자 : ______________   날짜 : ____.__.__", e.life_tabs[4].color)
            qw = (CONTENT_R - CONTENT_L - 8.0) / 2.0
            qh = 248.0
            quads = [("1. 본 것 (핵심 문장·사실)", 0, 0), ("2. 깨달은 것 (인사이트·묵상)", 1, 0), ("3. 적용할 것 (구체적 실행)", 0, 1), ("4. 기타 · 나누고 싶은 말", 1, 1)]
            for qtitle, col, row in quads:
                qx = CONTENT_L + col * (qw + 8.0)
                qy = 80.0 + row * (qh + 10.0)
                draw_rect_top(c, qx, qy, qw, qh, fill="#FFFFFF", stroke="#C6CDD7", stroke_w=0.6, radius=4.0)
                draw_rect_top(c, qx, qy, qw, 17.0, fill=e.blue_zone_fill)
                draw_text_top(c, qx + 7.0, qy + 11.8, qtitle, font=FONT_SANS_BOLD, size=7.0, color=e.life_tabs[4].color)
                ly = qy + 34.0
                while ly < qy + qh - 6:
                    draw_line_top(c, qx + 6.0, ly, qx + qw - 6.0, ly, color="#E5E9EF", width=0.4)
                    ly += 18.0

        # 본깨적 NOTE II x2 (Page-by-page table)
        for i in range(2):
            self._begin_page(c, dest="l5_bkj2" if i == 0 else None, outline_title="본깨적 NOTE II" if i == 0 else None, outline_level=1, active_life_idx=4)
            self._header_bar(c, "본·깨·적 NOTE II (페이지별 정밀 기록)", "도서명 : _________________________   저자 : ______________   별점 : ★★★", e.life_tabs[4].color)
            cols = [("Page", 30.0), ("본 것 (발췌)", 128.0), ("깨달은 것 (★)", 120.0), ("적용 (□)", 98.0)]
            self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=16, row_h=30.0, header_fill=e.blue_zone_fill)

        # GOOD QUOTES
        self._begin_page(c, dest="l5_quotes", outline_title="좋은 글 아카이브", outline_level=1, active_life_idx=4)
        self._header_bar(c, "좋은 글 · 명언 아카이브", "마음을 울린 문장, 성경 구절, 강연 명언을 모아둡니다", e.life_tabs[4].color)
        y = 80.0
        for _ in range(5):
            draw_rect_top(c, CONTENT_L, y, CONTENT_R - CONTENT_L, 94.0, fill="#FAFBFD", stroke="#CFD5DF", stroke_w=0.55, radius=5.0)
            draw_text_top(c, CONTENT_L + 8.0, y + 14.0, "“", font=FONT_SERIF_BOLD, size=14.0, color=e.life_tabs[4].color)
            for k in range(3):
                draw_line_top(c, CONTENT_L + 18.0, y + 26.0 + k * 19.0, CONTENT_R - 10.0, y + 26.0 + k * 19.0, color="#E2E6ED", width=0.45)
            draw_text_top(c, CONTENT_R - 10.0, y + 84.0, "출처 / 날짜 : ____________________________", font=FONT_SANS, size=6.0, color="#7A828F", align="right")
            y += 102.0

    # =========================================================================
    # LIFE 6: PROJECT SCHEDULE
    # =========================================================================
    def _build_life6_project(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 5)
        for i in range(3):
            self._begin_page(
                c,
                dest="l6_schedule" if i == 0 else None,
                outline_title="PROJECT SCHEDULE" if i == 0 else None,
                outline_level=1,
                active_life_idx=5,
            )
            self._header_bar(c, f"PROJECT SCHEDULE #{i+1}", "Subject : ___________________________   기간 : ____.__.__ ~ ____.__.__", e.life_tabs[5].color)
            cols = [("구분/단계", 68.0)] + [(d, (CONTENT_R - CONTENT_L - 68.0) / 7.0) for d in DAY_EN_SUN]
            self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=11, row_h=28.0, header_fill=e.blue_zone_fill)
            # Bottom grid memo
            draw_text_top(c, CONTENT_L, 422.0, "PROJECT MEMO & CHECKLIST", font=FONT_SANS_BOLD, size=7.2, color=e.life_tabs[5].color)
            top_y, bot_y = 428.0, 590.0
            step = 13.5
            x = CONTENT_L
            while x <= CONTENT_R + 0.5:
                draw_line_top(c, x, top_y, x, bot_y, color="#E4E8EE", width=0.35)
                x += step
            y = top_y
            while y <= bot_y + 0.5:
                draw_line_top(c, CONTENT_L, y, CONTENT_R, y, color="#E4E8EE", width=0.35)
                y += step
            draw_rect_top(c, CONTENT_L, top_y, CONTENT_R - CONTENT_L, bot_y - top_y, stroke="#A9B0BC", stroke_w=0.55)

    # =========================================================================
    # LIFE 7: EDITION-SPECIFIC COMMUNITY / GRADES / GPA / CONTACTS / ONLINE ID
    # =========================================================================
    def _build_life7_community(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 6)
        for sub_idx, (kind, label) in enumerate(e.community_pages):
            dest = f"l7_sub{sub_idx}"
            for rep in range(2):
                self._begin_page(
                    c,
                    dest=dest if rep == 0 else None,
                    outline_title=label if rep == 0 else None,
                    outline_level=1,
                    active_life_idx=6,
                )
                self._header_bar(c, label, f"{e.short_name} 맞춤 관리 시트 ({rep + 1}/2)", e.life_tabs[6].color)
                if kind == "gpa":
                    # University GPA 4.5 Sheet
                    draw_rect_top(c, CONTENT_L, 76.0, CONTENT_R - CONTENT_L, 28.0, fill=e.blue_zone_fill, stroke="#C8CED8", stroke_w=0.5, radius=4.0)
                    draw_text_top(c, CONTENT_L + 8.0, 93.0, f"학기 : {self.year}-___학기    |    총 이수학점 : [     ]    |    전체 평점 : [     / 4.50]    |    전공 평점 : [     ]", font=FONT_SANS_BOLD, size=6.8, color=e.life_tabs[6].color)
                    cols = [("학기", 46.0), ("과목명", 122.0), ("이수구분", 50.0), ("학점", 32.0), ("성적", 38.0), ("평점/메모", 88.0)]
                    self._draw_simple_table(c, CONTENT_L, 112.0, cols, rows=17, row_h=26.5, header_fill=e.blue_zone_fill)
                elif kind == "grades":
                    # Highschool Mock / School Exam Grade Tracker
                    draw_rect_top(c, CONTENT_L, 76.0, CONTENT_R - CONTENT_L, 28.0, fill=e.blue_zone_fill, stroke="#C8CED8", stroke_w=0.5, radius=4.0)
                    draw_text_top(c, CONTENT_L + 8.0, 93.0, f"{self.year}년 목표 대학 : ___________________   |   목표 등급 : 국[ ] 수[ ] 영[ ] 탐1[ ] 탐2[ ]", font=FONT_SANS_BOLD, size=6.8, color=e.life_tabs[6].color)
                    cols = [("시험명/날짜", 82.0), ("국어", 44.0), ("수학", 44.0), ("영어", 44.0), ("탐구1", 44.0), ("탐구2", 44.0), ("피드백/약점", 74.0)]
                    self._draw_simple_table(c, CONTENT_L, 112.0, cols, rows=15, row_h=30.0, header_fill=e.blue_zone_fill)
                elif kind == "phone":
                    cols = [("이름/소속", 76.0), ("휴대폰", 76.0), ("이메일/주소", 104.0), ("기념일·기도/메모", 120.0)]
                    self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=17, row_h=28.5, header_fill=e.blue_zone_fill)
                elif kind == "online_id":
                    cols = [("사이트 / 앱", 96.0), ("아이디 (ID)", 86.0), ("힌트 / 메모", 106.0), ("비고", 88.0)]
                    self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=18, row_h=27.0, header_fill=e.blue_zone_fill)
                else:
                    # events (경조사 / 심방 기록)
                    cols = [("날짜", 48.0), ("대상 · 내용", 134.0), ("수입/축의", 56.0), ("지출/부의", 56.0), ("비고/기도", 82.0)]
                    self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=18, row_h=27.0, header_fill=e.blue_zone_fill)

    # =========================================================================
    # LIFE 8: MY STORY / RECORD / PORTFOLIO
    # =========================================================================
    def _build_life8_mystory(self, c: Canvas) -> None:
        e = self.edition
        self._page_life_cover(c, 7)

        # Personal & Family Info
        self._begin_page(c, dest="l8_personal", outline_title="개인 · 가족 정보", outline_level=1, active_life_idx=7)
        self._header_bar(c, "PERSONAL & FAMILY INFORMATION", "나의 기본 정보와 사랑하는 가족의 기념일·기도제목", e.life_tabs[7].color)
        cols1 = [("항목", 82.0), ("내용", CONTENT_R - CONTENT_L - 82.0)]
        self._draw_labeled_matrix(
            c,
            CONTENT_L,
            78.0,
            cols1,
            ["성명 / 생년월일", "소속 / 직분·전공", "연락처 / 이메일", "주소", "혈액형 / 건강메모"],
            row_h=30.0,
            header_fill=e.blue_zone_fill,
        )
        draw_text_top(c, CONTENT_L, 260.0, "FAMILY INFORMATION (가족 정보)", font=FONT_SANS_BOLD, size=7.6, color=e.life_tabs[7].color)
        cols2 = [("관계", 52.0), ("성명", 64.0), ("생년월일(양/음)", 84.0), ("연락처", 76.0), ("메모/기도", 100.0)]
        self._draw_simple_table(c, CONTENT_L, 268.0, cols2, rows=10, row_h=29.5, header_fill=e.blue_zone_fill)

        # Career / Education / License
        self._begin_page(c, dest="l8_career", outline_title="경력 · 학력 · 자격 관리", outline_level=1, active_life_idx=7)
        self._header_bar(c, "CAREER · EDUCATION · LICENSE", "학력, 경력, 자격증, 수상 및 수료 이력 기록", e.life_tabs[7].color)
        cols = [("기간 / 날짜", 74.0), ("기관 · 과정 · 자격명", 172.0), ("주요 성과 및 비고", 130.0)]
        self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=17, row_h=28.5, header_fill=e.blue_zone_fill)

        # Cultural Life & Travel
        self._begin_page(c, dest="l8_culture", outline_title="문화생활 · 여행 기록", outline_level=1, active_life_idx=7)
        self._header_bar(c, "CULTURAL LIFE & TRAVEL", "공연 · 전시 · 영화 · 여행의 소중한 추억과 감상", e.life_tabs[7].color)
        cols = [("날짜", 48.0), ("장소 / 작품명", 122.0), ("함께한 사람", 66.0), ("감상 · 기억하고 싶은 순간", 140.0)]
        self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=16, row_h=30.0, header_fill=e.blue_zone_fill)

        # Ledger (금전출납 x2)
        for i in range(2):
            self._begin_page(c, dest="l8_ledger" if i == 0 else None, outline_title="금전출납 · 용돈기입" if i == 0 else None, outline_level=1, active_life_idx=7)
            self._header_bar(c, f"{self.year} 금전출납부 ({i + 1}/2)", "날짜 · 항목 · 수입 · 지출 · 현금/카드 · 잔액 관리", e.life_tabs[7].color)
            cols = [("날짜", 44.0), ("항목 (내역)", 128.0), ("수입", 54.0), ("지출", 54.0), ("구분", 38.0), ("잔액", 58.0)]
            self._draw_simple_table(c, CONTENT_L, 78.0, cols, rows=19, row_h=25.5, header_fill=e.blue_zone_fill)

    def _page_back_cover(self, c: Canvas) -> None:
        e = self.edition
        self._begin_page(
            c,
            dest="back_cover",
            outline_title="뒤표지",
            outline_level=0,
            all_life_colored=True,
            sheet_bg=e.cover_bg,
        )
        cx = SHEET_RIGHT / 2.0
        draw_3p_emblem(c, cx, 300.0, color=e.cover_accent, scale=1.35)
        draw_text_top(c, cx, 344.0, f"{self.year}  {e.name_ko}", font=FONT_SERIF_BOLD, size=10.5, color="#FFFFFF", align="center")
        draw_text_top(c, cx, 362.0, e.cover_tagline, font=FONT_SANS, size=6.8, color="#DCE1EA", align="center")

    # =========================================================================
    # SHARED LAYOUT HELPERS
    # =========================================================================
    def _header_bar(self, c: Canvas, title: str, subtitle: str, accent: str) -> None:
        draw_text_top(c, CONTENT_L, 48.0, title, font=FONT_SANS_BOLD, size=11.0, color=accent)
        draw_text_top(c, CONTENT_L, 61.5, subtitle, font=FONT_SANS, size=6.3, color="#6A7382")
        draw_line_top(c, CONTENT_L, 68.5, CONTENT_R, 68.5, color=accent, width=0.8)

    def _draw_wrapped(
        self, c: Canvas, x: float, y_top: float, text: str, max_chars: int, line_h: float, size: float, color: str
    ) -> None:
        words = text.split(" ")
        lines: List[str] = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
                cur = f"{cur} {w}".strip()
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        for idx, ln in enumerate(lines):
            draw_text_top(c, x, y_top + idx * line_h, ln, font=FONT_SANS, size=size, color=color)

    def _draw_simple_table(
        self,
        c: Canvas,
        x0: float,
        y0: float,
        cols: List[Tuple[str, float]],
        rows: int,
        row_h: float,
        header_fill: str,
    ) -> None:
        hdr_h = 18.0
        total_w = sum(w for _, w in cols)
        draw_rect_top(c, x0, y0, total_w, hdr_h, fill=header_fill, stroke="#9FA7B3", stroke_w=0.55)
        cx = x0
        for label, cw in cols:
            draw_text_top(c, cx + cw / 2.0, y0 + 12.2, label, font=FONT_SANS_BOLD, size=6.5, color="#2D333D", align="center")
            draw_line_top(c, cx, y0, cx, y0 + hdr_h + rows * row_h, color="#C3C9D2", width=0.45)
            cx += cw
        draw_line_top(c, x0 + total_w, y0, x0 + total_w, y0 + hdr_h + rows * row_h, color="#9FA7B3", width=0.55)
        for r in range(rows + 1):
            ry = y0 + hdr_h + r * row_h
            draw_line_top(c, x0, ry, x0 + total_w, ry, color="#C7CDD6" if r < rows else "#9FA7B3", width=0.45)

    def _draw_labeled_matrix(
        self,
        c: Canvas,
        x0: float,
        y0: float,
        cols: List[Tuple[str, float]],
        row_labels: List[str],
        row_h: float,
        header_fill: str,
    ) -> None:
        self._draw_simple_table(c, x0, y0, cols, rows=len(row_labels), row_h=row_h, header_fill=header_fill)
        first_w = cols[0][1]
        for r, rlabel in enumerate(row_labels):
            ry = y0 + 18.0 + r * row_h
            draw_rect_top(c, x0, ry, first_w, row_h, fill="#F7F8FA", stroke="#C3C9D2", stroke_w=0.45)
            parts = rlabel.split("\n")
            base_y = ry + row_h / 2.0 - (len(parts) - 1) * 5.0 + 2.5
            for pi, p in enumerate(parts):
                draw_text_top(c, x0 + first_w / 2.0, base_y + pi * 10.0, p, font=FONT_SANS_BOLD, size=6.5, color="#2F3540", align="center")


def generate_binder_pdf(
    options: BuildOptions,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> BuildResult:
    builder = ThreePBinderPDFBuilder(options, progress_cb=progress_cb)
    return builder.build()


def verify_pdf_integrity(pdf_path: str, expected_year: int) -> Dict[str, object]:
    """Deep automated verification using PyMuPDF: checks page size, links, zero broken targets, outline & year."""
    import fitz

    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    sizes = set((round(p.rect.width, 1), round(p.rect.height, 1)) for p in doc)
    total_links = 0
    broken_links = 0
    min_links = 999999
    max_links = 0
    for p in doc:
        lks = p.get_links()
        lc = len(lks)
        total_links += lc
        min_links = min(min_links, lc)
        max_links = max(max_links, lc)
        for lk in lks:
            pg = lk.get("page")
            try:
                pg_idx = int(pg) if pg is not None else -1
            except (TypeError, ValueError):
                pg_idx = -1
            if pg_idx < 0 or pg_idx >= total_pages:
                broken_links += 1
    toc = doc.get_toc()
    cover_text = doc[0].get_text("text")
    has_year = str(expected_year) in cover_text
    doc.close()
    return {
        "file": os.path.basename(pdf_path),
        "pages": total_pages,
        "sizes_pt": list(sizes),
        "total_links": total_links,
        "min_links_per_page": min_links,
        "max_links_per_page": max_links,
        "broken_links": broken_links,
        "outline_entries": len(toc),
        "cover_has_expected_year": has_year,
        "size_mb": round(os.path.getsize(pdf_path) / (1024 * 1024), 2),
    }

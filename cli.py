#!/usr/bin/env python3
"""Command-line interface for generating hyperlinked GoodNotes 3P Binder PDFs for ANY year."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.editions import EDITION_ORDER, EDITIONS
from core.pdf_builder import BuildOptions, generate_binder_pdf, verify_pdf_integrity


def default_filename(year: int, edition_id: str, owner: str) -> str:
    ed = EDITIONS[edition_id]
    suffix = f"_{owner.strip()}" if owner.strip() else ""
    return f"디지털_3P바인더_{year}년_{ed.short_name}(아이패드_굿노트용){suffix}.pdf"


def main() -> int:
    parser = argparse.ArgumentParser(description="디지털 3P 바인더 굿노트 PDF 자동 생성기")
    parser.add_argument("--year", type=int, default=2027, help="생성 연도 (예: 2027, 2028 ...)")
    parser.add_argument(
        "--edition",
        choices=["all", *EDITION_ORDER],
        default="all",
        help="생성할 에디션 (all | pastoral | business | highschool | university)",
    )
    parser.add_argument(
        "--owner",
        type=str,
        default=None,
        help='바인더 저자 이름 (미지정 시 에디션 기본값, "" 또는 --blank-owner 시 저자 이름 비워두기)',
    )
    parser.add_argument(
        "--blank-owner",
        action="store_true",
        help="저자 이름을 완전히 비워둔 배포용 PDF 생성",
    )
    parser.add_argument(
        "--org",
        type=str,
        default=None,
        help='교회/회사/학교명 (미지정 시 에디션 기본값, "" 또는 --blank-org 시 비워두기)',
    )
    parser.add_argument(
        "--blank-org",
        action="store_true",
        help="소속(교회/회사/학교명)을 비워둠",
    )
    parser.add_argument(
        "--week-start",
        choices=["auto", "sun", "mon"],
        default="auto",
        help="주간 시작 요일 (auto: 목회=주일 / 기타=월요일)",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default=str(BASE_DIR / "output_2027"),
        help="PDF 저장 폴더",
    )
    parser.add_argument("--verify", action="store_true", help="생성 후 하이퍼링크·페이지 무결성 자동 검증")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = EDITION_ORDER if args.edition == "all" else [args.edition]

    for eid in targets:
        ed = EDITIONS[eid]
        owner_val: Optional[str] = "" if args.blank_owner else args.owner
        org_val: Optional[str] = "" if args.blank_org else args.org
        effective_owner = (ed.default_owner if owner_val is None else owner_val).strip()
        fname = default_filename(args.year, eid, effective_owner)
        out_path = out_dir / fname
        print(f"\n▶ 생성 시작: {fname}")
        res = generate_binder_pdf(
            BuildOptions(
                year=args.year,
                edition_id=eid,
                output_path=str(out_path),
                owner_name=owner_val,
                org_name=org_val,
                week_start=args.week_start,
            ),
            progress_cb=lambda r, m: print(f"  [{int(r*100):3d}%] {m}") if r in (0.03, 0.42, 1.0) else None,
        )
        if args.verify:
            rep = verify_pdf_integrity(res.output_path, args.year)
            print("  ✓ 검증 결과:", json.dumps(rep, ensure_ascii=False))
        else:
            print(f"  ✓ 완료: {res.total_pages}p, 링크 {res.total_links:,}개, {res.file_size_bytes / 1048576:.2f} MB")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

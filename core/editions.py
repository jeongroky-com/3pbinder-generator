"""Four complete 3P Binder Edition Specifications:
1. pastoral   — 목회자용 (주일 시작 기본, 깊은 네이비·골드)
2. business   — 일반/비즈니스용 (월요일 시작 기본, 클래식 3P 차콜)
3. highschool — 고등학생용 (월요일 시작 기본, 로즈블러시·크림 프리미엄)
4. university — 대학생용 (월요일 시작 기본, 라벤더·모브·샴페인 프리미엄)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class TabDef:
    key: str
    label: str
    en_label: str
    subtitle: str
    color: str  # Hex color (e.g. '#B8556B')


@dataclass(frozen=True)
class EditionSpec:
    id: str
    name_ko: str
    short_name: str
    default_week_start: str  # 'sun' or 'mon'
    default_owner: str
    default_org: str
    cover_bg: str
    cover_accent: str
    cover_pattern_color: str
    cover_title_line1: str
    cover_title_line2: str
    cover_tagline: str
    menu_bg: str
    menu_work_accent: str
    menu_life_accent: str
    yearly_bg: str
    yearly_accent: str
    blue_zone_fill: str
    blue_zone_text: str
    top_tabs: List[TabDef]  # Exactly 8 top tabs (+ 9th custom tab reachable from MENU)
    life_tabs: List[TabDef]  # Exactly 8 right vertical tabs
    # Labels tailored to the edition
    work_obj_label: str
    personal_obj_label: str
    study_label: str
    meeting_label: str
    monthly_sym1: str  # ●
    monthly_sym2: str  # ▲
    monthly_sym3: str  # ■
    # Edition-specific Community/Network & Manual labels
    community_pages: List[Tuple[str, str]]  # (sub_key, label)
    manual_headline: str
    manual_colors: List[Tuple[str, str, str, str]]  # (hex, name, meaning, tip)
    stickers: List[Tuple[str, str, str]]  # (title, sub, accent_hex) — 18 motivational stickers


PASTORAL_EDITION = EditionSpec(
    id="pastoral",
    name_ko="목회자용 디지털 3P 바인더",
    short_name="목회자용",
    default_week_start="sun",
    default_owner="이정록 목사",
    default_org="늘행복한교회",
    cover_bg="#233247",
    cover_accent="#D9B46C",
    cover_pattern_color="#415877",
    cover_title_line1="PASTORAL",
    cover_title_line2="3P BINDER",
    cover_tagline="교회 · 목회 · 개인의 거룩한 균형을 세우는 디지털 목회 바인더",
    menu_bg="#ECEEF2",
    menu_work_accent="#3B5578",
    menu_life_accent="#B8556B",
    yearly_bg="#E8EEF5",
    yearly_accent="#2E4A6F",
    blue_zone_fill="#E7EEF5",
    blue_zone_text="#426285",
    top_tabs=[
        TabDef("w1", "교회", "CHURCH", "교회를 세우는 노트", "#2C3E57"),
        TabDef("w2", "예배·설교", "WORSHIP", "말씀이 살아나는 노트", "#2C3E57"),
        TabDef("w3", "성도·심방", "SHEPHERDING", "영혼을 품는 노트", "#2C3E57"),
        TabDef("w4", "양육·제자", "DISCIPLES", "영혼이 자라는 노트", "#2C3E57"),
        TabDef("w5", "사역·기획", "MINISTRY", "열매 맺는 사역 노트", "#2C3E57"),
        TabDef("w6", "신학·연구", "STUDY", "깊이를 더하는 연구 노트", "#2C3E57"),
        TabDef("w7", "설교·자료", "ARCHIVE", "말씀의 지혜를 모으는 노트", "#2C3E57"),
        TabDef("w8", "목회일지", "PASTORAL LOG", "은혜가 보이는 목회 기록", "#2C3E57"),
    ],
    life_tabs=[
        TabDef("l1", "소명비전", "CALLING", "부르심이 이루어지는 노트", "#B8556B"),
        TabDef("l2", "주간계획", "WEEKLY", "사역과 쉼이 조화로운 노트", "#D06458"),
        TabDef("l3", "메모노트", "MEMO/NOTE", "영감과 메모가 살아나는 노트", "#D88F41"),
        TabDef("l4", "묵상생각", "MEDITATION", "말씀 묵상과 감사의 노트", "#5C99B3"),
        TabDef("l5", "지식서재", "LIBRARY", "독서와 지혜가 쌓이는 노트", "#55779E"),
        TabDef("l6", "프로젝트", "PROJECT", "특별사역과 절기를 준비하는 노트", "#85A04E"),
        TabDef("l7", "성도교제", "FELLOWSHIP", "성도와 동역자를 품는 노트", "#6E658C"),
        TabDef("l8", "나의역사", "MY STORY", "하나님과 동행한 나의 역사", "#5B845B"),
    ],
    work_obj_label="Ministry Objective",
    personal_obj_label="Personal & Family",
    study_label="Word & Book",
    meeting_label="Pastoral Meeting",
    monthly_sym1="공예배·설교",
    monthly_sym2="당회·사역",
    monthly_sym3="가정·안식",
    community_pages=[
        ("phone", "성도·동역자 주소록"),
        ("online_id", "교회·사역 ID 관리"),
        ("events", "경조사·심방 기록"),
    ],
    manual_headline="교회 · 목회 · 개인의 거룩한 균형을 세우는 3P 목회 시간경영 가이드",
    manual_colors=[
        ("#FF00A2", "분홍 · 본질 사역", "말씀·기도·예배·설교 준비·제자양육", "주간 30%+ 권장 (행 6:4)"),
        ("#FF9000", "주황 · 행정·운영", "회의·결재·시설·재정·행사 실무", "35% 초과 시 위임(→) 점검"),
        ("#00C853", "연두 · 영성·가정", "개인 QT(비설교)·가족 시간·안식일 쉼", "주 1일 안식일 사수 필수"),
        ("#00B8E6", "하늘 · 연구·건강", "신학/인문 독서·세미나·원어·운동", "장기 사역 지탱하는 투자"),
        ("#9130FF", "보라 · 심방·관계", "성도 심방·상담·새가족·동역자 교제", "영혼을 품는 목양 관계"),
    ],
    stickers=[
        ("기도로 시작하는 하루", "PRAY FIRST", "#B8556B"),
        ("오직 말씀과 기도에 전무", "ACTS 6:4", "#2E4A6F"),
        ("오늘도 은혜로 충분합니다", "SUFFICIENT GRACE", "#5B845B"),
        ("영혼을 품는 심방", "SHEPHERDING", "#6E658C"),
        ("안식일은 거룩한 재충전", "SABBATH REST", "#469686"),
        ("본 것을 깨닫고 적용하기", "본·깨·적", "#D88F41"),
        ("범사에 감사하라", "GIVE THANKS", "#D06458"),
        ("주일 예배 승리!", "SUNDAY WORSHIP", "#233247"),
        ("설교 본문 깊이 묵상", "WORD STUDY", "#55779E"),
        ("가정이 첫 번째 목회지", "FAMILY FIRST", "#B8556B"),
        ("중요한 것을 먼저 하기", "FIRST THINGS FIRST", "#D06458"),
        ("새가족 축복 & 정착", "WELCOME HOME", "#85A04E"),
        ("작은 순종이 기적을 만든다", "FAITHFULNESS", "#5C99B3"),
        ("적자생존 (적는 자가 산다)", "WRITE IT DOWN", "#4A494E"),
        ("하나님의 때를 신뢰하며", "GOD'S TIMING", "#6E658C"),
        ("건강한 몸에 건강한 사역", "HEALTHY PASTOR", "#5B845B"),
        ("동역자와 함께 멀리 가기", "TOGETHER", "#55779E"),
        ("오늘 내가 심을 은혜의 씨앗", "SEED OF GRACE", "#85A04E"),
    ],
)

BUSINESS_EDITION = EditionSpec(
    id="business",
    name_ko="일반·비즈니스용 디지털 3P 바인더",
    short_name="일반용",
    default_week_start="mon",
    default_owner="이정록",
    default_org="3P BINDER",
    cover_bg="#4E4C52",
    cover_accent="#D8C29D",
    cover_pattern_color="#706E75",
    cover_title_line1="DIGITAL",
    cover_title_line2="3P BINDER",
    cover_tagline="프로페셔널 성과와 삶의 균형을 설계하는 디지털 3P 바인더",
    menu_bg="#EAEBEC",
    menu_work_accent="#5AA195",
    menu_life_accent="#D06458",
    yearly_bg="#E6EDF4",
    yearly_accent="#52759A",
    blue_zone_fill="#E9EFF4",
    blue_zone_text="#506E8D",
    top_tabs=[
        TabDef("w1", "회사", "COMPANY", "회사를 소개하는 노트", "#4A494E"),
        TabDef("w2", "직무", "WORK", "일이 즐거워지는 노트", "#4A494E"),
        TabDef("w3", "고객", "CUSTOMER", "고객을 섬기는 노트", "#4A494E"),
        TabDef("w4", "성과", "PERFORMANCE", "열매가 풍성한 노트", "#4A494E"),
        TabDef("w5", "프로젝트", "PROJECT", "프로젝트 성공 노트", "#4A494E"),
        TabDef("w6", "연구개발", "R&D", "내일을 위한 노트", "#4A494E"),
        TabDef("w7", "스크랩", "SCRAP", "지혜를 모으는 노트", "#4A494E"),
        TabDef("w8", "업무일지", "MANAGEMENT", "업무가 보이는 노트", "#4A494E"),
    ],
    life_tabs=[
        TabDef("l1", "인생설계", "LIFE PLAN", "꿈이 이루어지는 노트", "#B8556B"),
        TabDef("l2", "주간계획", "WEEKLY", "시간이 늘어나는 노트", "#D06458"),
        TabDef("l3", "메모노트", "MEMO/NOTE", "메모가 기적이 되는 노트", "#D88F41"),
        TabDef("l4", "생각정리", "THINK", "생각이 변화하는 노트", "#5C99B3"),
        TabDef("l5", "지식창고", "KNOWLEDGE", "지식이 성과가 되는 노트", "#55779E"),
        TabDef("l6", "프로젝트", "PROJECT", "일상이 특별해지는 노트", "#85A04E"),
        TabDef("l7", "커뮤니티", "COMMUNITY", "함께 행복해지는 노트", "#6E658C"),
        TabDef("l8", "나의역사", "MY STORY", "나를 담은 노트", "#5B845B"),
    ],
    work_obj_label="Business Objective",
    personal_obj_label="Personal Objective",
    study_label="Study & Book",
    meeting_label="Weekly Meeting",
    monthly_sym1="주업무일정",
    monthly_sym2="조직일정",
    monthly_sym3="개인일정",
    community_pages=[
        ("phone", "전화 / 주소록"),
        ("online_id", "온라인 ID 관리"),
        ("events", "경조사 리스트"),
    ],
    manual_headline="바쁨이 아닌 ‘진짜 성과’를 만드는 3P 시간관리 완벽 가이드",
    manual_colors=[
        ("#FF00A2", "분홍 · 직접성과", "핵심 프로젝트·매출·기획·의사결정", "주간 35%+ 확보가 고성과 핵심"),
        ("#FF9000", "주황 · 간접성과", "보고·단순 회의·이메일·행정 지원", "35% 초과 시 자동화·위임 점검"),
        ("#00C853", "연두 · 개인·가정", "가족·신앙·휴식·취미·재충전", "번아웃 예방하는 삶의 에너지원"),
        ("#00B8E6", "하늘 · 자기계발", "독서·강의·어학·운동·미래 역량", "블루존에 먼저 잠가야 성장"),
        ("#9130FF", "보라 · 휴먼네트워크", "고객·파트너·멘토·커뮤니티 교제", "기회를 여는 관계 자산"),
    ],
    stickers=[
        ("종이 위에 쓰면 기적이 일어난다", "MIRACLE ON PAPER", "#B8556B"),
        ("나로부터 비롯되는 선한 영향력", "GOOD INFLUENCE", "#52759A"),
        ("공부해서 남을 주자", "LEARN & SHARE", "#55779E"),
        ("적자생존 (적는 자가 산다)", "WRITE TO SURVIVE", "#4A494E"),
        ("본 것을 깨닫고 적용하기", "본·깨·적", "#D88F41"),
        ("잘해왔고 잘하고 있고 잘할거야", "YOU GOT THIS", "#D06458"),
        ("내가 가진 매일 86,400초", "86,400 SECONDS", "#5C99B3"),
        ("열정은 지치지 않는 것!", "UNSTOPPABLE", "#D06458"),
        ("도전! 아침형 인간", "BLUE ZONE 05-09", "#D88F41"),
        ("성장의 열매", "FRUIT OF GROWTH", "#85A04E"),
        ("중요한 것을 먼저 하기!", "Q2 PRIORITY", "#B8556B"),
        ("작은 성공부터 시작하기!", "SMALL WINS", "#5B845B"),
        ("작은 것에 감사하기!", "DAILY GRATITUDE", "#6E658C"),
        ("당신은 삶의 저자입니다", "AUTHOR OF LIFE", "#4A494E"),
        ("글씨 · 말씨 · 솜씨", "DAILY SEED", "#85A04E"),
        ("B&B (Binder & Book)", "BINDER & BOOK", "#55779E"),
        ("바인더는 좋겠다 내가 주인이라", "MY 3P BINDER", "#D88F41"),
        ("오늘의 실행이 내일의 성과", "EXECUTION", "#2E4A6F"),
    ],
)

HIGHSCHOOL_EDITION = EditionSpec(
    id="highschool",
    name_ko="고등학생용 디지털 3P 스터디 바인더",
    short_name="고등학생용",
    default_week_start="mon",
    default_owner="",
    default_org="PETITE BLOSSOM 3P",
    cover_bg="#9B566C",
    cover_accent="#F7D8DF",
    cover_pattern_color="#BA7A8F",
    cover_title_line1="PETITE BLOSSOM",
    cover_title_line2="3P STUDY BINDER",
    cover_tagline="내신 · 수능 · 꿈을 우아하고 단단하게 완성하는 고등학생 스터디 바인더",
    menu_bg="#FBF4F6",
    menu_work_accent="#B8627C",
    menu_life_accent="#C96B6B",
    yearly_bg="#FDF2F5",
    yearly_accent="#9B566C",
    blue_zone_fill="#FBECEF",
    blue_zone_text="#9E5269",
    top_tabs=[
        TabDef("w1", "국어·문학", "KOREAN", "지문이 선명해지는 국어 노트", "#9B566C"),
        TabDef("w2", "영어·독해", "ENGLISH", "어휘와 구문이 쌓이는 영어 노트", "#9B566C"),
        TabDef("w3", "수학·풀이", "MATH", "풀이 논리가 단단해지는 수학 노트", "#9B566C"),
        TabDef("w4", "탐구·한국사", "INQUIRY", "개념이 연결되는 탐구 노트", "#9B566C"),
        TabDef("w5", "모의·수능", "MOCK EXAM", "실전 감각을 키우는 모의고사 노트", "#9B566C"),
        TabDef("w6", "수행·세특", "ACTIVITY", "나만의 학생부를 빛내는 세특 노트", "#9B566C"),
        TabDef("w7", "독서·진로", "READING", "깊은 생각을 담는 독서·진로 노트", "#9B566C"),
        TabDef("w8", "오답·암기", "WRONG NOTE", "약점을 점수로 바꾸는 오답 노트", "#9B566C"),
    ],
    life_tabs=[
        TabDef("l1", "비전·목표", "DREAM GOAL", "목표 대학과 꿈을 그리는 노트", "#C25D7B"),
        TabDef("l2", "주간플랜", "WEEKLY", "순공 시간과 성적이 오르는 노트", "#DC7068"),
        TabDef("l3", "오답·노트", "STUDY NOTE", "개념과 오답을 정리하는 노트", "#DF974F"),
        TabDef("l4", "생각·감사", "MIND CARE", "마음을 돌보고 감사하는 노트", "#65A1B8"),
        TabDef("l5", "독서·어휘", "VOCA BOOK", "단어와 인문 독서가 쌓이는 노트", "#6482A8"),
        TabDef("l6", "프로젝트", "EXAM PLAN", "내신·수능 D-day 프로젝트 노트", "#8AA658"),
        TabDef("l7", "스터디", "STUDY GROUP", "성적표와 스터디를 관리하는 노트", "#82729C"),
        TabDef("l8", "나의기록", "MY RECORD", "빛나는 고교 시절 나의 기록", "#669168"),
    ],
    work_obj_label="Study Goal (교과 목표)",
    personal_obj_label="Habit & Mind (습관·멘탈)",
    study_label="Voca & Book",
    meeting_label="Exam & D-day Check",
    monthly_sym1="시험·모의고사",
    monthly_sym2="수행·학교행사",
    monthly_sym3="휴식·개인",
    community_pages=[
        ("grades", "모의고사 · 내신 성적표"),
        ("phone", "선생님 · 스터디 연락처"),
        ("online_id", "인강 · 학습 계정 관리"),
    ],
    manual_headline="성적과 자존감을 함께 키우는 고등학생 3P 스터디플래너 가이드",
    manual_colors=[
        ("#FF00A2", "분홍 · 핵심 과목", "국·영·수 본수업, 인강, 기출·문제풀이", "순공 핵심! 주간 45%+ 목표"),
        ("#FF9000", "주황 · 수행·숙제", "수행평가, 과제, 세특 보고서, 동아리", "마감 D-3 선제 완료 원칙"),
        ("#00C853", "연두 · 수면·힐링", "충분한 수면, 가족 식사, 산책, 주간 쉼", "지치지 않는 수험 체력 관리"),
        ("#00B8E6", "하늘 · 약점·오답", "오답노트 복습, 영단어 암기, 독서·진로", "성적 수직 상승의 비밀 구간"),
        ("#9130FF", "보라 · 스터디·멘토", "선생님 질문, 친구 스터디, 진로 상담", "함께 성장하는 긍정 에너지"),
    ],
    stickers=[
        ("오늘의 10분이 합격의 차이", "10 MIN MAGIC", "#C25D7B"),
        ("너는 이미 충분히 빛나고 있어", "YOU SHINE", "#DC7068"),
        ("순공 올클리어 달성!", "ALL CLEAR!", "#8AA658"),
        ("오답이 곧 만점의 지도", "WRONG TO RIGHT", "#6482A8"),
        ("할 수 있다! 목표 대학 합격", "DREAM COME TRUE", "#9B566C"),
        ("영단어 50개 매일 루틴", "DAILY VOCA", "#DF974F"),
        ("비교는 어제의 나와만", "ONLY YESTERDAY ME", "#65A1B8"),
        ("아침 30분 자투리 기적", "MORNING MIRACLE", "#DC7068"),
        ("수행평가 미리 끝내기!", "NO CRAMMING", "#82729C"),
        ("집중 50분 + 휴식 10분", "POMODORO", "#669168"),
        ("개념 먼저, 문제 나중", "CONCEPT FIRST", "#6482A8"),
        ("잠도 실력! 꿀잠 사수", "GOOD SLEEP", "#65A1B8"),
        ("틀려도 괜찮아, 지금 알았잖아", "GOOD CATCH!", "#C25D7B"),
        ("꾸준함이 천재를 이긴다", "CONSISTENCY", "#9B566C"),
        ("오늘의 작은 감사 3가지", "3 GRATITUDE", "#DF974F"),
        ("D-day 카운트다운 집중", "FOCUS ON D-DAY", "#DC7068"),
        ("나의 세특 스토리 완성", "MY STORY", "#82729C"),
        ("꽃길만 걷는 나의 10대", "PETITE BLOSSOM", "#C25D7B"),
    ],
)

UNIVERSITY_EDITION = EditionSpec(
    id="university",
    name_ko="대학생용 디지털 3P 캠퍼스 바인더",
    short_name="대학생용",
    default_week_start="mon",
    default_owner="",
    default_org="LUMIÈRE CAMPUS 3P",
    cover_bg="#5E4A75",
    cover_accent="#EBD9C3",
    cover_pattern_color="#806B9A",
    cover_title_line1="LUMIÈRE CAMPUS",
    cover_title_line2="3P PLANNER",
    cover_tagline="학점 · 대외활동 · 커리어 · 힐링을 우아하게 설계하는 대학생 바인더",
    menu_bg="#F6F3FA",
    menu_work_accent="#7A5FA0",
    menu_life_accent="#B8627C",
    yearly_bg="#F2EFF8",
    yearly_accent="#5E4A75",
    blue_zone_fill="#F1ECF8",
    blue_zone_text="#624C80",
    top_tabs=[
        TabDef("w1", "전공수업", "MAJOR", "전공 깊이를 더하는 노트", "#5E4A75"),
        TabDef("w2", "교양·과제", "LIBERAL ARTS", "시야를 넓히는 교양·레포트 노트", "#5E4A75"),
        TabDef("w3", "팀플·발표", "TEAM PROJECT", "협업과 발표가 빛나는 노트", "#5E4A75"),
        TabDef("w4", "시험·학점", "EXAM & GPA", "A+ 전략을 세우는 시험 노트", "#5E4A75"),
        TabDef("w5", "자격·어학", "CERT & LANG", "토익·자격증을 완성하는 노트", "#5E4A75"),
        TabDef("w6", "대외·동아리", "CAMPUS LIFE", "열정과 경험을 쌓는 활동 노트", "#5E4A75"),
        TabDef("w7", "취업·포트", "CAREER", "인턴·포트폴리오를 설계하는 노트", "#5E4A75"),
        TabDef("w8", "강의노트", "LECTURE LOG", "강의 핵심이 정리되는 노트", "#5E4A75"),
    ],
    life_tabs=[
        TabDef("l1", "비전·진로", "VISION", "나의 커리어와 꿈을 그리는 노트", "#B8556B"),
        TabDef("l2", "주간플랜", "WEEKLY", "캠퍼스 시간을 디자인하는 노트", "#D06458"),
        TabDef("l3", "강의메모", "LECTURE NOTE", "강의와 아이디어가 살아나는 노트", "#D88F41"),
        TabDef("l4", "생각·감사", "JOURNAL", "사유와 감사를 담는 감성 노트", "#5C99B3"),
        TabDef("l5", "독서·서재", "LIBRARY", "인문·전공 독서가 쌓이는 노트", "#55779E"),
        TabDef("l6", "프로젝트", "PROJECT", "공모전·졸업작품 로드맵 노트", "#85A04E"),
        TabDef("l7", "캠퍼스", "CAMPUS", "학점(GPA)·인맥·포털 관리 노트", "#7A5FA0"),
        TabDef("l8", "나의이력", "PORTFOLIO", "나만의 이력과 추억을 담은 노트", "#5B845B"),
    ],
    work_obj_label="Academic & Career (학업·진로)",
    personal_obj_label="Life & Wellness (일상·힐링)",
    study_label="Reading & Lang",
    meeting_label="Team & Deadline",
    monthly_sym1="시험·과제마감",
    monthly_sym2="팀플·대외활동",
    monthly_sym3="알바·힐링·개인",
    community_pages=[
        ("gpa", "학기별 학점(GPA 4.5) 계산표"),
        ("phone", "교수 · 팀원 · 동아리 연락처"),
        ("online_id", "포털 · 자격증 ID 관리"),
    ],
    manual_headline="학점 · 대외활동 · 커리어 · 힐링을 우아하게 설계하는 대학생 3P 가이드",
    manual_colors=[
        ("#FF00A2", "분홍 · 전공·학업", "전공 강의, 복습, 레포트, 시험 대비", "A+ 핵심! 주간 35%+ 확보"),
        ("#FF9000", "주황 · 팀플·알바", "팀플 회의, 동아리 운영, 아르바이트", "학업 잠식 않도록 상한선 관리"),
        ("#00C853", "연두 · 힐링·웰니스", "운동, 충분한 휴식, 취미, 여행, 재충전", "우아한 캠퍼스 라이프의 기초"),
        ("#00B8E6", "하늘 · 커리어·어학", "영어·자격증, 독서, 인턴·포트폴리오", "블루존에 투자하면 졸업이 달라짐"),
        ("#9130FF", "보라 · 캠퍼스 인맥", "교수님 면담, 학회·선후배, 멘토링", "평생 자산이 되는 관계 네트워크"),
    ],
    stickers=[
        ("이번 학기 올 A+ 가보자고!", "ALL A+ GOAL", "#7A5FA0"),
        ("빛나는 나의 스무 살의 기록", "LUMIÈRE CAMPUS", "#B8556B"),
        ("과제 마감 D-2 미리 끝내기", "EARLY SUBMIT", "#D06458"),
        ("공강 시간 100% 활용", "SMART GAP TIME", "#55779E"),
        ("오늘의 강의 당일 복습!", "SAME DAY REVIEW", "#D88F41"),
        ("팀플 에이스 모드 ON", "TEAM ACE", "#85A04E"),
        ("나만의 포트폴리오 한 줄 추가", "CAREER STEP", "#5E4A75"),
        ("토익 · 자격증 원샷 합격", "PASS AT ONCE", "#5C99B3"),
        ("운동 30분으로 맑은 에너지", "WELLNESS FIRST", "#5B845B"),
        ("공모전 · 장학금 도전!", "CHALLENGE!", "#B8556B"),
        ("카페에서 책 한 권의 여유", "CAFE READING", "#D88F41"),
        ("교수님 오피스아워 질문 완료", "ASK & GROW", "#7A5FA0"),
        ("작은 루틴이 나를 만든다", "MY ROUTINE", "#85A04E"),
        ("알바와 학업의 완벽한 균형", "SMART BALANCE", "#5C99B3"),
        ("적는 대로 이루어지는 꿈", "DREAM BIG", "#B8556B"),
        ("오늘 하루도 수고한 나에게", "WELL DONE", "#D06458"),
        ("졸업 후가 기대되는 오늘", "FUTURE READY", "#5E4A75"),
        ("우아하게, 단단하게, 나답게", "BE YOURSELF", "#6E658C"),
    ],
)

EDITIONS: Dict[str, EditionSpec] = {
    "pastoral": PASTORAL_EDITION,
    "business": BUSINESS_EDITION,
    "highschool": HIGHSCHOOL_EDITION,
    "university": UNIVERSITY_EDITION,
}

EDITION_ORDER = ["pastoral", "business", "highschool", "university"]

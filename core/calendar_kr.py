"""Dynamic Korean Calendar, Lunar Dates, Public Holidays (+Substitute Holidays) & 24 Solar Terms
Works cleanly for ANY year (1900 ~ 2050).
"""
from __future__ import annotations

import calendar
import datetime as dt
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from korean_lunar_calendar import KoreanLunarCalendar

MONTH_NAMES_EN = [
    "",
    "JANUARY",
    "FEBRUARY",
    "MARCH",
    "APRIL",
    "MAY",
    "JUNE",
    "JULY",
    "AUGUST",
    "SEPTEMBER",
    "OCTOBER",
    "NOVEMBER",
    "DECEMBER",
]

MONTH_SHORT_EN = [
    "",
    "JAN",
    "FEB",
    "MAR",
    "APR",
    "MAY",
    "JUN",
    "JUL",
    "AUG",
    "SEP",
    "OCT",
    "NOV",
    "DEC",
]

# 24 Solar Terms ordered by ecliptic longitude (0° = 춘분, 15° steps)
_SOLAR_TERMS_BY_LON = [
    (0, "춘분"),
    (15, "청명"),
    (30, "곡우"),
    (45, "입하"),
    (60, "소만"),
    (75, "망종"),
    (90, "하지"),
    (105, "소서"),
    (120, "대서"),
    (135, "입추"),
    (150, "처서"),
    (165, "백로"),
    (180, "추분"),
    (195, "한로"),
    (210, "상강"),
    (225, "입동"),
    (240, "소설"),
    (255, "대설"),
    (270, "동지"),
    (285, "소한"),
    (300, "대한"),
    (315, "입춘"),
    (330, "우수"),
    (345, "경칩"),
]


def _sun_apparent_longitude_deg(jd: float) -> float:
    """Apparent ecliptic longitude of the Sun in degrees (accurate within ~0.01°)."""
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360.0)
    c = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m)
        + (0.019993 - 0.000101 * t) * math.sin(2 * m)
        + 0.000289 * math.sin(3 * m)
    )
    return (l0 + c) % 360.0


def _date_to_jd_kst_noon(d: dt.date) -> float:
    """Julian Date at KST 12:00 (UTC 03:00)."""
    y, m, day = d.year, d.month, d.day
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    jd0 = int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day + b - 1524.5
    return jd0 + 3.0 / 24.0


def compute_solar_terms_for_year(year: int) -> Dict[dt.date, str]:
    """Computes exact KST dates of all 24 solar terms for a given Gregorian year."""
    terms: Dict[dt.date, str] = {}
    d = dt.date(year, 1, 1)
    end = dt.date(year, 12, 31)
    prev_lon = _sun_apparent_longitude_deg(_date_to_jd_kst_noon(d - dt.timedelta(days=1)) - 0.5)
    while d <= end:
        # Check KST 00:00 to KST 24:00 (UTC -9h to +15h)
        jd_end = _date_to_jd_kst_noon(d) + 0.5
        curr_lon = _sun_apparent_longitude_deg(jd_end)
        # Detect crossing of any multiple of 15°
        delta = (curr_lon - prev_lon) % 360.0
        for deg, name in _SOLAR_TERMS_BY_LON:
            dist = (deg - prev_lon) % 360.0
            if 0.0 < dist <= delta:
                terms[d] = name
                break
        prev_lon = curr_lon
        d += dt.timedelta(days=1)
    return terms


def _lunar_to_solar(lunar_year: int, lunar_month: int, lunar_day: int) -> Optional[dt.date]:
    cal = KoreanLunarCalendar()
    ok = cal.setLunarDate(lunar_year, lunar_month, lunar_day, False)
    if not ok:
        return None
    return dt.date(cal.solarYear, cal.solarMonth, cal.solarDay)


def compute_korean_holidays_for_year(year: int) -> Dict[dt.date, str]:
    """Returns official South Korean public holidays + Substitute Holidays (대체공휴일)."""
    holidays: Dict[dt.date, str] = {
        dt.date(year, 1, 1): "신정",
        dt.date(year, 3, 1): "삼일절",
        dt.date(year, 5, 5): "어린이날",
        dt.date(year, 6, 6): "현충일",
        dt.date(year, 8, 15): "광복절",
        dt.date(year, 10, 3): "개천절",
        dt.date(year, 10, 9): "한글날",
        dt.date(year, 12, 25): "성탄절",
    }

    # Lunar New Year (설날: 1/1 ± 1 day)
    seollal = _lunar_to_solar(year, 1, 1)
    seollal_days: List[dt.date] = []
    if seollal:
        for offset, label in [(-1, "설날 연휴"), (0, "설날"), (1, "설날 연휴")]:
            dd = seollal + dt.timedelta(days=offset)
            if dd.year == year:
                holidays[dd] = label
                seollal_days.append(dd)

    # Buddha's Birthday (부처님오신날: lunar 4/8)
    buddha = _lunar_to_solar(year, 4, 8)
    if buddha and buddha.year == year:
        holidays[buddha] = "부처님오신날"

    # Chuseok (추석: lunar 8/15 ± 1 day)
    chuseok = _lunar_to_solar(year, 8, 15)
    chuseok_days: List[dt.date] = []
    if chuseok:
        for offset, label in [(-1, "추석 연휴"), (0, "추석"), (1, "추석 연휴")]:
            dd = chuseok + dt.timedelta(days=offset)
            if dd.year == year:
                holidays[dd] = label
                chuseok_days.append(dd)

    def add_substitute(base_date: dt.date) -> None:
        cand = base_date + dt.timedelta(days=1)
        while cand.weekday() >= 5 or cand in holidays:
            cand += dt.timedelta(days=1)
        if cand.year == year:
            holidays[cand] = "대체공휴일"

    # Substitute holidays for Seollal & Chuseok (if any day falls on Sunday or overlaps another holiday)
    for group in (seollal_days, chuseok_days):
        if any(dd.weekday() == 6 for dd in group):
            add_substitute(max(group))

    # Substitute holidays for national/major holidays falling on Sat or Sun
    sub_targets = [
        dt.date(year, 3, 1),
        dt.date(year, 5, 5),
        dt.date(year, 8, 15),
        dt.date(year, 10, 3),
        dt.date(year, 10, 9),
        dt.date(year, 12, 25),
    ]
    if buddha and buddha.year == year:
        sub_targets.append(buddha)

    for target in sub_targets:
        if target.weekday() >= 5:  # Sat(5) or Sun(6)
            add_substitute(target)

    return holidays


def compute_lunar_markers_for_year(year: int) -> Dict[dt.date, str]:
    """Returns lunar 1st & 15th markers (e.g. '10.1', '10.15') matching the original 3P Binder."""
    markers: Dict[dt.date, str] = {}
    cal = KoreanLunarCalendar()
    d = dt.date(year, 1, 1)
    end = dt.date(year, 12, 31)
    while d <= end:
        cal.setSolarDate(d.year, d.month, d.day)
        if cal.lunarDay in (1, 15):
            prefix = "윤" if cal.isIntercalation else ""
            markers[d] = f"{prefix}{cal.lunarMonth}.{cal.lunarDay}"
        d += dt.timedelta(days=1)
    return markers


@dataclass
class DayInfo:
    date: dt.date
    holiday: Optional[str] = None
    solar_term: Optional[str] = None
    lunar_marker: Optional[str] = None

    @property
    def is_red(self) -> bool:
        return self.date.weekday() == 6 or self.holiday is not None

    @property
    def is_saturday(self) -> bool:
        return self.date.weekday() == 5 and self.holiday is None


@dataclass
class WeekSpreadSpec:
    index: int  # 0-based index
    start_date: dt.date  # First day of this week (Mon or Sun)
    left_days: List[dt.date]  # 3 days (MON-WED) or 4 days (SUN-WED)
    right_days: List[dt.date]  # 4 days (THU-SUN) or 3 days (THU-SAT)
    anchor_year: int  # Display year for header
    anchor_month: int  # Display month for header & Review Monthly link


class KoreanYearCalendarData:
    """Precomputed 3-year Korean calendar metadata (Y-1, Y, Y+1) for fast PDF rendering."""

    def __init__(self, target_year: int, week_start: str = "mon") -> None:
        self.target_year = target_year
        self.week_start = week_start  # 'mon' or 'sun'
        self.holidays: Dict[dt.date, str] = {}
        self.solar_terms: Dict[dt.date, str] = {}
        self.lunar_markers: Dict[dt.date, str] = {}

        for y in (target_year - 1, target_year, target_year + 1):
            self.holidays.update(compute_korean_holidays_for_year(y))
            self.solar_terms.update(compute_solar_terms_for_year(y))
            self.lunar_markers.update(compute_lunar_markers_for_year(y))

        # 18 months shown on Yearly Overview & Monthly Plans: Oct (Y-1) .. Mar (Y+1)
        self.months_18: List[Tuple[int, int]] = (
            [(target_year - 1, m) for m in (10, 11, 12)]
            + [(target_year, m) for m in range(1, 13)]
            + [(target_year + 1, m) for m in (1, 2, 3)]
        )
        # 15 primary months with Weekly Plans: Oct (Y-1) .. Dec (Y)
        self.months_15: List[Tuple[int, int]] = self.months_18[:15]

        # Build complete list of weekly spreads covering Oct 1 (Y-1) .. Dec 31 (Y)
        self.weeks: List[WeekSpreadSpec] = []
        self.date_to_week: Dict[dt.date, Tuple[int, str]] = {}  # date -> (week_idx, 'L'|'R')
        self.month_first_week: Dict[Tuple[int, int], int] = {}
        self._build_weeks()

    def _build_weeks(self) -> None:
        first_day = dt.date(self.target_year - 1, 10, 1)
        last_day = dt.date(self.target_year, 12, 31)

        if self.week_start == "sun":
            # Python weekday(): Mon=0..Sat=5, Sun=6 -> offset back to Sunday
            back = (first_day.weekday() + 1) % 7
            cur = first_day - dt.timedelta(days=back)
            left_count = 4  # SUN, MON, TUE, WED
        else:
            # Monday start
            cur = first_day - dt.timedelta(days=first_day.weekday())
            left_count = 3  # MON, TUE, WED

        idx = 0
        while cur <= last_day:
            days = [cur + dt.timedelta(days=i) for i in range(7)]
            left_days = days[:left_count]
            right_days = days[left_count:]

            # Anchor month = majority month of the week (4th day / Thursday)
            anchor = days[3]
            if (anchor.year, anchor.month) < (self.target_year - 1, 10):
                anchor = dt.date(self.target_year - 1, 10, 1)
            elif (anchor.year, anchor.month) > (self.target_year, 12):
                anchor = dt.date(self.target_year, 12, 1)

            spec = WeekSpreadSpec(
                index=idx,
                start_date=cur,
                left_days=left_days,
                right_days=right_days,
                anchor_year=anchor.year,
                anchor_month=anchor.month,
            )
            self.weeks.append(spec)
            for d in left_days:
                self.date_to_week[d] = (idx, "L")
            for d in right_days:
                self.date_to_week[d] = (idx, "R")

            # Record first week overlapping each (year, month)
            for d in days:
                key = (d.year, d.month)
                if key not in self.month_first_week and key in self.months_15:
                    self.month_first_week[key] = idx

            cur += dt.timedelta(days=7)
            idx += 1

    def day_info(self, d: dt.date) -> DayInfo:
        return DayInfo(
            date=d,
            holiday=self.holidays.get(d),
            solar_term=self.solar_terms.get(d),
            lunar_marker=self.lunar_markers.get(d),
        )

    def month_grid_sunday_first(self, year: int, month: int) -> List[List[Optional[dt.date]]]:
        """Returns Sunday-first weeks for a month (5 or 6 rows × 7 cols)."""
        cal = calendar.Calendar(firstweekday=6)  # Sunday first (matches original 3P Monthly!)
        raw_weeks = cal.monthdatescalendar(year, month)
        grid: List[List[Optional[dt.date]]] = []
        for wk in raw_weeks:
            grid.append([d if d.month == month else None for d in wk])
        return grid

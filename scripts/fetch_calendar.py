#!/usr/bin/env python3
"""한국천문연구원 특일 정보 API로 한 해의 공휴일·기념일·24절기·잡절을 받아 src/calendar/<연도>.json으로 저장한다.

사용: DATA_GO_KR_KEY=<일반 인증키(Decoding)> python3 scripts/fetch_calendar.py 2027 [2028 ...]
키는 GitHub Secrets에만 두고, 이 스크립트는 Actions(fetch-calendar.yml)에서 실행한다.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService/"
OPERATIONS = {
    "holiday": "getRestDeInfo",          # 공휴일 (isHoliday=Y)
    "anniversary": "getAnniversaryInfo", # 기념일
    "solar_term": "get24DivisionsInfo",  # 24절기
    "sundry": "getSundryDayInfo",        # 잡절 (복날, 한식 등)
}
# 우리 문구·시즌팩 occasion id와 잇는 표. 천문연 dateName 기준.
OCCASION_BY_NAME = {
    "1월1일": "new_year",
    "설날": "seollal",
    "추석": "chuseok",
    "어버이날": "parents_day",
    "스승의날": "teachers_day",
    "기독탄신일": "christmas",
    "정월대보름": "daeboreum",
    "초복": "boknal",
    "중복": "boknal",
    "말복": "boknal",
    "어린이날": "childrens_day",
    "동지": "dongji",
    "입춘": "ipchun",
}


def call(op: str, key: str, year: int, month: int) -> list[dict]:
    q = urllib.parse.urlencode({
        "serviceKey": key, "solYear": year, "solMonth": f"{month:02d}",
        "numOfRows": 100, "_type": "json",
    })
    url = f"{BASE}{op}?{q}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                body = json.loads(r.read().decode("utf-8"))
            break
        except Exception as e:  # 네트워크 일시 오류는 재시도
            if attempt == 2:
                raise RuntimeError(f"{op} {year}-{month:02d} 실패: {e}") from e
            time.sleep(2 * (attempt + 1))
    header = body["response"]["header"]
    if header.get("resultCode") != "00":
        raise RuntimeError(f"{op} {year}-{month:02d}: {header}")
    items = (body["response"]["body"].get("items") or {}).get("item") or []
    return items if isinstance(items, list) else [items]


# 천문연은 설·추석 연휴 사흘에 모두 같은 이름("설날"·"추석")을 준다. 앱은 occasion이 붙은 날을 명절 당일로 보고
# D-day와 알림을 계산하므로, 가운데 날(본날)에만 occasion을 남긴다. 앞뒤 날도 쉬는 날(isHoliday)로는 그대로 둔다.
THREE_DAY_HOLIDAYS = ("seollal", "chuseok")


def keep_main_day(days: list[dict]) -> None:
    for occasion in THREE_DAY_HOLIDAYS:
        run = sorted((d for d in days if d["occasion"] == occasion), key=lambda d: d["date"])
        if len(run) != 3:
            raise RuntimeError(f"{occasion}: 연휴가 사흘이 아님 {[d['date'] for d in run]}. 응답을 확인하세요.")
        run[0]["occasion"] = run[2]["occasion"] = None


def fetch_year(key: str, year: int) -> dict:
    days: dict[tuple[str, str], dict] = {}
    for kind, op in OPERATIONS.items():
        for month in range(1, 13):
            for it in call(op, key, year, month):
                loc = str(it["locdate"])
                date = f"{loc[:4]}-{loc[4:6]}-{loc[6:]}"
                name = str(it["dateName"]).strip()
                k = (date, name)
                entry = days.setdefault(k, {
                    "date": date, "name": name, "kind": kind, "isHoliday": False,
                    "occasion": OCCASION_BY_NAME.get(name),
                })
                if it.get("isHoliday") == "Y":
                    entry["isHoliday"] = True
            time.sleep(0.1)
    ordered = sorted(days.values(), key=lambda d: (d["date"], d["name"]))
    keep_main_day(ordered)
    return {"year": year, "source": "한국천문연구원 특일 정보 (공공데이터포털)", "days": ordered}


def main() -> int:
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if "%" in key:
        key = urllib.parse.unquote(key)
    if not key:
        print("DATA_GO_KR_KEY 환경변수가 없습니다 (GitHub Secrets).", file=sys.stderr)
        return 2
    years = [int(y) for y in sys.argv[1:]]
    if not years:
        print(__doc__)
        return 2
    out = Path("src/calendar")
    out.mkdir(parents=True, exist_ok=True)
    for y in years:
        data = fetch_year(key, y)
        if not any(d["occasion"] == "seollal" for d in data["days"]):
            raise RuntimeError(f"{y}: 설날이 없음. 응답을 확인하세요.")
        (out / f"{y}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{y}: {len(data['days'])}일 저장")
    return 0


if __name__ == "__main__":
    sys.exit(main())

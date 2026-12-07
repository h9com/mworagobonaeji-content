"""배경 제작 목록(shot list)을 만든다. 원본은 디자인방 최종 목록 design/final-image-list.csv (src/images/ 에 복사).

출력: src/images/shotlist.yaml (메타 원본), src/images/shotlist.csv (엑셀용, UTF-8 BOM)
메타 필드는 개발방 build.py(images.yaml)와 같은 이름: textArea · textColor · shadow · sub · theme · style · holiday
- style: jeongmul(담백 정물) · drawn(손그림) · flower(꽃) · hanji(한지·전통, 명절 전용)
  이미지 없는 큰 글씨 카드(style=plain, 9색)는 앱이 그리므로 이 목록에 없음
- holiday: seol · chuseok (명절 배경만, 나머지는 필드 없음)
- 생성 비율 3:4, 앱이 가운데를 4:5로 잘라 씀
"""
import csv, pathlib, re, yaml
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "images"
STYLES = {"jeongmul", "drawn", "flower", "hanji"}
HOLIDAYS = {"seol", "chuseok"}
# today-<키>-... 파일의 태그 (오늘의 카드 기본 문구 고르기용)
KEY_TAGS = {"mon": ["monday"], "tue": ["tuesday"], "wed": ["wednesday"], "thu": ["thursday"], "fri": ["friday"],
            "sat": ["saturday", "weekend"], "sun": ["sunday", "weekend"], "spring": ["spring"], "summer": ["summer", "hot"],
            "autumn": ["autumn"], "winter": ["winter", "cold"], "rain": ["rain"]}
USE_TAGS = {"봄": "spring", "여름": "summer", "장마": "rain", "가을": "autumn", "겨울": "winter",
            "축하": "celebrate", "생신": "birthday", "국화": "chuseok", "홍매화": "seollal"}

# 완성본을 보고 고친 값. 디자인방 CSV를 다시 가져와도 유지된다.
OVERRIDES = {
    "chuseok-hanji-songpyeon-01": {"textColor": "#FFFFFF"},  # 아래 글자 자리가 짙은 갈색 (2026-12-07 PM)
}

def tags_for(file, style, holiday, use):
    if holiday: return ["seollal" if holiday == "seol" else "chuseok"]
    m = re.match(r"today-([a-z]+)-", file)
    if style == "jeongmul" and m and m.group(1) in KEY_TAGS:
        extra = ["snow"] if "frost" in file else []
        return ["morning"] + KEY_TAGS[m.group(1)] + extra
    if style == "flower":
        return sorted({USE_TAGS[u] for u in re.split(r"[·\s]+", use) if u in USE_TAGS}) or ["any"]
    return ["any"]

def main():
    rows, errors = [], []
    with open(OUT / "final-image-list.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            file = r["파일명"].removesuffix(".png")
            style, holiday = r["style"], r["holiday"] or None
            if style not in STYLES: errors.append(f"{file}: style {style}")
            if holiday and holiday not in HOLIDAYS: errors.append(f"{file}: holiday {holiday}")
            if r["글자자리"] not in ("top", "bottom"): errors.append(f"{file}: 글자자리 {r['글자자리']}")
            color = OVERRIDES.get(file, {}).get("textColor", r["글자색"]).upper()
            if color not in ("#1C1C1E", "#FFFFFF"): errors.append(f"{file}: 글자색 {color}")
            row = {"file": file, "group": int(r["순서"]), "status": r["상태"], "theme": "warm", "style": style,
                   "textArea": r["글자자리"], "textColor": color, "shadow": color == "#FFFFFF",
                   "sub": tags_for(file, style, holiday, r["쓰임"]), "use": r["쓰임"], "prompt": r["프롬프트"]}
            if holiday: row["holiday"] = holiday
            rows.append(row)
    if len({r["file"] for r in rows}) != len(rows): errors.append("파일명 중복")
    if errors:
        raise SystemExit("오류:\n" + "\n".join(errors))
    # 개발방 빌드(scripts/build.py)가 읽는 src/images.yaml: 실제 파일이 올라온 장만 넣는다
    have = {p.stem: p.name for p in OUT.glob("*.png")}
    meta = []
    for r in rows:
        if r["file"] not in have: continue
        m = {"id": r["file"], "file": have[r["file"]], "theme": r["theme"], "style": r["style"],
             "textArea": r["textArea"], "textColor": r["textColor"], "shadow": r["shadow"], "sub": r["sub"]}
        if r.get("holiday"): m["holiday"] = r["holiday"]
        meta.append(m)
    extra = sorted(set(have) - {r["file"] for r in rows} - {"sample-daily-01"})
    if extra: print("목록에 없는 PNG (메타에서 빠짐):", ", ".join(extra))
    missing = [r["file"] for r in rows if r["file"] not in have]
    if not meta:
        print("images.yaml: 올라온 PNG가 없어 쓰지 않음"); 
    else: (ROOT / "src" / "images.yaml").write_text(
        "# 자동 생성: scripts/make_shotlist.py. 손으로 고치지 말고 final-image-list.csv·OVERRIDES를 고친 뒤 다시 실행.\n"
        "# 필드: 기술 설계 v1 + theme·style·holiday (개발방 build.py 기준)\n" +
        yaml.safe_dump({"images": meta}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    print(f"images.yaml: 파일 있는 {len(meta)}장 / 아직 없는 {len(missing)}장")
    (OUT / "shotlist.yaml").write_text("# 자동 생성: scripts/make_shotlist.py (원본 final-image-list.csv)\n" +
        yaml.safe_dump({"shots": rows}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    with open(OUT / "shotlist.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["순서", "파일명", "상태", "계열(style)", "명절(holiday)", "글자자리", "글자색", "태그(sub)", "쓰임", "프롬프트"])
        for r in rows:
            w.writerow([r["group"], r["file"] + ".png", r["status"], r["style"], r.get("holiday", ""), r["textArea"],
                        r["textColor"], " ".join(r["sub"]), r["use"], r["prompt"]])
    print(len(rows), Counter(r["style"] for r in rows), Counter(r.get("holiday") for r in rows), Counter(r["status"] for r in rows))

if __name__ == "__main__":
    main()

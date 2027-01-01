"""배경 제작 목록(shot list)을 만든다. 원본은 디자인방 목록 두 개 (src/images/ 에 복사):
  design/final-image-list.csv (60장) + design/winter-season/winter-season-images.csv (성탄·연말·신정·동지 12장)

임시 이미지: 아직 안 올라온 장은 src/images/<파일명>.png 자리에 글자 없는 단색 임시 배경을 만들어 둔다.
  완성본을 같은 파일명으로 덮어 올리면 그대로 교체된다(다시 실행할 필요 없음).
  임시본의 해시는 src/images/_placeholders.yaml 에 적어 두고, 실행할 때 완성본/임시본을 구분해 알려 준다.

출력: src/images/shotlist.yaml (메타 원본), src/images/shotlist.csv (엑셀용, UTF-8 BOM)
메타 필드는 개발방 build.py(images.yaml)와 같은 이름: textArea · textColor · shadow · sub · theme · style · holiday
- style: jeongmul(담백 정물) · drawn(손그림) · flower(꽃) · hanji(한지·전통, 명절 전용)
  이미지 없는 큰 글씨 카드(style=plain, 9색)는 앱이 그리므로 이 목록에 없음
- holiday: seol · chuseok (명절 배경만, 나머지는 필드 없음)
- 생성 비율 3:4, 앱이 가운데를 4:5로 잘라 씀
"""
import csv, hashlib, pathlib, re, yaml
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "images"
STYLES = {"jeongmul", "drawn", "flower", "hanji"}
HOLIDAYS = {"seol", "chuseok", "xmas", "yearend", "newyear", "dongji"}
LISTS = ["final-image-list.csv", "winter-season-images.csv", "occasion-images.csv", "seol-sheep-2027-images.csv"]
HOLIDAY_TAGS = {"seol": "seollal", "chuseok": "chuseok", "xmas": "christmas", "yearend": "year_end", "newyear": "new_year", "dongji": "dongji"}
# today-<키>-... 파일의 태그 (오늘의 카드 기본 문구 고르기용)
KEY_TAGS = {"mon": ["monday"], "tue": ["tuesday"], "wed": ["wednesday"], "thu": ["thursday"], "fri": ["friday"],
            "sat": ["saturday", "weekend"], "sun": ["sunday", "weekend"], "spring": ["spring"], "summer": ["summer", "hot"],
            "autumn": ["autumn"], "winter": ["winter", "cold"], "rain": ["rain"]}
USE_TAGS = {"봄": "spring", "여름": "summer", "장마": "rain", "가을": "autumn", "겨울": "winter",
            "축하": "celebrate", "생신": "birthday", "국화": "chuseok", "홍매화": "seollal"}

# 그림에 보이는 것 태그(2026-12-08 개발방 요청): 날(_occasions.yaml)의 imageSub와 같은 낱말로 정확히 맞춘다.
# 파일 이름 조각 → 태그. 날 쪽 imageSub는 여기와 HOLIDAY_TAGS·KEY_TAGS·USE_TAGS에 있는 낱말만 쓴다(build_phrases.py가 검사).
OBJECT_TAGS = {
    "coffee": ["coffee"], "twocups": ["coffee"], "teapot": ["tea"], "greentea": ["tea"], "icedtea": ["tea"],
    "yujacha": ["tea"], "teacup": ["tea"], "kettle": ["tea"], "teasnow": ["tea", "snow"], "cocoa": ["tea"],
    "mandarin": ["fruit"], "mandarins": ["fruit"], "apple": ["fruit"], "apples": ["fruit"], "grapes": ["fruit"],
    "strawberries": ["fruit", "celebrate"], "lemontree": ["fruit", "plant"], "watermelon": ["fruit"],
    "persimmon": ["fruit", "persimmon"], "persimmonbranch": ["fruit", "persimmon"], "fruits": ["fruit"], "pears": ["fruit"],
    "tulip": ["flower", "thanks"], "sunflower": ["flower", "celebrate"], "daisies": ["flower", "celebrate"],
    "cherry": ["flower"], "forsythia": ["flower"], "camellia": ["flower"], "magnolia": ["flower", "thanks"],
    "peony": ["flower", "thanks"], "hydrangea": ["flower", "thanks"], "cosmos": ["flower"], "mum": ["flower"], "plum": ["flower"],
    "plant": ["plant"], "pinevase": ["plant", "snow"], "pine": ["plant"], "tree": ["plant"],
    "cookie": ["sweets"], "yakgwa": ["sweets"], "plumgift": ["gift", "thanks"], "gift": ["gift", "thanks"],
    "bokjumeoni": ["lucky_pouch"], "tteokguk": ["tteokguk"], "songpyeon": ["songpyeon"],
    "moonwindow": ["full_moon"], "lantern": ["full_moon"], "candle": ["candle"], "dawn": ["sunrise"],
    "snowmaru": ["snow", "fruit"], "patjuk": ["patjuk"],
    # 날 전용 배경(occasion-images.csv, 2026-12-08)
    "carnation": ["carnation", "flower", "thanks"], "cake": ["cake", "birthday", "celebrate"],
    "ricecake": ["cake", "birthday", "celebrate"], "bouquet": ["bouquet", "flower", "celebrate"],
    "letter": ["letter", "thanks"], "window": ["comfort", "tea"], "sprout": ["sprout", "sunrise", "plant"],
    "twocoffee": ["welcome", "coffee", "flower"], "home": ["home"],
    # 2027 양띠·설날 배경(seol-sheep-2027-images.csv, 2027-01-01). 양 그림은 아래 object_tags에서 sheep 태그를 붙인다.
    "yugitteokguk": ["tteokguk"], "claytteokguk": ["tteokguk"], "twopouches": ["lucky_pouch"], "claypouch": ["lucky_pouch"],
    "redbojagi": ["gift"], "sunrise": ["sunrise"], "flatsunrise": ["sunrise"], "sunrisesea": ["sunrise"],
    "papermoon": ["full_moon"], "nighthanok": ["full_moon", "snow"], "moonplum": ["full_moon", "snow"], "hanokroof": ["snow"],
    "tangerine": ["fruit"], "retrotangerine": ["fruit"], "tangerinebasket": ["fruit"], "yugifruit": ["fruit"],
    "minhwapeony": ["flower"], "inkplum": ["flower"], "goldplum": ["flower"],
}

def object_tags(file):
    parts = file.removesuffix("-01").split("-")[2:]
    if file.startswith("home-"): parts = parts + ["home"]  # <묶음>-<계열|요일>-<소재...>
    out = ["sheep"] if file.startswith(("sheep-", "redsheep-")) else []  # 2027 양띠 해 한정 배경
    for p in parts:
        for tag in OBJECT_TAGS.get(p, []):
            if tag not in out: out.append(tag)
    return out

def default_text(file, use, sub, texts, used):
    """오늘의 카드(today-*) 기본 문구: 목록에 적힌 문구가 있으면 그것, 없으면 태그가 겹치는 daily/texts.yaml 문구."""
    if not file.startswith("today-"): return None
    head = use.split(" · ")[0]
    if " / " in head: return head.replace(" / ", "\n")
    for tag in [s for s in sub if s in texts] + ["morning"]:
        pool = list(texts[tag].values())
        used[tag] = used.get(tag, -1) + 1  # 같은 태그끼리 돌아가며 써서 겹치지 않게
        return pool[used[tag] % len(pool)]

# 완성본을 보고 고친 값. 디자인방 CSV를 다시 가져와도 유지된다.
OVERRIDES = {
    "chuseok-hanji-songpyeon-01": {"textColor": "#FFFFFF"},  # 아래 글자 자리가 짙은 갈색 (2026-12-07 PM)
    "seol-hanji-tteokguk-01": {"textColor": "#FFFFFF"},  # 아래 글자 자리가 짙은 마루 (2026-12-08)
    "thanks-hanji-letter-01": {"textColor": "#FFFFFF"},  # 아래 글자 자리가 짙은 책상 (2026-12-08)
}

# 임시 배경: 3:4(1080×1440) 세로 그라데이션, 글자·무늬 없음. 계열·명절마다 색을 조금 달리하고,
# 흰 글씨 자리(#FFFFFF)는 어두운 색으로 해서 글자가 읽히게 한다.
TINTS = {"jeongmul": (233, 225, 214), "drawn": (238, 232, 220), "flower": (241, 230, 228), "hanji": (232, 223, 203),
         "seol": (240, 226, 214), "chuseok": (234, 223, 201), "xmas": (226, 232, 224), "yearend": (229, 227, 236),
         "newyear": (241, 228, 222), "dongji": (237, 226, 220)}
DARK = (92, 78, 66)

def placeholder_png(r):
    from io import BytesIO
    from PIL import Image
    base = DARK if r["textColor"] == "#FFFFFF" else TINTS.get(r.get("holiday") or r["style"], TINTS["jeongmul"])
    w, h = 1080, 1440
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        k = 0.06 * (y / h - 0.5)  # 위는 살짝 밝게, 아래는 살짝 어둡게
        c = tuple(max(0, min(255, round(v * (1 - k)))) for v in base)
        for x in range(w): px[x, y] = c
    buf = BytesIO(); im.save(buf, "PNG", optimize=True)
    return buf.getvalue()

SEASON_OF_HOLIDAY = {"seol": "seollal", "chuseok": "chuseok", "xmas": "christmas", "yearend": "year_end",
                     "newyear": "new_year", "dongji": "winter"}
SEASONS = ("spring", "summer", "autumn", "winter")

def season_for(r):
    if r.get("holiday"): return SEASON_OF_HOLIDAY[r["holiday"]]
    hit = [t for t in SEASONS if t in r["sub"]]
    return hit[0] if len(hit) == 1 else None

def load_mix(files, errors):
    """mix-tags.yaml → {id: (mood, comfort)}. 72장 모두 mood가 하나씩 있어야 한다."""
    t = yaml.safe_load((OUT / "mix-tags.yaml").read_text(encoding="utf-8"))
    mood = {}
    for m in ("bright", "calm", "formal"):
        for f in t[m]:
            if f in mood: errors.append(f"mix-tags: {f} mood 중복")
            mood[f] = m
    for f in sorted(set(files) - set(mood)): errors.append(f"mix-tags: {f} mood 없음")
    for f in sorted(set(mood) - set(files)): errors.append(f"mix-tags: 목록에 없는 {f}")
    cond = set(t.get("comfort") or [])
    for f in cond:
        if mood.get(f) != "calm": errors.append(f"mix-tags: 위로용 {f}는 calm이어야 함")
    return mood, cond

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def tags_for(file, style, holiday, use):
    if holiday: return [HOLIDAY_TAGS[holiday]]
    m = re.match(r"today-([a-z]+)-", file)
    if style == "jeongmul" and m and m.group(1) in KEY_TAGS:
        extra = ["snow"] if "frost" in file else []
        return ["morning"] + KEY_TAGS[m.group(1)] + extra
    if style == "flower":
        return sorted({USE_TAGS[u] for u in re.split(r"[·\s]+", use) if u in USE_TAGS}) or ["any"]
    return ["any"]

def main():
    rows, errors = [], []
    for name in LISTS:
      with open(OUT / name, encoding="utf-8-sig") as f:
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
    # 추천 순서: 계열(style) 안에서 1부터. 기본은 완성본 먼저, 그다음 목록 순.
    # 매달 사용 통계로 고칠 때는 src/images/_order.yaml의 boost 목록만 고친다.
    od = yaml.safe_load((OUT / "_order.yaml").read_text(encoding="utf-8")) if (OUT / "_order.yaml").exists() else {}
    boost = {f: i for i, f in enumerate((od or {}).get("boost") or [])}
    for f in boost:
        if f not in {r["file"] for r in rows}: errors.append(f"_order.yaml: 목록에 없는 {f}")
    by_style = {}
    for i, r in enumerate(rows): by_style.setdefault(r["style"], []).append((i, r))
    for g in by_style.values():
        g.sort(key=lambda ir: (boost.get(ir[1]["file"], len(boost)), not ir[1]["status"].startswith("완성"), ir[0]))
        for rank, (_, r) in enumerate(g, 1): r["order"] = rank
    mood, cond = load_mix([r["file"] for r in rows], errors)
    texts = yaml.safe_load((ROOT / "src" / "daily" / "texts.yaml").read_text(encoding="utf-8"))["texts"]
    used = {}
    for r in rows:
        r["mood"] = mood.get(r["file"]); r["season"] = season_for(r); r["comfort"] = r["file"] in cond
        r["sub"] = r["sub"] + [t for t in object_tags(r["file"]) if t not in r["sub"]]
        if r["comfort"] and "comfort" not in r["sub"]: r["sub"].append("comfort")
        dt = default_text(r["file"], r["use"], r["sub"], texts, used)
        if dt: r["defaultText"] = dt
        if r["comfort"] and r["season"]: errors.append(f"{r['file']}: 위로용은 계절·명절이 없어야 함")
    if errors:
        raise SystemExit("오류:\n" + "\n".join(errors))
    # 개발방 빌드(scripts/build.py)가 읽는 src/images.yaml: 목록의 모든 장. 파일이 없으면 임시 배경을 만들어 채운다.
    ph_path = OUT / "_placeholders.yaml"
    ph = (yaml.safe_load(ph_path.read_text(encoding="utf-8")) or {}) if ph_path.exists() else {}
    done, temp = [], []
    meta = []
    for r in rows:
        png = OUT / f"{r['file']}.png"
        if (OUT / f"{r['file']}.jpg").exists(): png = OUT / f"{r['file']}.jpg"  # 생성 원본이 JPG인 장은 그대로 둔다
        if not png.exists():
            png.write_bytes(placeholder_png(r))
            ph[r["file"]] = sha256(png)
        is_temp = ph.get(r["file"]) == sha256(png)
        if not is_temp: ph.pop(r["file"], None)
        (temp if is_temp else done).append(r["file"])
        m = {"id": r["file"], "file": png.name, "theme": r["theme"], "style": r["style"],
             "textArea": r["textArea"], "textColor": r["textColor"], "shadow": r["shadow"], "sub": r["sub"],
             "mood": r["mood"], "season": r["season"], "comfort": r["comfort"], "order": r["order"]}
        if r.get("holiday"): m["holiday"] = r["holiday"]
        if r.get("defaultText"): m["defaultText"] = r["defaultText"]
        if is_temp: m["placeholder"] = True
        meta.append(m)
    ph_path.write_text("# 자동 생성: 임시 배경의 sha256. 같은 파일명으로 완성본을 올리면 해시가 달라져 완성본으로 인식.\n" +
        yaml.safe_dump(dict(sorted(ph.items())), sort_keys=False), encoding="utf-8")
    known = {r["file"] for r in rows} | {"sample-daily-01"}
    extra = sorted(p.stem for p in OUT.glob("*.png") if p.stem not in known)
    if extra: print("목록에 없는 PNG (메타에서 빠짐):", ", ".join(extra))
    (ROOT / "src" / "images.yaml").write_text(
        "# 자동 생성: scripts/make_shotlist.py. 손으로 고치지 말고 디자인방 목록 CSV·OVERRIDES를 고친 뒤 다시 실행.\n"
        "# 필드: 기술 설계 v1 + theme·style·holiday. placeholder: true = 아직 임시 배경 (완성본을 같은 이름으로 올리면 교체)\n" +
        yaml.safe_dump({"images": meta}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    print(f"images.yaml: {len(meta)}장 (완성 {len(done)}장 / 임시 {len(temp)}장)")
    if done: print("  완성:", ", ".join(done))
    (OUT / "shotlist.yaml").write_text("# 자동 생성: scripts/make_shotlist.py (원본 final-image-list.csv)\n" +
        yaml.safe_dump({"shots": rows}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    with open(OUT / "shotlist.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["순서", "파일명", "상태", "계열(style)", "명절(holiday)", "글자자리", "글자색", "태그(sub)", "분위기(mood)", "계절(season)", "위로(comfort)", "쓰임", "프롬프트"])
        for r in rows:
            w.writerow([r["group"], r["file"] + ".png", r["status"], r["style"], r.get("holiday", ""), r["textArea"],
                        r["textColor"], " ".join(r["sub"]), r["mood"], r["season"] or "", "O" if r["comfort"] else "", r["use"], r["prompt"]])
    print("mood", Counter(r["mood"] for r in rows), "season", Counter(r["season"] for r in rows), "위로", sum(r["comfort"] for r in rows))
    print(len(rows), Counter(r["style"] for r in rows), Counter(r.get("holiday") for r in rows), Counter(r["status"] for r in rows))

if __name__ == "__main__":
    main()

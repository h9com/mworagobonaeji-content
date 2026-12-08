"""src/phrases/*.yaml → public/v1/packs/phrases.json (기술 설계 v1 스키마) 생성 + 검증.

사용: python3 scripts/build_phrases.py [--check]   (--check: 검증만, 파일 안 씀)
오류가 하나라도 있으면 종료 코드 1. 경고는 카드에서 줄이 넘칠 수 있는 문구.
"""
import json, re, sys, pathlib, math, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "phrases"
OUT = ROOT / "public" / "v1" / "packs" / "phrases.json"

# 카드 합성 규칙(디자인 가이드 v1): 글자 폭 1080-64*2=952px, 문구 최소 56px, 최대 3줄.
MAX_LINES = 3
# 디자인 가이드 v2 합성 규칙: 테마별 글자 폭(px)과 자동 축소 최소 글자 크기(px)
THEME_FIT = {"warm": (952, 64), "formal": (888, 64), "light": (888, 96)}
# 단문 최소 글자 수({name} 빼고). 너무 짧은 기본 문장을 막는다 (2026-12-07 현식 요청). 가벼움은 글씨가 커서 낮게.
# 문구 분위기 필터(기획방): respectful=정중 · warm=따뜻 · friendly=친근. 문구에 mood를 직접 적으면 그 값이 우선.
MOODS = ("respectful", "warm", "friendly")
def mood_of(tone, theme):
    # 말투에서 바로: 격식(~습니다)=정중, 공손(~세요·~요)=따뜻, 편하게(반말)=친근
    return {"formal": "respectful", "polite": "warm", "casual": "friendly"}[tone]
SHORT_MIN = {"warm": 22, "formal": 22, "light": 14}

NARROW = set(" .,?!·'\"()")
def text_em(s):
    """글자 폭을 em으로 어림한다. 한글·영문 1em, 공백·문장부호 0.35em."""
    return sum(0.35 if ch in NARROW else 1.0 for ch in s)

def card_lines(body, width_px, font_px):
    """단어 단위 줄바꿈으로 카드 줄 수를 센다. 문구 안의 줄바꿈(\\n)은 그대로 줄을 나눈다."""
    cap = width_px / font_px
    n = 0
    for line in body.split("\n"):
        cur, k = 0.0, 1
        for w in line.split(" "):
            wl = text_em(w)
            if cur == 0: cur = wl
            elif cur + 0.35 + wl <= cap: cur += 0.35 + wl
            else: k += 1; cur = wl
        n += k
    return n
TEXT_ONLY_MAX = 400  # 조문·답례도 장문까지
# 길이 구분 (AI 설계서 기준, {name} 제외 글자 수): 단문 ≤80 · 중문 81~200 · 장문 201~400
LENGTHS = (("short", 80), ("medium", 200), ("long", 400))
def length_of(body):
    n = len(body)
    for name, mx in LENGTHS:
        if n <= mx: return name
    return None
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
PLACEHOLDER = re.compile(r"\{[^}]*\}")

TONES = ("formal", "polite", "casual")  # 격식 · 공손 · 편하게

def guess_tone(body):
    """문장 끝으로 말투를 정한다. 해요체가 하나라도 있으면 공손, 합쇼체만이면 격식, 나머지는 편하게.
    애매하면 YAML에서 { tone: ..., text: ... } 로 직접 적는다."""
    ends = [re.sub(r"[.!?,]+$", "", s.strip()) for s in re.split(r"(?<=[.!?])\s+|\n", body) if s.strip()]
    if any(e.endswith("요") for e in ends): return "polite"
    if any(re.search(r"((?<!아)니다|십시오|시오)$", e) for e in ends): return "formal"  # "아니다"는 반말
    return "casual"

def load(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))

def main(check_only=False):
    errors, warnings = [], []
    rel = load(SRC / "_relations.yaml")["relations"]
    occ = load(SRC / "_occasions.yaml")["occasions"]
    rel_ids = [r["id"] for r in rel]
    rel_by = {r["id"]: r for r in rel}
    occ_by = {o["id"]: o for o in occ}
    phrases, seen = [], set()

    for f in sorted(SRC.glob("[!_]*.yaml")):
        doc = load(f)
        oid = doc["occasion"]
        if oid not in occ_by:
            errors.append(f"{f.name}: 알 수 없는 occasion '{oid}'"); continue
        o = occ_by[oid]
        topics = doc.get("topics") or {}
        o["_topics"] = topics
        items_by_rel = doc["phrases"]
        if isinstance(items_by_rel, list):
            # v2 형식(2026-12-08): 주제별 목록. 한 줄 = { r: 관계, t: 주제, s: "문구" (+ tone, mood) }
            # " | " 는 줄바꿈, {name} 은 자동으로 맨 앞에 붙는다. 번호는 관계마다 나온 순서대로 01, 02...
            conv, cnt = {}, {}
            for k, it in enumerate(items_by_rel):
                rid = it.get("r"); cnt[rid] = cnt.get(rid, 0) + 1
                body = it["s"].replace(" | ", "\n").replace("|", "\n").strip()
                if it.get("t") not in topics: errors.append(f"{f.name} #{k+1}: 주제 '{it.get('t')}'가 topics에 없음")
                conv.setdefault(rid, {})[f"{cnt[rid]:02d}"] = {"tone": it.get("tone"), "mood": it.get("mood"),
                                                              "topic": it.get("t"), "text": "{name} " + body}
            items_by_rel = conv
        for rid, items in items_by_rel.items():
            if rid not in rel_ids:
                errors.append(f"{f.name}: 알 수 없는 relation '{rid}'"); continue
            for num, item in items.items():
                tone = mood = topic = None
                if isinstance(item, dict):
                    tone, text, mood, topic = item.get("tone"), item.get("text"), item.get("mood"), item.get("topic")
                else:
                    text = item
                pid = f"ph_{oid}_{rid}_{num}"
                where = f"{f.name} {rid}/{num}"
                if pid in seen: errors.append(f"{where}: 중복 ID {pid}")
                seen.add(pid)
                if not isinstance(text, str) or not text.strip():
                    errors.append(f"{where}: 빈 문구"); continue
                for ph in PLACEHOLDER.findall(text):
                    if ph != "{name}": errors.append(f"{where}: {{name}} 외 자리표시자 {ph}")
                if "{name}" in text and not text.startswith("{name} "):
                    errors.append(f"{where}: {{name}}은 맨 앞 + 공백 한 칸으로만")
                if text.count("{name}") > 1: errors.append(f"{where}: {{name}} 두 번")
                body = text.replace("{name} ", "", 1)
                if rid == "kids_teacher" and body.startswith("선생님"):
                    warnings.append(f"{where}: 아이 선생님 문구는 '선생님'으로 시작하지 않기({{name}}에 이미 들어감)")
                if EMOJI.search(body): errors.append(f"{where}: 이모지 금지")
                length = length_of(body)
                if length is None: errors.append(f"{where}: {len(body)}자, 장문 상한 400자 초과")
                if length == "short":
                    mn = SHORT_MIN[rel_by[rid]["theme"]]
                    if len(body) < mn: errors.append(f"{where}: 단문 {len(body)}자, 최소 {mn}자 → '{body.replace(chr(10),' / ')}'")
                if o["textOnly"]:
                    if re.search(r"[!~]", body): errors.append(f"{where}: 조문·답례 문구에 ! ~ 금지")
                    if len(body) > TEXT_ONLY_MAX: errors.append(f"{where}: {len(body)}자 > {TEXT_ONLY_MAX}")
                elif length == "short":  # 카드는 단문만. 중문·장문은 복사·문자용
                    width, min_px = THEME_FIT[rel_by[rid]["theme"]]
                    lines = card_lines(body, width, min_px)
                    if lines > MAX_LINES:
                        errors.append(f"{where}: {rel_by[rid]['theme']} 카드 최소 {min_px}px에서 {lines}줄 (한 줄 약 {width / min_px:.1f}em) → '{body.replace(chr(10),' / ')}'")
                tone = tone or guess_tone(body)
                if tone not in TONES: errors.append(f"{where}: tone은 {TONES} 중 하나")
                mood = mood or mood_of(tone, rel_by[rid]["theme"])
                if mood not in MOODS: errors.append(f"{where}: mood는 {MOODS} 중 하나")
                entry = {"id": pid, "occasion": oid, "relation": rid, "tone": tone, "mood": mood, "length": length, "text": text}
                if topic: entry["topic"] = topic
                if not o["textOnly"] and length == "short": entry["imageSub"] = o.get("imageSub", [])
                phrases.append(entry)

    tips = []
    for t in load(SRC / "_tips.yaml")["tips"]:
        occs = list(occ_by) if t["occasion"] == "*" else [t["occasion"]]
        rels = rel_ids if t["relations"] == ["*"] else t["relations"]
        for oc in occs:
            if oc not in occ_by: errors.append(f"tips: 알 수 없는 occasion {oc}"); continue
            for r in rels:
                if r not in rel_ids: errors.append(f"tips: 알 수 없는 relation {r}"); continue
                # 문구가 실제로 있는 조합에만 팁을 붙인다
                if any(p["occasion"] == oc and p["relation"] == r for p in phrases):
                    tips.append({"occasion": oc, "relation": r, "text": t["text"]})

    # imageSub 낱말 검사(2026-12-08 개발방 요청): 앱은 문구의 imageSub와 배경 sub가 정확히 같은 낱말일 때만 맞춰 고른다
    img_meta = ROOT / "src" / "images.yaml"
    if img_meta.is_file():
        img_subs = {s for im in (yaml.safe_load(img_meta.read_text(encoding="utf-8")) or {}).get("images", []) for s in im.get("sub") or []}
        for o in occ:
            for s in o.get("imageSub") or []:
                if s not in img_subs:
                    errors.append(f"_occasions.yaml {o['id']}: imageSub '{s}'를 쓰는 배경이 없음 (images.yaml sub에 있는 낱말만)")

    # 비슷한 문구 검사(2026-12-08 현식 요청 "글들이 너무 비슷비슷"): 같은 날·관계·길이·말투 안에서
    # (2차 날도 검사) 글자 유사도 0.6 이상이면 경고. 새로 쓸 때 다른 상황·소재로 바꾼다.
    import difflib
    sim_groups = {}
    for p in phrases:
        sim_groups.setdefault((p["occasion"], p["relation"], p["length"], p["tone"]), []).append(p)
    for g in sim_groups.values():
        bodies = [re.sub(r"\{name\}\s*", "", p["text"]).replace("\n", " ") for p in g]
        for j in range(len(g)):
            for i in range(j):
                if difflib.SequenceMatcher(None, bodies[i], bodies[j]).ratio() >= 0.6:
                    warnings.append(f"비슷한 문구: {g[j]['id']} ≈ {g[i]['id']} → '{bodies[j][:30]}'"); break
    # 2차 이후(release != 1) 날의 문구는 검사만 하고 내보내지 않는다
    released = {o["id"] for o in occ if o["release"] == 1}
    phrases = [p for p in phrases if p["occasion"] in released]
    tips = [t for t in tips if t["occasion"] in released]

    sayings, seen_sy = [], set()
    for sy in load(SRC / "_sayings.yaml")["sayings"]:
        where = f"sayings {sy.get('id')}"
        if sy["id"] in seen_sy: errors.append(f"{where}: id 중복")
        seen_sy.add(sy["id"])
        if sy["kind"] not in ("idiom", "proverb", "classic"): errors.append(f"{where}: kind는 idiom|proverb|classic")
        if sy["kind"] == "classic" and not (sy.get("source") and sy.get("original")):
            errors.append(f"{where}: 고전 구절은 original(원문)과 source(출처) 필수")
        if sy["kind"] == "idiom" and not sy.get("hanja"): errors.append(f"{where}: 사자성어는 hanja 필수")
        if not sy.get("meaning") and sy["kind"] != "classic": errors.append(f"{where}: meaning(뜻풀이) 필수")
        if EMOJI.search(sy["text"]): errors.append(f"{where}: 이모지 금지")
        for u in sy["use"]:
            if u != "daily" and u not in occ_by: errors.append(f"{where}: 알 수 없는 use {u}")
        rels = sy.get("relations", ["*"])
        for r in rels:
            if r != "*" and r not in rel_ids: errors.append(f"{where}: 알 수 없는 relation {r}")
        tones = sy.get("tones", list(TONES))
        for t in tones:
            if t not in TONES: errors.append(f"{where}: tones는 {TONES} 중")
        use = [u for u in sy["use"] if u == "daily" or u in released]
        if use:
            sayings.append({k: sy[k] for k in ("id", "kind", "text", "hanja", "original", "meaning", "source") if sy.get(k)}
                           | {"use": use, "relations": rel_ids if rels == ["*"] else rels, "tones": tones})

    # 띠별 문구(_zodiac.yaml): 설 날의 주제 칩 '띠별 인사'(기획방 2026-12-08). 단문은 따뜻함 카드에 맞춤
    zodiac = []
    zf = SRC / "_zodiac.yaml"
    if zf.exists():
        width, min_px = THEME_FIT["warm"]
        for z in load(zf)["zodiac"]:
            items = []
            for k, it in enumerate(z["phrases"], 1):
                where = f"zodiac {z['id']}/{k:02d}"
                body = it["s"].replace(" | ", "\n").strip()
                for u in it["use"]:
                    if u not in occ_by: errors.append(f"{where}: 알 수 없는 use {u}")
                if EMOJI.search(body): errors.append(f"{where}: 이모지 금지")
                if len(body) > 80: errors.append(f"{where}: 띠별 문구는 단문(80자 이하)")
                if len(body) < SHORT_MIN["warm"]: errors.append(f"{where}: {len(body)}자, 최소 {SHORT_MIN['warm']}자")
                if card_lines(body, width, min_px) > MAX_LINES: errors.append(f"{where}: 카드 3줄 넘음 '{body}'")
                tone = it.get("tone") or guess_tone(body)
                items.append({"id": f"zd_{z['id']}_{k:02d}", "use": it["use"], "tone": tone, "mood": mood_of(tone, "warm"),
                              "text": "{name} " + body})
            zodiac.append({k: z[k] for k in ("id", "name", "hanja", "years", "image")} | {"phrases": items})


    # 추천 순서: 유형(날·관계·길이) 안에서 1부터. 기본은 관계의 기본 말투 문구 먼저, 그다음 원래 번호 순.
    # 매달 사용 통계로 고칠 때는 _order.yaml의 boost 목록만 고친다(목록 순서대로 유형 맨 앞에 옴).
    order_doc = load(SRC / "_order.yaml") if (SRC / "_order.yaml").exists() else {}
    boost = {pid: i for i, pid in enumerate(order_doc.get("boost") or [])}
    known = {p["id"] for p in phrases}
    for pid in boost:
        if pid not in known: warnings.append(f"_order.yaml: 없는 문구 {pid}")
    groups = {}
    for i, p in enumerate(phrases):
        groups.setdefault((p["occasion"], p["relation"], p["length"]), []).append((i, p))
    for g in groups.values():
        g.sort(key=lambda ip: (boost.get(ip[1]["id"], len(boost)),
                               ip[1]["tone"] != rel_by[ip[1]["relation"]]["defaultTone"], ip[0]))
        for rank, (_, p) in enumerate(g, 1): p["order"] = rank

    out = {
        "occasions": [{k: o[k] for k in ("id", "name", "group", "category", "calendarKey", "textOnly") if k in o}
                      | ({"topics": [{"id": t, "name": n} for t, n in o["_topics"].items()]} if o.get("_topics") else {})
                      for o in occ if o["release"] == 1],
        "categories": load(SRC / "_occasions.yaml").get("categories", []),
        "relations": [{k: r[k] for k in ("id", "name", "honorific", "defaultTone", "theme")} for r in sorted(rel, key=lambda r: r["order"])],
        "tips": tips,
        "phrases": phrases,
        "zodiac": zodiac,
        "sayings": sayings,  # 선택 필드(PM 결정). 앱은 ignoreUnknownKeys
    }
    from collections import Counter
    lc = Counter(p["length"] for p in phrases)
    print("  길이:", " ".join(f"{n}={lc[n]}" for n, _ in LENGTHS))
    mc = Counter(p["mood"] for p in phrases)
    print("  분위기:", " ".join(f"{m}={mc[m]}" for m in MOODS))
    tc = Counter((p["relation"], p["tone"]) for p in phrases)
    for r in rel_ids:
        print(f"  {r:16s}", " ".join(f"{t}={tc[(r,t)]}" for t in TONES))
    for w in warnings: print("경고:", w)
    for e in errors: print("오류:", e)
    print(f"문구 {len(phrases)}개, 띠별 {sum(len(z['phrases']) for z in zodiac)}개, 사자성어·구절 {len(sayings)}개, 팁 {len(tips)}개, 관계 {len(rel)}개, 날 {len(out['occasions'])}개 / 오류 {len(errors)} 경고 {len(warnings)}")
    if errors: sys.exit(1)
    if not check_only:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("작성:", OUT.relative_to(ROOT))

if __name__ == "__main__":
    main("--check" in sys.argv)

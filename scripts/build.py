#!/usr/bin/env python3
"""src/ 원본을 검증하고 public/v1/ 아래 JSON과 WebP를 만든다.

사용: python3 scripts/build.py [--src src] [--out public] [--base-url URL]
필요: pip install pyyaml pillow
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from PIL import Image

SCHEMA = 1
CARD_W, CARD_H = 1080, 1350
MAX_WEBP_BYTES = 150 * 1024
TEXT_AREAS = {"top", "bottom"}
THEMES = {"warm", "formal"}
TEXT_TONES = {"dark", "light"}
TEXT_COLORS = {"#1C1C1E": "dark", "#FFFFFF": "light"}
# 배경 계열 (디자인 최종): 담백 jeongmul, 손그림 drawn, 꽃 flower, hanji(명절 전용).
# 큰 글씨 카드(plain)는 이미지 없이 앱이 단색으로 그리므로 images.yaml에 넣지 않는다.
STYLES = {"jeongmul", "drawn", "flower", "hanji"}
# 시즌 묶음: 설·추석 + 성탄(xmas)·연말(yearend)·신정(newyear)·동지(dongji). 앱이 시기에 맞춰 칩으로 띄운다.
HOLIDAYS = {"seol", "chuseok", "xmas", "yearend", "newyear", "dongji"}
PLACEHOLDER = re.compile(r"\{([^}]*)\}")


class BuildError(Exception):
    pass


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def sha8(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:8]


def write_json(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=False).encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def fit_card(im: Image.Image) -> Image.Image | None:
    """4:5는 1080×1350으로 줄이고, 3:4(Nano Banana 생성 비율)는 너비 1080에 맞춘 뒤 가운데 1350만 남긴다."""
    w, h = im.size
    ratio = h / w
    if abs(ratio - 1.25) < 0.01:
        return im.resize((CARD_W, CARD_H), Image.LANCZOS) if (w, h) != (CARD_W, CARD_H) else im
    if abs(ratio - 4 / 3) < 0.01:
        scaled = im.resize((CARD_W, round(CARD_W * ratio)), Image.LANCZOS)
        top = (scaled.height - CARD_H) // 2
        return scaled.crop((0, top, CARD_W, top + CARD_H))
    return None


def with_search_words(sub: list, tag_words: dict, extra: list, where: str, errors: list[str]) -> list:
    """영어 태그 뒤에 한글 검색 낱말을 붙인다. 순서: 원래 태그 그대로, 그 뒤에 한글 (앱이 첫 태그를 이름으로 쓴다)."""
    words = []
    for tag in sub:
        if tag_words and tag not in tag_words:
            errors.append(f"{where}: 태그 '{tag}'의 한글 검색 낱말이 search-words.yaml tags에 없음 (필요 없으면 []로)")
        words += tag_words.get(tag) or []
    words += extra
    out = list(sub)
    for w in words:
        if w not in out:
            out.append(str(w))
    return out


def build_images(src: Path, out: Path, errors: list[str]) -> dict[str, dict]:
    meta = load_yaml(src / "images.yaml").get("images", [])
    # 배경 검색용 한글 낱말 (src/images/search-words.yaml). 앱은 sub에 검색어가 들어 있는지만 본다.
    sw_path = src / "images" / "search-words.yaml"
    sw = load_yaml(sw_path) if sw_path.is_file() else {}
    tag_words, image_words = sw.get("tags") or {}, sw.get("images") or {}
    known_ids = {str(m.get("id")) for m in meta}
    for iid in image_words:
        if iid not in known_ids:
            errors.append(f"search-words.yaml: 배경 {iid}가 images.yaml에 없음")
    result: dict[str, dict] = {}
    for m in meta:
        iid = m.get("id")
        where = f"images.yaml[{iid}]"
        if not iid or iid in result:
            errors.append(f"{where}: id가 없거나 중복")
            continue
        if m.get("textArea") not in TEXT_AREAS:
            errors.append(f"{where}: textArea는 top|bottom")
        # 글자색: textColor(#1C1C1E|#FFFFFF, 콘텐츠방 형식) 또는 textTone(dark|light)
        tone = TEXT_COLORS.get(str(m.get("textColor", "")).upper()) or m.get("textTone")
        if tone not in TEXT_TONES:
            errors.append(f"{where}: textColor는 #1C1C1E|#FFFFFF (또는 textTone dark|light)")
        style = m.get("style", "jeongmul")
        if style not in STYLES:
            errors.append(f"{where}: style은 {'|'.join(sorted(STYLES))}")
        if m.get("holiday") is not None and m.get("holiday") not in HOLIDAYS:
            errors.append(f"{where}: holiday는 {'|'.join(sorted(HOLIDAYS))} (없으면 필드 생략)")
        if m.get("theme") not in THEMES:
            errors.append(f"{where}: theme은 warm|formal (light는 배경 파일 없음)")
        if "character" in m or "hasCharacter" in m:
            errors.append(f"{where}: 캐릭터는 쓰지 않습니다 (character 필드 삭제)")
        path = src / "images" / str(m.get("file", ""))
        if not path.is_file():
            errors.append(f"{where}: 파일 없음 {path}")
            continue
        with Image.open(path) as im:
            im = fit_card(im)
            if im is None:
                errors.append(f"{where}: 비율이 4:5나 3:4가 아님")
                continue
            from io import BytesIO
            # 82부터 시작해 용량 한도에 들 때까지 품질을 조금씩 낮춘다 (결이 많은 사진 대비)
            rgb = im.convert("RGB")
            for q in (82, 76, 70, 64, 58, 52, 46):
                buf = BytesIO()
                rgb.save(buf, "WEBP", quality=q, method=6)
                data = buf.getvalue()
                if len(data) <= MAX_WEBP_BYTES:
                    break
        if len(data) > MAX_WEBP_BYTES:
            errors.append(f"{where}: WebP {len(data)//1024}KB, {MAX_WEBP_BYTES//1024}KB 이하여야 함")
        name = f"{sha8(data)}.webp"
        (out / "img").mkdir(parents=True, exist_ok=True)
        (out / "img" / name).write_bytes(data)
        result[iid] = {
            "id": iid,
            "file": name,
            "w": CARD_W,
            "h": CARD_H,
            "theme": m.get("theme"),
            "textArea": m.get("textArea"),
            "textTone": tone,
            "shadow": bool(m.get("shadow", False)),
            "style": style,
            "sub": with_search_words(m.get("sub") or [], tag_words, image_words.get(iid) or [], where, errors),
        }
        if m.get("holiday"):
            result[iid]["holiday"] = m["holiday"]
        # 완성본이 아직 없는 자리의 임시 배경 (앱이 오늘의 카드 추천에서 뒤로 미룬다)
        if m.get("placeholder"):
            result[iid]["placeholder"] = True
        # 섞기용 태그 (값 검사는 콘텐츠방 make_shotlist.py): mood bright|calm|formal, season 날/계절 또는 null, comfort bool(병문안·응원용 차분한 배경)
        for key in ("mood", "season", "order"):
            if m.get(key) is not None:
                result[iid][key] = m[key]
        result[iid]["comfort"] = bool(m.get("comfort", False))
        if m.get("defaultText"):
            result[iid]["defaultText"] = m["defaultText"]
    return result


def build_phrases(root: Path, errors: list[str]) -> Path | None:
    """문구는 콘텐츠방의 scripts/build_phrases.py가 검증·생성한다 (public/v1/packs/phrases.json)."""
    import subprocess
    script = Path(__file__).with_name("build_phrases.py")
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        errors.append("문구 검증 실패 (build_phrases.py 출력 참고)")
        return None
    return root / "v1" / "packs" / "phrases.json"


def build_pack(path: Path, images: dict, errors: list[str], kind: str) -> dict:
    data = load_yaml(path)
    days = data.get("days") or {}
    used = set()
    for day, ids in days.items():
        for iid in ids or []:
            if iid not in images:
                errors.append(f"{path.name}: {day}의 이미지 {iid}가 images.yaml에 없음")
            used.add(iid)
    for iid in data.get("images") or []:
        if iid not in images:
            errors.append(f"{path.name}: 이미지 {iid}가 images.yaml에 없음")
        used.add(iid)
    return {
        "id": path.stem if kind == "season" else f"daily-{data.get('month')}",
        "type": kind,
        "activeFrom": str(data.get("activeFrom") or (min(days) if days else "")),
        "activeTo": str(data.get("activeTo") or (max(days) if days else "")),
        "days": {str(k): v for k, v in days.items()},
        "images": [images[i] for i in sorted(used) if i in images],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="src")
    ap.add_argument("--out", default="public")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--site", default="site", help="루트에 그대로 복사할 정적 파일 (개인정보처리방침 등)")
    args = ap.parse_args()
    src, root = Path(args.src), Path(args.out)
    out = root / "v1"
    if out.exists():
        shutil.rmtree(out / "img", ignore_errors=True)
        shutil.rmtree(out / "packs", ignore_errors=True)
        shutil.rmtree(out / "calendar", ignore_errors=True)
    errors: list[str] = []

    images = build_images(src, out, errors)
    packs = []
    # daily/YYYY-MM.yaml만 날짜 팩 (texts.yaml 같은 문구 원본은 제외)
    for f in sorted((src / "daily").glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].yaml")):
        packs.append(build_pack(f, images, errors, "daily"))
    # 시즌팩은 images 목록이 있는 파일만 (calendar-plan.yaml 같은 계획 문서는 제외)
    for f in sorted((src / "seasons").glob("*.yaml")):
        if "images" in load_yaml(f):
            packs.append(build_pack(f, images, errors, "season"))

    phrases_path = build_phrases(root, errors) if root.resolve() == (Path(__file__).resolve().parent.parent / "public") else None
    if phrases_path is None and not errors:
        errors.append("--out은 public이어야 합니다 (build_phrases.py 출력 위치와 맞춤)")

    if errors:
        print("검증 실패:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    manifest_packs = []
    for p in packs:
        rel = f"packs/{p['id']}.json"
        digest = write_json(out / rel, p)
        manifest_packs.append({k: p[k] for k in ("id", "type", "activeFrom", "activeTo")} | {"url": rel, "sha256": digest})
    digest = hashlib.sha256(phrases_path.read_bytes()).hexdigest()
    manifest_packs.append({"id": "phrases", "type": "phrases", "url": "packs/phrases.json", "sha256": digest})
    # 배경 전체 목록 (앱의 배경 계열 칩·섞기·오늘의 카드가 읽는다). file은 img/ 아래 해시 이름.
    digest = write_json(out / "packs" / "backgrounds.json", {"schema": SCHEMA, "images": list(images.values())})
    manifest_packs.append({"id": "backgrounds", "type": "backgrounds", "url": "packs/backgrounds.json", "sha256": digest})

    calendars = []
    (out / "calendar").mkdir(parents=True, exist_ok=True)
    for f in sorted((src / "calendar").glob("*.json")):
        # 설·추석은 본날 하루에만 occasion이 있어야 한다 (연휴 사흘에 다 붙으면 앱 D-day·알림이 하루 일찍 나온다)
        cal_days = json.loads(f.read_text(encoding="utf-8"))["days"]
        for occasion in ("seollal", "chuseok"):
            dates = [d["date"] for d in cal_days if d["occasion"] == occasion]
            if len(dates) != 1: raise BuildError(f"calendar/{f.name}: {occasion}은 본날 하루만 있어야 함 {dates}")
        shutil.copyfile(f, out / "calendar" / f.name)
        calendars.append({"year": int(f.stem), "url": f"calendar/{f.name}", "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    lunar = None
    if (src / "lunar.json").is_file():
        shutil.copyfile(src / "lunar.json", out / "lunar.json")
        lunar = {"url": "lunar.json", "sha256": hashlib.sha256((src / "lunar.json").read_bytes()).hexdigest()}
    # 카드 글씨체(다운로드형): 앱 용량을 늘리지 않으려고 원본 그대로 Pages에 둔다. 파일 이름은 고정(앱이 sha256로 확인).
    fonts = []
    if (src / "fonts").is_dir():
        (out / "fonts").mkdir(parents=True, exist_ok=True)
        for f in sorted((src / "fonts").iterdir()):
            if f.suffix in (".ttf", ".otf", ".txt"):
                shutil.copyfile(f, out / "fonts" / f.name)
            if f.suffix in (".ttf", ".otf"):
                if not (src / "fonts" / f"OFL-{f.stem}.txt").is_file():
                    raise BuildError(f"fonts/{f.name}: 라이선스 파일 OFL-{f.stem}.txt 없음")
                data = f.read_bytes()
                fonts.append({"file": f.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                              "license": f"fonts/OFL-{f.stem}.txt"})
    site = Path(args.site)
    if site.is_dir():
        for f in site.iterdir():
            if f.is_file():
                shutil.copyfile(f, root / f.name)

    # 콘텐츠 버전·변경 내역(2026-12-08 현식 요청): 앱이 contentVersion으로 새 데이터를 알아채고(바뀐 파일만 sha256로 받음),
    # 설정에서 무엇이 바뀌었는지 changelog로 보여 준다. 형식은 개발방과 맞춤:
    # "contentVersion": "2026.12.08", "changelog": [{"date": "2026-12-08", "changes": ["한 줄", ...]}] (최신이 위)
    content_version, changelog = None, []
    if (src / "changelog.yaml").is_file():
        prev = None
        for i, e in enumerate(load_yaml(src / "changelog.yaml").get("changelog") or []):
            where = f"changelog[{i}]"
            d = str(e.get("date", ""))
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d): raise BuildError(f"{where}: date는 YYYY-MM-DD")
            ver = str(e.get("version") or d.replace("-", "."))
            if prev is not None and ver >= prev: raise BuildError(f"{where}: 위 항목보다 version이 작아야 함(최신이 위)")
            if not e.get("changes"): raise BuildError(f"{where}: changes 비어 있음")
            prev = ver
            changelog.append({"version": ver, "date": d, "changes": [str(x) for x in e["changes"]]})
        if changelog:
            content_version = changelog[0]["version"]
        changelog = changelog[:20]
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest = {
        "contentVersion": content_version or generated_at,
        "changelog": changelog,
        "schema": SCHEMA,
        "generatedAt": generated_at,
        "minAppVersion": 1,
        "assetBaseUrl": args.base_url.rstrip("/") + "/v1/img/" if args.base_url else "img/",
        "packs": manifest_packs,
        "calendar": calendars,
        "lunar": lunar,
        "fonts": fonts,
        "notice": None,
    }
    write_json(out / "manifest.json", manifest)
    n_phrases = len(json.loads(phrases_path.read_text(encoding="utf-8")).get("phrases", []))
    print(f"완료: 이미지 {len(images)}장, 팩 {len(packs)}개, 문구 {n_phrases}개, 달력 {len(calendars)}년")
    return 0


if __name__ == "__main__":
    sys.exit(main())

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
TEXT_ZONES = {"top", "bottom"}
TEXT_TONES = {"dark", "light"}
CATEGORIES = {"daily", "holiday", "family_event", "care"}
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


def build_images(src: Path, out: Path, errors: list[str]) -> dict[str, dict]:
    meta = load_yaml(src / "images.yaml").get("images", [])
    result: dict[str, dict] = {}
    for m in meta:
        iid = m.get("id")
        where = f"images.yaml[{iid}]"
        if not iid or iid in result:
            errors.append(f"{where}: id가 없거나 중복")
            continue
        if m.get("textZone") not in TEXT_ZONES:
            errors.append(f"{where}: textZone은 top|bottom")
        if m.get("textTone") not in TEXT_TONES:
            errors.append(f"{where}: textTone은 dark|light")
        if m.get("category") not in CATEGORIES:
            errors.append(f"{where}: category는 {sorted(CATEGORIES)} 중 하나")
        if m.get("category") == "family_event" and "조문" in (m.get("tags") or []):
            errors.append(f"{where}: 조문 이미지는 만들지 않습니다 (문구만)")
        path = src / "images" / str(m.get("file", ""))
        if not path.is_file():
            errors.append(f"{where}: 파일 없음 {path}")
            continue
        with Image.open(path) as im:
            if im.size != (CARD_W, CARD_H):
                errors.append(f"{where}: 크기 {im.size}, {CARD_W}x{CARD_H}여야 함")
                continue
            from io import BytesIO
            buf = BytesIO()
            im.convert("RGB").save(buf, "WEBP", quality=82, method=6)
            data = buf.getvalue()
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
            "category": m.get("category"),
            "tags": m.get("tags") or [],
            "textZone": m.get("textZone"),
            "textTone": m.get("textTone"),
            "hasCharacter": bool(m.get("hasCharacter", False)),
        }
    return result


def build_phrases(src: Path, errors: list[str]) -> dict:
    merged = {"occasions": [], "relations": [], "tips": [], "phrases": []}
    for f in sorted((src / "phrases").glob("*.yaml")):
        data = load_yaml(f)
        for k in merged:
            merged[k].extend(data.get(k) or [])
    occ = {o["id"]: o for o in merged["occasions"]}
    rel = {r["id"] for r in merged["relations"]}
    seen = set()
    for p in merged["phrases"]:
        where = f"phrases[{p.get('id')}]"
        if p.get("id") in seen:
            errors.append(f"{where}: id 중복")
        seen.add(p.get("id"))
        if p.get("occasion") not in occ:
            errors.append(f"{where}: 없는 occasion {p.get('occasion')}")
        if p.get("relation") not in rel:
            errors.append(f"{where}: 없는 relation {p.get('relation')}")
        bad = [x for x in PLACEHOLDER.findall(p.get("text", "")) if x != "name"]
        if bad:
            errors.append(f"{where}: {{name}} 외 자리표시자 금지: {bad}")
        if occ.get(p.get("occasion"), {}).get("textOnly") and p.get("imageTags"):
            errors.append(f"{where}: 텍스트 전용 날({p.get('occasion')})에는 imageTags를 두지 않음")
    for t in merged["tips"]:
        if t.get("occasion") not in occ or t.get("relation") not in rel:
            errors.append(f"tips: 없는 occasion/relation {t}")
    return merged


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
    phrases = build_phrases(src, errors)
    packs = []
    for f in sorted((src / "daily").glob("*.yaml")):
        packs.append(build_pack(f, images, errors, "daily"))
    for f in sorted((src / "seasons").glob("*.yaml")):
        packs.append(build_pack(f, images, errors, "season"))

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
    digest = write_json(out / "packs/phrases.json", phrases)
    manifest_packs.append({"id": "phrases", "type": "phrases", "url": "packs/phrases.json", "sha256": digest})

    calendars = []
    (out / "calendar").mkdir(parents=True, exist_ok=True)
    for f in sorted((src / "calendar").glob("*.json")):
        shutil.copyfile(f, out / "calendar" / f.name)
        calendars.append({"year": int(f.stem), "url": f"calendar/{f.name}", "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    lunar = None
    if (src / "lunar.json").is_file():
        shutil.copyfile(src / "lunar.json", out / "lunar.json")
        lunar = {"url": "lunar.json", "sha256": hashlib.sha256((src / "lunar.json").read_bytes()).hexdigest()}
    site = Path(args.site)
    if site.is_dir():
        for f in site.iterdir():
            if f.is_file():
                shutil.copyfile(f, root / f.name)

    manifest = {
        "schema": SCHEMA,
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "minAppVersion": 1,
        "assetBaseUrl": args.base_url.rstrip("/") + "/v1/img/" if args.base_url else "img/",
        "packs": manifest_packs,
        "calendar": calendars,
        "lunar": lunar,
        "notice": None,
    }
    write_json(out / "manifest.json", manifest)
    print(f"완료: 이미지 {len(images)}장, 팩 {len(packs)}개, 문구 {len(phrases['phrases'])}개, 달력 {len(calendars)}년")
    return 0


if __name__ == "__main__":
    sys.exit(main())

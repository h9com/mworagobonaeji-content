"""2027 양띠·설날 배경 가져오기 (한 번 쓰는 도구).
Tripo에서 내려받은 zip 두 개에서 고른 66장만 src/images/ 에 목록 이름으로 꺼낸다. 원본 JPG 그대로 둔다.
  python scripts/import_seol_sheep_2027.py <seol-sheep-2027-all-100.zip> <seol-sheep-2027-redsheep-20.zip>
"""
import pathlib, sys, zipfile

OUT = pathlib.Path(__file__).resolve().parent.parent / "src" / "images"
MAP = {
    "redsheep-papercut-gold-01.jpg": "redsheep-drawn-papercut-01.jpg",
    "seol-minhwa-hojakdo-01.jpg": "seol-drawn-hojakdo-01.jpg",
    "sheep-drawn-redscarf-01.jpg": "sheep-drawn-redscarf-01.jpg",
    "seol-clay-bokjumeoni-01.jpg": "seol-jeongmul-claypouch-01.jpg",
    "redsheep-goldfoil-crimson-01.jpg": "redsheep-drawn-goldfoil-01.jpg",
    "seol-hanji-tteokguk2-01.jpg": "seol-hanji-yugitteokguk-01.jpg",
    "sheep-felt-redscarf-01.jpg": "sheep-jeongmul-feltscarf-01.jpg",
    "seol-papercut-hanokmoon-01.jpg": "seol-drawn-papermoon-01.jpg",
    "redsheep-clay-bokjumeoni-01.jpg": "redsheep-jeongmul-claypouch-01.jpg",
    "seol-goldnavy-cranes-01.jpg": "seol-drawn-goldcranes-01.jpg",
    "sheep-sumuk-redsun-01.jpg": "sheep-drawn-inkredsun-01.jpg",
    "seol-flat-sunrise-01.jpg": "seol-drawn-flatsunrise-01.jpg",
    "redsheep-night-moonplum-01.jpg": "redsheep-drawn-moonplum-01.jpg",
    "seol-hanji-bokjumeoni2-01.jpg": "seol-hanji-twopouches-01.jpg",
    "sheep-drawn-family-01.jpg": "sheep-drawn-family-01.jpg",
    "seol-najeon-crane-01.jpg": "seol-hanji-najeoncrane-01.jpg",
    "redsheep-flat-sunrise-01.jpg": "redsheep-drawn-flatsunrise-01.jpg",
    "seol-night-lanterns-01.jpg": "seol-jeongmul-lanterns-01.jpg",
    "sheep-modern-gold-01.jpg": "sheep-jeongmul-goldsheep-01.jpg",
    "seol-minhwa-peony-01.jpg": "seol-drawn-minhwapeony-01.jpg",
    "redsheep-knit-amigurumi-01.jpg": "redsheep-jeongmul-knit-01.jpg",
    "seol-drawn-magpie-01.jpg": "seol-drawn-magpie-01.jpg",
    "sheep-hanji-embroidery-01.jpg": "sheep-hanji-embroidery-01.jpg",
    "seol-goldred-plum-01.jpg": "seol-drawn-goldplum-01.jpg",
    "redsheep-najeon-lacquer-01.jpg": "redsheep-hanji-najeon-01.jpg",
    "seol-clay-tteokguk-01.jpg": "seol-jeongmul-claytteokguk-01.jpg",
    "sheep-drawn-bokjumeoni-01.jpg": "sheep-drawn-bokjumeoni-01.jpg",
    "seol-minhwa-sunmoonpeaks-01.jpg": "seol-drawn-sunmoonpeaks-01.jpg",
    "redsheep-minhwa-pine-01.jpg": "redsheep-drawn-minhwa-01.jpg",
    "seol-hanji-norigae-01.jpg": "seol-hanji-norigae-01.jpg",
    "sheep-felt-mug-01.jpg": "sheep-jeongmul-feltmug-01.jpg",
    "seol-night-hanokmoon-01.jpg": "seol-drawn-nighthanok-01.jpg",
    "redsheep-gouache-fireworks-01.jpg": "redsheep-drawn-fireworks-01.jpg",
    "seol-embroidery-crane-01.jpg": "seol-hanji-embroiderycrane-01.jpg",
    "sheep-sumuk-plum-01.jpg": "sheep-drawn-inkplum-01.jpg",
    "seol-watercolor-hanbok-01.jpg": "seol-drawn-watercolorhanbok-01.jpg",
    "redsheep-clay-motherlamb-01.jpg": "redsheep-jeongmul-claymother-01.jpg",
    "seol-hanji-bojagi-01.jpg": "seol-hanji-redbojagi-01.jpg",
    "sheep-modern-navy-01.jpg": "sheep-jeongmul-navysheep-01.jpg",
    "seol-riso-tangerine-01.jpg": "seol-drawn-retrotangerine-01.jpg",
    "redsheep-origami-confetti-01.jpg": "redsheep-jeongmul-origami-01.jpg",
    "seol-jogakbo-window-01.jpg": "seol-hanji-jogakbo-01.jpg",
    "sheep-hanji-brass-01.jpg": "sheep-hanji-brass-01.jpg",
    "seol-landscape-sunrisesea-01.jpg": "seol-jeongmul-sunrisesea-01.jpg",
    "redsheep-lantern-glow-01.jpg": "redsheep-jeongmul-sheeplantern-01.jpg",
    "seol-drawn-hanbok-01.jpg": "seol-drawn-hanbok-01.jpg",
    "sheep-drawn-sunrise-01.jpg": "sheep-drawn-sunrise-01.jpg",
    "seol-sumuk-crane-01.jpg": "seol-drawn-inkcrane-01.jpg",
    "redsheep-riso-tangerine-01.jpg": "redsheep-drawn-retro-01.jpg",
    "seol-hanji-pear-01.jpg": "seol-hanji-yugifruit-01.jpg",
    "sheep-felt-yarn-01.jpg": "sheep-jeongmul-feltyarn-01.jpg",
    "seol-landscape-hanokroof-01.jpg": "seol-jeongmul-hanokroof-01.jpg",
    "redsheep-porcelain-navy-01.jpg": "redsheep-jeongmul-porcelain-01.jpg",
    "seol-drawn-sunrise-01.jpg": "seol-drawn-sunrise-01.jpg",
    "sheep-modern-origami-01.jpg": "sheep-jeongmul-origami-01.jpg",
    "seol-hanji-lantern-01.jpg": "seol-hanji-chorong-01.jpg",
    "redsheep-embroidery-silk-01.jpg": "redsheep-hanji-embroidery-01.jpg",
    "seol-sumuk-magpie-01.jpg": "seol-drawn-inkmagpie-01.jpg",
    "sheep-hanji-tangerine-01.jpg": "sheep-hanji-tangerine-01.jpg",
    "seol-drawn-tangerine-01.jpg": "seol-drawn-tangerinebasket-01.jpg",
    "redsheep-sunrise-silhouette-01.jpg": "redsheep-drawn-sunrise-01.jpg",
    "sheep-sumuk-mother-01.jpg": "sheep-drawn-inkmother-01.jpg",
    "redsheep-kawaii-flock-01.jpg": "redsheep-drawn-flock-01.jpg",
    "sheep-drawn-tteokguk-01.jpg": "sheep-drawn-tteokguk-01.jpg",
    "redsheep-ink-vermilion-01.jpg": "redsheep-drawn-vermilion-01.jpg",
    "redsheep-felt-charm-01.jpg": "redsheep-jeongmul-charm-01.jpg"
}

def main(zips):
    found = {}
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                if name in MAP: found[name] = zf.read(name)
    missing = sorted(set(MAP) - set(found))
    if missing: raise SystemExit("zip에 없는 파일:\n" + "\n".join(missing))
    for name, data in found.items():
        if data[:3] != b"\xff\xd8\xff": raise SystemExit(f"JPG가 아님: {name}")
        (OUT / MAP[name]).write_bytes(data)
    print(f"{len(found)}장을 {OUT} 에 넣었습니다.")

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    main(sys.argv[1:])

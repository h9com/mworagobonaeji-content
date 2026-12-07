"""배경 130장 제작 목록(shot list) v2를 만든다. 기준: 디자인 가이드 v2 "배경 스타일 규칙".

출력: src/images/shotlist.yaml (원본), src/images/shotlist.csv (엑셀용, UTF-8 BOM)
- 따뜻함 테마: Tripo 정물 실사풍 렌더 (소품은 Text-to-3D로 하나씩, 장면 배치 후 렌더)
- 격식 테마: 한지·두성지를 직접 촬영 (Tripo 아님)
- 가벼움 테마: 배경 파일 없음
메타 필드 이름은 기술 설계 v1(textArea·textColor·shadow·sub) + theme + style(배경 계열) + holiday(명절 묶음).
style: jeongmul(담백 정물) · hanji(한지·전통) · flower(꽃·자연) · landscape(풍경) · ink(수묵담채) · color(모던 컬러) · paper(격식 종이, 계열 칩에는 안 나옴)
holiday: seol · chuseok (설·추석 배경 전부. 담백 정물 40장 + 명절 고급판 20장. 나머지는 필드 없음)
계열 70장의 원본은 디자인방 design/style-families-holiday.csv 를 src/images/ 에 복사한 것.
"""
import csv, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "images"
TAIL = ("realistic proportions, physically based materials, natural surface detail, muted natural colors, "
        "no text, no letters, no numbers, no logo, no stamp, no characters, no people, no animals")
SET = {
    "linen": "on a plain oatmeal linen tablecloth against a plain warm-white hanji paper wall",
    "wood": "on a light oak wooden tabletop against a plain warm-white plaster wall",
    "window": "on a wooden windowsill with a sheer linen curtain",
    "garden": "in a small quiet Korean courtyard with a low stone wall",
    "night": "on a dark walnut table by a window at night",
}
LIGHT = "soft natural window light from the left, gentle soft shadows, camera 20 degrees above eye level, vertical 4:5 framing"
COMP = {
    "bottom": "Subject placed in the upper 60% of the frame. The bottom 30% shows only the plain surface with nothing on it. Bottom-right corner empty.",
    "top": "Subject placed in the lower 60% of the frame. The top 30% shows only the plain wall with nothing on it. Bottom-right corner empty.",
}
T, B = "top", "bottom"
# (pack, occasion, prefix, subject, 장수, textArea 순환, setting, 장면, 소품(Text-to-3D 단위), tone, sub, 기본문구들)
PLAN = [
  # 오늘의 카드 30 (앱 내장, 따뜻함)
  ("today","daily","today-mon","coffee",1,[B],"window","a white porcelain cup of coffee on a saucer in morning light",["a white porcelain coffee cup on a saucer"],"dark",["morning","monday"],["monday.01"]),
  ("today","daily","today-mon","plant",1,[T],"wood","a small potted green plant in a terracotta pot",["a small green plant in a terracotta pot"],"dark",["morning","monday"],["monday.02"]),
  ("today","daily","today-mon","teapot",1,[B],"linen","a simple ceramic teapot and one cup on a wooden tray",["a simple ceramic teapot","a small ceramic teacup","a small wooden tray"],"dark",["morning","monday"],["monday.03"]),
  ("today","daily","today-tue","mandarins",1,[B],"wood","a shallow white bowl of fresh mandarins with leaves",["a shallow white ceramic bowl","a mandarin orange with two leaves"],"dark",["morning","tuesday"],["tuesday.01"]),
  ("today","daily","today-tue","tulip",1,[T],"wood","a single white tulip in a clear glass vase",["a single white tulip in a clear glass vase"],"dark",["morning","tuesday"],["tuesday.02"]),
  ("today","daily","today-tue","greentea",1,[B],"linen","a celadon cup of green tea with light steam",["a celadon teacup with green tea"],"dark",["morning","tuesday"],["tuesday.03"]),
  ("today","daily","today-wed","apples",1,[B],"wood","a small woven basket of red apples",["a small woven basket","a red apple"],"dark",["morning","wednesday"],["wednesday.01"]),
  ("today","daily","today-wed","curtain",1,[T],"window","morning light through a sheer linen curtain onto a small potted herb",["a small potted herb"],"dark",["morning","wednesday"],["wednesday.02"]),
  ("today","daily","today-wed","moonjar",1,[B],"wood","a Korean white porcelain moon jar on a low wooden shelf",["a Korean white porcelain moon jar, slightly uneven glaze"],"dark",["morning","wednesday"],["wednesday.03"]),
  ("today","daily","today-thu","pitcher",1,[T],"linen","a ceramic pitcher holding a few dried flowers",["a matte ceramic pitcher","a small bunch of dried flowers"],"dark",["morning","thursday"],["thursday.01"]),
  ("today","daily","today-thu","coffee-cookie",1,[B],"wood","a cup of coffee and a small plate with one cookie",["a ceramic coffee cup","a small plate with a butter cookie"],"dark",["morning","thursday"],["thursday.02"]),
  ("today","daily","today-thu","grapes",1,[B],"linen","a bunch of green grapes on a white plate",["a bunch of green grapes on a white plate"],"dark",["morning","thursday"],["thursday.03"]),
  ("today","daily","today-fri","sunflower",1,[T],"wood","a single sunflower in a clear glass bottle",["a single sunflower in a clear glass bottle"],"dark",["morning","friday"],["friday.01"]),
  ("today","daily","today-fri","twocups",1,[B],"linen","two teacups side by side on a wooden tray",["a small ceramic teacup","a small wooden tray"],"dark",["morning","friday"],["friday.02"]),
  ("today","daily","today-fri","daisies",1,[B],"wood","a small bouquet of white daisies wrapped in plain kraft paper",["a small bouquet of white daisies wrapped in plain kraft paper"],"dark",["morning","friday"],["friday.03"]),
  ("today","daily","today-sat","picnic",1,[T],"garden","a woven picnic basket on a linen cloth on the grass",["a woven picnic basket","a folded linen cloth"],"dark",["morning","saturday","weekend"],["saturday.01"]),
  ("today","daily","today-sat","strawberries",1,[B],"wood","a white bowl of fresh strawberries",["a white bowl of strawberries"],"dark",["morning","saturday","weekend"],["saturday.02"]),
  ("today","daily","today-sat","lemontree",1,[T],"window","a small potted lemon tree by the window",["a small potted lemon tree with a few lemons"],"dark",["morning","saturday","weekend"],["saturday.03"]),
  ("today","daily","today-sun","blanket",1,[B],"wood","a teapot beside a folded knitted blanket on a wooden bench",["a ceramic teapot","a folded knitted wool blanket"],"dark",["morning","sunday","weekend"],["sunday.01"]),
  ("today","daily","today-sun","sweetpotato",1,[B],"linen","a plate of steamed Korean sweet potatoes",["a plate of steamed sweet potatoes"],"dark",["morning","sunday","weekend"],["sunday.02"]),
  ("today","daily","today-sun","courtyard",1,[T],"garden","a persimmon tree beside the low stone wall of a quiet courtyard",["a small persimmon tree","a low stone wall section"],"dark",["morning","sunday","weekend"],["sunday.03"]),
  ("today","daily","today-spring","cherry",1,[T],"wood","a branch of cherry blossoms in a white vase",["a cherry blossom branch in a white ceramic vase"],"dark",["morning","spring"],["spring.01"]),
  ("today","daily","today-spring","forsythia",1,[B],"linen","forsythia branches in a glass jar",["forsythia branches in a glass jar"],"dark",["morning","spring"],["spring.02"]),
  ("today","daily","today-summer","watermelon",1,[B],"wood","half a watermelon on a wooden cutting board",["half a watermelon","a wooden cutting board"],"dark",["morning","summer","hot"],["summer.01"]),
  ("today","daily","today-summer","icedtea",1,[B],"linen","a glass of iced tea with mint leaves",["a glass of iced tea with ice cubes and mint"],"dark",["morning","summer","hot"],["summer.02"]),
  ("today","daily","today-autumn","persimmon",1,[B],"linen","a persimmon branch with two ripe persimmons lying on linen",["a short persimmon branch with two ripe persimmons and dry leaves"],"dark",["morning","autumn"],["autumn.01"]),
  ("today","daily","today-autumn","chestnuts",1,[B],"wood","a white bowl of roasted chestnuts",["a white bowl of chestnuts"],"dark",["morning","autumn"],["autumn.02"]),
  ("today","daily","today-winter","yujacha",1,[B],"wood","a steaming cup of Korean citron tea",["a glass cup of citron tea with steam"],"dark",["morning","winter","cold"],["winter.02","cold.01"]),
  ("today","daily","today-winter","frost",1,[T],"window","a frosted window with a small lit candle on the sill",["a small white pillar candle"],"dark",["morning","winter","snow"],["winter.01","snow.01"]),
  ("today","daily","today-rain","raindrops",1,[T],"window","raindrops on the window glass and a celadon cup on the sill",["a celadon teacup"],"dark",["morning","rain"],["rain.01","rain.02"]),
  # 설 20
  ("season","seollal","seol","tteokguk",5,[B,T],"linen","a brass bowl of Korean rice cake soup with sliced rice cakes, with brass spoon and chopsticks",["a brass bowl of Korean rice cake soup with sliced rice cakes","a brass spoon and chopsticks"],"dark",["seollal","tteokguk"],["즐거운 설 보내세요","새해 복 많이 받으세요"]),
  ("season","seollal","seol","bojagi",5,[B,T],"wood","a gift wrapped in a folded Korean wrapping cloth in muted indigo",["a box wrapped in a Korean bojagi cloth in muted indigo, tied knot on top"],"dark",["seollal","gift"],["새해 복 많이 받으세요","넉넉하고 따뜻한 설 되세요"]),
  ("season","seollal","seol","plum",4,[B,T],"wood","a thin plum blossom branch in a white moon jar",["a thin plum blossom branch with a few white flowers","a Korean white porcelain moon jar"],"dark",["seollal","plum"],["새해 복 많이 받으세요"]),
  ("season","seollal","seol","soban",3,[B],"linen","a small round Korean wooden tray table with a teacup",["a small round Korean wooden soban table","a celadon teacup"],"dark",["seollal"],["즐거운 설 보내세요"]),
  ("season","seollal","seol","yut",3,[B],"linen","four wooden yut sticks laid on a straw mat",["a wooden yut stick","a small straw mat"],"dark",["seollal"],["가족과 함께 즐거운 설 보내세요"]),
  # 추석 20
  ("season","chuseok","chuseok","songpyeon",5,[B,T],"linen","a wooden plate of half-moon shaped Korean rice cakes with pine needles",["a wooden plate of half-moon shaped Korean rice cakes with pine needles"],"dark",["chuseok","songpyeon"],["풍성한 한가위 보내세요","넉넉한 추석 보내세요"]),
  ("season","chuseok","chuseok","persimmon",5,[B,T],"wood","a persimmon branch with ripe persimmons in a ceramic vase",["a persimmon tree branch with three ripe persimmons and dry leaves","a tall matte ceramic vase"],"dark",["chuseok","persimmon"],["풍성한 한가위 보내세요"]),
  ("season","chuseok","chuseok","moonjar",4,[B],"night","a white moon jar lit by soft moonlight from the window",["a Korean white porcelain moon jar, slightly uneven glaze"],"light",["chuseok","full_moon"],["보름달처럼 환한 추석 되세요"]),
  ("season","chuseok","chuseok","harvest",3,[B],"linen","a brass bowl of chestnuts, jujubes and Korean pears",["a brass bowl","a Korean pear","a few dried jujubes","a few chestnuts"],"dark",["chuseok","harvest"],["넉넉한 추석 보내세요"]),
  ("season","chuseok","chuseok","bojagi",3,[B],"wood","a gift wrapped in a muted ochre Korean wrapping cloth",["a box wrapped in a Korean bojagi cloth in muted ochre, tied knot on top"],"dark",["chuseok","gift"],["감사한 마음 담아 추석 인사드려요"]),
  # 새해 15
  ("season","new_year","newyear","plum",4,[B,T],"wood","a plum blossom branch in a slim white vase in early morning light",["a thin plum blossom branch with a few white flowers in a slim white vase"],"dark",["new_year","plum"],["새해 복 많이 받으세요","희망찬 새해 되세요"]),
  ("season","new_year","newyear","tea",4,[B],"linen","a celadon cup of tea in clear morning light",["a celadon teacup on a wooden saucer"],"dark",["new_year","tea"],["새해 복 많이 받으세요","올해도 건강하고 행복하세요"]),
  ("season","new_year","newyear","pine",4,[T,B],"wood","a small pine branch in a white porcelain bowl of water",["a small pine branch","a white porcelain bowl"],"dark",["new_year","pine"],["희망찬 새해 되세요"]),
  ("season","new_year","newyear","apples",3,[B],"linen","three red apples on a white plate",["a red apple","a white ceramic plate"],"dark",["new_year"],["올 한 해 좋은 일만 가득하세요"]),
  # 생일·축하·안부 15
  ("event","birthday","bday","cake",3,[B],"wood","a small round white cake with a single thin candle",["a small round white cream cake with one thin candle"],"dark",["cake"],["생일 축하해요","생신 축하드려요"]),
  ("event","birthday","bday","bouquet",2,[B],"linen","a hand-tied bouquet of seasonal flowers in plain paper",["a hand-tied bouquet of seasonal flowers wrapped in plain paper"],"dark",["flower"],["생일 축하해요"]),
  ("event","wedding","wedding","peony",3,[B],"linen","a bouquet of white peonies and greenery",["a bouquet of white peonies with greenery"],"dark",["wedding","flower"],["결혼 진심으로 축하드려요"]),
  ("event","promotion","promo","orchid",2,[B],"wood","a potted white orchid in a plain ceramic pot",["a white phalaenopsis orchid in a plain white ceramic pot"],"dark",["promotion","flower"],["승진 축하드려요"]),
  ("event","get_well","getwell","tea",3,[B],"window","a celadon cup of warm tea beside a small potted plant",["a celadon teacup","a small potted green plant"],"dark",["get_well","tea"],["얼른 나으세요","푹 쉬고 빨리 회복하세요"]),
  ("event","thanks","thanks","flower",2,[B],"wood","a single flower stem in a small glass bottle",["a single ranunculus stem in a small glass bottle"],"dark",["thanks","flower"],["진심으로 감사드려요"]),
  # 어버이날 10
  ("season","parents_day","parents","carnations",5,[B,T],"linen","a small bunch of red carnations wrapped in plain paper",["a small bunch of red carnations wrapped in plain paper"],"dark",["carnation"],["늘 감사하고 사랑해요","오래오래 건강하세요"]),
  ("season","parents_day","parents","pot",3,[B],"wood","a red carnation plant in a small ceramic pot",["a red carnation plant in a small ceramic pot"],"dark",["carnation"],["어버이날 감사드려요"]),
  ("season","parents_day","parents","envelope",2,[B],"linen","a red carnation laid beside a plain blank envelope",["a single red carnation","a plain blank cream envelope"],"dark",["carnation","card"],["늘 감사해요"]),
  # 연말 10
  ("season","year_end","yearend","candle",4,[B],"night","a lit candle by a window with falling snow outside",["a white pillar candle, lit"],"light",["year_end","snow"],["한 해 동안 고마웠어요","따뜻한 연말 보내세요"]),
  ("season","year_end","yearend","tea",3,[B],"wood","a steaming cup of tea on a knitted coaster",["a ceramic mug of tea with steam","a knitted wool coaster"],"dark",["year_end","tea"],["따뜻한 연말 보내세요"]),
  ("season","christmas","yearend","pinecone",3,[B],"linen","a small pine branch with two pinecones",["a small pine branch","a pinecone"],"dark",["christmas","year_end"],["따뜻한 성탄 보내세요"]),
]
PAPER = [("ivory hanji with visible fibers", 4), ("smooth white Doosung paper", 3), ("warm grey textured paper", 3)]

USE_TAGS = {"봄": "spring", "초여름": "summer", "여름": "summer", "가을": "autumn", "겨울": "winter", "장마": "rain",
    "비 오는 날": "rain", "아침": "morning", "차": "tea", "감사": "thanks", "선물": "gift", "새해": "new_year", "밤": "evening",
    "저녁": "evening", "안부": "long_time", "응원": "cheer", "위로": "cheer", "생신": "birthday", "장수": "birthday",
    "어버이날": "carnation", "주말": "weekend", "축하": "flower", "풍요": "harvest", "아무 날": "any", "설날": "seollal", "추석": "chuseok"}
METHOD = {"jeongmul": "tripo", "hanji": "tripo", "color": "tripo", "flower": "image2d", "landscape": "image2d", "ink": "image2d"}

def family_rows():
    rows = []
    with open(OUT / "style-families-holiday.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            pack, style, use = r["묶음"], r["계열"], r["쓰임"]
            assert style in METHOD, style
            tags = [USE_TAGS[u] for u in use.split("·")]
            row = {"file": r["파일명"].removesuffix(".png"), "pack": "season" if pack in ("seol", "chuseok") else "today",
                   "occasion": {"seol": "seollal", "chuseok": "chuseok"}.get(pack, "daily"), "theme": "warm",
                   "style": style, "method": METHOD[style], "textArea": r["글자자리"], "textColor": r["글자색"],
                   "shadow": r["글자색"].upper() == "#FFFFFF", "sub": tags, "defaultText": "", "props3d": [], "scene": r["프롬프트"]}
            if pack in ("seol", "chuseok"): row["holiday"] = pack
            rows.append(row)
    return rows

def daily_text(ref, texts):
    k, n = ref.split("."); return texts[k][n]

def main():
    texts = yaml.safe_load((ROOT/"src/daily/texts.yaml").read_text(encoding="utf-8"))["texts"]
    rows = []
    for (pack, occ, prefix, subj, count, areas, setting, scene, props, tone, sub, dts) in PLAN:
        for i in range(count):
            area = areas[i % len(areas)]
            ref = dts[i % len(dts)]
            rows.append({
                "file": f"{prefix}-{subj}-{i+1:02d}", "pack": pack, "occasion": occ, "theme": "warm", "style": "jeongmul", "method": "tripo",
                "textArea": area, "textColor": "#1C1C1E" if tone == "dark" else "#FFFFFF", "shadow": tone == "light",
                "sub": sub, "defaultText": daily_text(ref, texts) if pack == "today" else ref,
                "props3d": [f"{p}, {TAIL}" for p in props],
                "scene": f"{scene}, {SET[setting]}. {LIGHT}. {COMP[area]} {TAIL}",
            })
    for desc, count in PAPER:
        for i in range(count):
            n = sum(1 for r in rows if r["pack"] == "paper") + 1
            rows.append({
                "file": f"paper-{desc.split()[1] if desc.startswith('smooth') else desc.split()[0]}-{n:02d}".replace("ivory","hanji"),
                "pack": "paper", "occasion": "any", "theme": "formal", "style": "paper", "method": "photo",
                "textArea": "top", "textColor": "#1C1C1E", "shadow": False, "sub": ["paper"], "defaultText": "",
                "props3d": [], "scene": f"실물 촬영: {desc}. 자연광, 정면, 그림자 없이, 종이가 화면 전체를 채우게. 1080×1350으로 자르기",
            })
    assert len(rows) == 130, len(rows)
    for r in rows:
        if r["occasion"] in ("seollal", "chuseok"): r["holiday"] = "seol" if r["occasion"] == "seollal" else "chuseok"
    rows += family_rows()
    assert len(rows) == 200, len(rows)
    assert len({r["file"] for r in rows}) == 200
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"shotlist.yaml").write_text("# 자동 생성: scripts/make_shotlist.py 를 고친 뒤 다시 실행하세요.\n" +
        yaml.safe_dump({"shots": rows}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    with open(OUT/"shotlist.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["순번","파일명","묶음","날","테마","계열","명절","제작","글자자리","글자색","태그","기본문구","Tripo 소품(Text-to-3D, 하나씩)","장면 배치·렌더 지시 (2D 생성 시 프롬프트로도 사용)"])
        for n, r in enumerate(rows, 1):
            w.writerow([n, r["file"]+".png", r["pack"], r["occasion"], r["theme"], r["style"], r.get("holiday",""), r["method"], r["textArea"], r["textColor"],
                        " ".join(r["sub"]), r["defaultText"].replace("\n"," / "), " | ".join(r["props3d"]), r["scene"]])
    from collections import Counter
    print(len(rows), Counter(r["style"] for r in rows), Counter(r.get("holiday") for r in rows), Counter(r["method"] for r in rows))

if __name__ == "__main__":
    main()

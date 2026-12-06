# 초안: 디자인 재검토(주 사용자 40대) 끝나면 스타일·캐릭터를 맞춰 다시 생성합니다.
"""배경 150장 촬영 목록(shot list)을 만든다.

출력: src/images/shotlist.yaml (원본), src/images/shotlist.csv (엑셀용, UTF-8 BOM)
각 줄 = Tripo에서 만들 배경 한 장. 파일명·글자 자리·캐릭터·프롬프트·기본 문구까지.
배분은 디자인 가이드 v1 "배경 150장 배분" 표를 따른다.
"""
import csv, sys, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "images"

STYLE = ("matte clay toy material, soft rounded shapes, soft pastel colors, "
         "warm ivory and persimmon orange and navy accents, soft top lighting, simple, "
         "no text, no letters, no numbers, no logo, no watermark")
COMP = {
    "top": ("vertical 4:5 portrait image, 1080x1350. The top 30% of the image is calm empty "
            "background (plain sky or soft wall) with no objects. Main subject sits in the lower "
            "middle. Bottom-right corner kept plain."),
    "bottom": ("vertical 4:5 portrait image, 1080x1350. The bottom 30% of the image is a calm plain "
               "surface (soft ground or tabletop) with no objects. Main subject sits in the upper "
               "middle. Bottom-right corner kept plain."),
}
CHAR = {
    "banga": "a cute chubby round magpie mascot with navy-black head and back, white round belly, small orange beak, pink blush cheeks, wearing a small persimmon-orange knitted scarf",
    "banga_quiet": "a cute chubby round magpie mascot with navy-black head and back, white round belly, small orange beak, calm gentle expression, no scarf",
    "bokshil": "a cute round cream-colored puppy mascot with short floppy light-brown ears and pink blush cheeks",
    "both": "a cute chubby round magpie mascot with a persimmon-orange knitted scarf and a cute round cream-colored puppy mascot side by side",
    "pair": "two cute chubby round magpie mascots side by side, one with a tiny navy bow tie and one with a tiny white veil",
    None: None,
}
BG = ["warm ivory background", "pale sky-blue background", "soft peach background",
      "light mint background", "pale lavender dawn background"]

# (pack, occasion, prefix, subject, 장수, textArea 순환, character, scene, props, tone, subTags, defaultTexts)
T, B = "top", "bottom"
PLAN = [
  # ── 매일 인사 30 (앱 내장) ──
  ("daily","daily","daily-mon","sunrise",1,[T],"banga","{c} waving one wing on a small round hill at sunrise","round hills, rising sun","dark",["morning","monday"],["monday.01"]),
  ("daily","daily","daily-mon","tea",1,[T],None,"a small round teacup with gentle steam on a saucer next to a tiny potted plant on a windowsill in morning light","teacup, potted plant","dark",["morning","monday"],["monday.02"]),
  ("daily","daily","daily-mon","walk",1,[B],"both","{c} walking together on a little path toward the morning sun","path, sun","dark",["morning","monday"],["monday.03"]),
  ("daily","daily","daily-tue","watering",1,[T],"banga","{c} watering a small pot of round pastel flowers with a tiny watering can","flower pot, watering can","dark",["morning","tuesday"],["tuesday.01"]),
  ("daily","daily","daily-tue","tray",1,[T],None,"a small wooden tray with a teacup and one ripe round persimmon","tray, teacup, persimmon","dark",["morning","tuesday"],["tuesday.02"]),
  ("daily","daily","daily-tue","stretch",1,[B],"bokshil","{c} stretching happily on a round cushion in a sunbeam","cushion","dark",["morning","tuesday"],["tuesday.03"]),
  ("daily","daily","daily-wed","fence",1,[T],"banga","{c} sitting on a short wooden fence post under fluffy round clouds","fence post, clouds","dark",["morning","wednesday"],["wednesday.01"]),
  ("daily","daily","daily-wed","tree",1,[T],None,"a small round hill with a single round tree at sunrise","hill, tree, sun","dark",["morning","wednesday"],["wednesday.02"]),
  ("daily","daily","daily-wed","card",1,[B],"banga","{c} holding a small blank greeting card with both wings, smiling","blank card","dark",["morning","wednesday"],["wednesday.03"]),
  ("daily","daily","daily-thu","letter",1,[T],"banga","{c} flying gently while carrying a small blank envelope in its beak","envelope","dark",["morning","thursday"],["thursday.01"]),
  ("daily","daily","daily-thu","window",1,[T],None,"a round window with soft morning light and a small green plant on the sill","window, plant","dark",["morning","thursday"],["thursday.02"]),
  ("daily","daily","daily-thu","ball",1,[B],"bokshil","{c} playing with a small persimmon-orange ball on soft grass","ball, grass","dark",["morning","thursday"],["thursday.03"]),
  ("daily","daily","daily-fri","dance",1,[T],"both","{c} dancing happily with small round confetti dots around them","confetti dots","dark",["morning","friday"],["friday.01"]),
  ("daily","daily","daily-fri","vase",1,[T],None,"a small round vase with a bouquet of pastel round flowers","vase, flowers","dark",["morning","friday"],["friday.02"]),
  ("daily","daily","daily-fri","sun",1,[B],"banga","{c} smiling with eyes closed in front of a big soft morning sun","sun","dark",["morning","friday"],["friday.03"]),
  ("daily","daily","daily-sat","picnic",1,[T],"bokshil","{c} sitting on a checkered picnic mat with a small basket on a grassy hill","picnic mat, basket","dark",["morning","saturday","weekend"],["saturday.01"]),
  ("daily","daily","daily-sat","house",1,[T],None,"a small round house with a chimney puffing a little smoke and a tiny garden","house, garden","dark",["morning","saturday","weekend"],["saturday.02"]),
  ("daily","daily","daily-sat","cushion",1,[B],"banga","{c} relaxing on a round floor cushion with a teacup beside it","floor cushion, teacup","dark",["morning","saturday","weekend"],["saturday.03"]),
  ("daily","daily","daily-sun","nap",1,[T],"both","{c} napping peacefully together on a soft blanket in a sunbeam","blanket","dark",["morning","sunday","weekend"],["sunday.01"]),
  ("daily","daily","daily-sun","village",1,[T],None,"a tiny diorama village of round houses on gentle hills in morning light","houses, hills","dark",["morning","sunday","weekend"],["sunday.02"]),
  ("daily","daily","daily-sun","teapot",1,[B],None,"a round teapot and two small cups on a low wooden table","teapot, cups, low table","dark",["morning","sunday","weekend"],["sunday.03"]),
  ("daily","daily","daily-spring","plum",1,[T],"banga","{c} perched on a short plum blossom branch with pink round flowers","plum blossom branch","dark",["morning","spring"],["spring.01"]),
  ("daily","daily","daily-spring","hill",1,[B],"bokshil","{c} sitting on a hill of yellow and pink spring flowers","flower hill","dark",["morning","spring"],["spring.02"]),
  ("daily","daily","daily-summer","parasol",1,[T],"banga","{c} sitting under a small parasol next to a slice of watermelon","parasol, watermelon slice","dark",["morning","summer","hot"],["summer.01","hot.01"]),
  ("daily","daily","daily-summer","sea",1,[T],None,"a small round diorama of a calm blue sea with a tiny boat and a soft sun","sea, boat","dark",["morning","summer"],["summer.02"]),
  ("daily","daily","daily-autumn","persimmon",1,[T],"banga","{c} perched on a branch with two ripe round persimmons","persimmon branch","dark",["morning","autumn"],["autumn.01"]),
  ("daily","daily","daily-autumn","leaves",1,[B],"bokshil","{c} playing in falling round maple leaves","maple leaves","dark",["morning","autumn"],["autumn.02"]),
  ("daily","daily","daily-winter","snowman",1,[T],"banga","{c} standing in soft snow next to a tiny round snowman","snow, snowman","dark",["morning","winter","snow","cold"],["winter.01","snow.02","cold.01"]),
  ("daily","daily","daily-winter","tea",1,[B],None,"a steaming teacup beside a frosty round window with snowflakes outside","teacup, frosty window","dark",["morning","winter","cold"],["winter.02","cold.01"]),
  ("daily","daily","daily-rain","umbrella",1,[T],"banga","{c} holding a small navy umbrella with soft raindrops and little puddles","umbrella, raindrops","dark",["morning","rain"],["rain.01","rain.02"]),
  # ── 새해 20 ──
  ("season","new_year","newyear","sunrise",4,[T,B],None,"a big soft sunrise over layered round hills and calm sea","sunrise, hills","dark",["new_year","sunrise"],["새해 복 많이 받으세요","희망찬 새해 맞으세요"]),
  ("season","new_year","newyear","bow",4,[T,B],"banga","{c} bowing politely with eyes closed in front of a rising sun","rising sun","dark",["new_year","bow"],["새해 복 많이 받으세요","새해에도 건강하고 행복하세요"]),
  ("season","new_year","newyear","pouch",4,[T,B],None,"a round traditional Korean silk lucky pouch with a gold drawstring, persimmon orange with navy trim","lucky pouch","dark",["new_year","lucky_pouch"],["새해 복 많이 받으세요","올 한 해 좋은 일만 가득하세요"]),
  ("season","new_year","newyear","card",2,[T,B],"banga","{c} holding a small blank greeting card with a plum blossom on it","blank card, plum blossom","dark",["new_year","card"],["새해 복 많이 받으세요"]),
  ("season","new_year","newyear","plum",2,[T,B],None,"a short plum blossom branch in front of a soft rising sun","plum branch, sun","dark",["new_year","sunrise"],["희망찬 새해 맞으세요"]),
  ("season","new_year","newyear","pine",2,[T,B],None,"a small round pine tree on a rock with a soft morning sun","pine tree, rock","dark",["new_year","sunrise"],["새해에도 건강하고 행복하세요"]),
  ("season","new_year","newyear","pouch-dog",2,[T,B],"bokshil","{c} holding a round persimmon-orange lucky pouch","lucky pouch","dark",["new_year","lucky_pouch"],["새해 복 많이 받으세요"]),
  # ── 설 25 ──
  ("season","seollal","seol","tteokguk",5,[T,B],None,"a white ceramic bowl of Korean rice cake soup with sliced rice cakes and egg garnish on a small wooden tray","rice cake soup bowl, tray","dark",["seollal","tteokguk"],["즐거운 설 명절 보내세요","새해 복 많이 받으세요","따뜻하고 넉넉한 설 되세요"]),
  ("season","seollal","seol","bow",5,[T,B],"banga","{c} doing a deep New Year's bow on a small floor cushion","floor cushion","dark",["seollal","bow"],["새해 복 많이 받으세요","즐거운 설 명절 보내세요"]),
  ("season","seollal","seol","saekdong",3,[T,B],None,"a soft fabric pattern of colorful Korean rainbow stripes (saekdong) folded with a small lucky pouch","striped fabric, lucky pouch","dark",["seollal","lucky_pouch"],["온 가족 웃음 가득한 설 보내세요"]),
  ("season","seollal","seol","kite",4,[T,B],"banga","{c} flying a small rectangular Korean kite with a round hole in the middle in a clear winter sky","kite","dark",["seollal"],["새해 복 많이 받으세요","즐거운 설 명절 보내세요"]),
  ("season","seollal","seol","pouch",4,[T,B],"banga","{c} hugging a round persimmon-orange lucky pouch","lucky pouch","dark",["seollal","lucky_pouch"],["새해 복 많이 받으세요"]),
  ("season","seollal","seol","yut",4,[T,B],"bokshil","{c} next to four round wooden yut sticks on a soft mat","yut sticks, mat","dark",["seollal"],["온 가족 웃음 가득한 설 보내세요","즐거운 설 명절 보내세요"]),
  # ── 어버이날 15 ──
  ("season","parents_day","parents","carnation",5,[T],None,"a small woven basket of red and pink carnations","carnation basket","dark",["carnation"],["늘 감사하고 사랑합니다","오래오래 건강하세요"]),
  ("season","parents_day","parents","banga-flower",4,[T],"banga","{c} holding a single red carnation with both wings, eyes closed happily","carnation","dark",["carnation"],["낳아 주시고 길러 주셔서 감사합니다","늘 감사하고 사랑합니다"]),
  ("season","parents_day","parents","card",3,[T],"banga","{c} holding a small blank card with a carnation drawing","blank card, carnation","dark",["carnation","card"],["오래오래 건강하세요"]),
  ("season","parents_day","parents","dog-flower",3,[T],"bokshil","{c} sitting with a red carnation in its mouth","carnation","dark",["carnation"],["늘 감사하고 사랑합니다"]),
  # ── 추석 25 ──
  ("season","chuseok","chuseok","songpyeon",6,[T,B],None,"a plate of half-moon shaped Korean rice cakes in pastel colors with pine needles","songpyeon plate","dark",["chuseok","songpyeon"],["풍성한 한가위 보내세요","넉넉하고 행복한 추석 보내세요"]),
  ("season","chuseok","chuseok","moon",6,[T,B],None,"a big glowing full moon over soft round hills at night","full moon, hills","light",["chuseok","full_moon"],["보름달처럼 환한 추석 되세요","풍성한 한가위 보내세요"]),
  ("season","chuseok","chuseok","persimmon",5,[T,B],None,"a branch with ripe round persimmons and leaves","persimmon branch","dark",["chuseok","persimmon"],["넉넉하고 행복한 추석 보내세요"]),
  ("season","chuseok","chuseok","banga-moon",4,[T,B],"banga","{c} bowing toward a big full moon","full moon","light",["chuseok","full_moon","bow"],["즐거운 한가위 되세요","보름달처럼 환한 추석 되세요"]),
  ("season","chuseok","chuseok","harvest",4,[T,B],"bokshil","{c} beside a small basket of chestnuts, jujubes and round pears","harvest basket","dark",["chuseok"],["풍성한 한가위 보내세요"]),
  # ── 연말 15 ──
  ("season","year_end","yearend","village",4,[B],None,"a tiny snowy village of round houses with warm lit windows","snowy houses","light",["year_end","snow"],["따뜻한 연말 보내세요","한 해 동안 수고 많으셨어요"]),
  ("season","year_end","yearend","tea",4,[B],None,"a steaming teacup with a knitted persimmon-orange coaster and small snowflakes around","teacup, coaster","dark",["year_end","tea"],["따뜻한 연말 보내세요","좋은 일로 한 해 마무리하세요"]),
  ("season","christmas","yearend","stars",3,[B],None,"a navy night sky with soft round stars over a small snowy hill","stars, snowy hill","light",["christmas","star","snow"],["메리 크리스마스","따뜻하고 행복한 성탄 보내세요"]),
  ("season","year_end","yearend","banga-snow",4,[B],"banga","{c} catching falling snowflakes with a happy face","snowflakes","dark",["year_end","snow"],["한 해 동안 수고 많으셨어요","따뜻한 연말 보내세요"]),
  # ── 생신·결혼·안부 20 ──
  ("event","birthday","bday","cake",4,[T],None,"a small round cake with cream and one candle on a plate","cake","dark",["cake"],["생신 축하드립니다","생일 축하해요","오래오래 건강하세요"]),
  ("event","birthday","bday","banga-cake",1,[T],"banga","{c} smiling with eyes closed next to a small round cake","cake","dark",["cake","smile"],["생일 축하해요"]),
  ("event","wedding","wedding","pair",3,[T],"pair","{c} under a small arch of white flowers","flower arch","dark",["wedding"],["결혼을 진심으로 축하드립니다","두 분의 앞날을 응원합니다"]),
  ("event","thanks","thanks","bouquet",3,[T],None,"a small round bouquet of pastel flowers tied with a persimmon ribbon","bouquet","dark",["thanks","flower"],["진심으로 감사드립니다","늘 고맙습니다"]),
  ("event","get_well","getwell","quiet",3,[T],"banga_quiet","{c} sitting calmly next to a steaming teacup and a small green plant","teacup, plant","dark",["get_well","quiet","tea"],["얼른 나으세요","푹 쉬시고 빨리 회복하세요"]),
  ("event","thanks","thanks","bow",3,[T],"banga","{c} bowing politely while holding a small flower","flower","dark",["thanks","bow"],["진심으로 감사드립니다"]),
  ("event","cheer","cheer","sunrise",3,[T],"banga","{c} raising both wings cheerfully toward a rising sun","rising sun","dark",["cheer","sunrise"],["늘 응원합니다","힘내세요, 잘될 거예요"]),
]

def daily_text(ref):
    texts = yaml.safe_load((ROOT/"src/daily/texts.yaml").read_text(encoding="utf-8"))["texts"]
    k, n = ref.split(".")
    return texts[k][n]

rows = []
for (pack, occ, prefix, subj, count, areas, char, scene, props, tone, sub, texts) in PLAN:
    for i in range(count):
        area = areas[i % len(areas)]
        c = CHAR[char]
        sc = scene.format(c=c) if c else scene
        bg = BG[i % len(BG)] if tone == "dark" else "deep navy night background"
        stem = f"{prefix}-{subj}-{i+1:02d}"
        t = texts[i % len(texts)]
        default = daily_text(t) if pack == "daily" else t
        rows.append({
            "file": stem, "pack": pack, "occasion": occ, "textArea": area, "textTone": tone,
            "character": char or "none", "sub": sub, "defaultText": default,
            "props": props,
            "prompt": f"{sc}, {bg}. {COMP[area]} {STYLE}",
        })

assert len(rows) == 150, len(rows)
assert len({r['file'] for r in rows}) == 150
OUT.mkdir(parents=True, exist_ok=True)
(OUT/"shotlist.yaml").write_text(
    "# 자동 생성: scripts/make_shotlist.py 를 고친 뒤 다시 실행하세요.\n" +
    yaml.safe_dump({"shots": rows}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
with open(OUT/"shotlist.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["순번","파일명","묶음","날","글자자리","글자색","캐릭터","태그","기본문구","소품(3D 따로 생성)","Tripo 프롬프트"])
    for n, r in enumerate(rows, 1):
        w.writerow([n, r["file"]+".png", r["pack"], r["occasion"], r["textArea"], r["textTone"], r["character"],
                    " ".join(r["sub"]), r["defaultText"].replace("\n"," / "), r["props"], r["prompt"]])
from collections import Counter
print(Counter(r["pack"] for r in rows), Counter(r["occasion"] for r in rows))

"""새 문구를 날 파일 끝 번호 뒤에 덧붙인다(기존 번호·ID는 그대로).
사용: python3 scripts/add_phrases.py <날 id> <추가할 YAML>
추가 YAML 형식: { <관계 id>: [ {tone: polite, text: "..."}, ... ] }  text에 {name}을 넣지 않으면 앞에 "{name} "을 붙인다.
"""
import re, sys, pathlib, yaml
ROOT = pathlib.Path(__file__).resolve().parent.parent

def main(occ, add_path):
    p = ROOT / "src" / "phrases" / f"{occ}.yaml"
    lines = p.read_text(encoding="utf-8").rstrip("\n").split("\n")
    add = yaml.safe_load(pathlib.Path(add_path).read_text(encoding="utf-8"))
    for rel, items in add.items():
        if f"  {rel}:" not in lines:
            lines.append(f"  {rel}:")
        s = lines.index(f"  {rel}:"); e = s + 1
        while e < len(lines) and lines[e].startswith("    "): e += 1
        nums = [int(m.group(1)) for l in lines[s+1:e] if (m := re.match(r'\s+"(\d+)"', l))]
        n = max(nums, default=0)
        new = []
        for it in items:
            n += 1
            text = it["text"].strip()
            if not text.startswith("{name}"): text = "{name} " + text
            esc = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            new.append(f'    "{n:02d}": {{ tone: {it["tone"]}, text: "{esc}" }}')
        lines[e:e] = new
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

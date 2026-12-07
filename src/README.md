# 콘텐츠 원본 (src/)

사람이 편집하는 원본입니다. 앱은 이 파일을 읽지 않고, 빌드 결과인 `public/v1/` JSON·WebP만 읽습니다.

| 폴더 | 내용 |
|---|---|
| `phrases/_relations.yaml` | 받는 사람 관계 10개 (누구에게) |
| `phrases/_occasions.yaml` | 날·상황 16개 (어떤 날) |
| `phrases/<날>.yaml` | 관계별 문구. ID = `ph_<날>_<관계>_<번호>` |
| `phrases/_tips.yaml` | 예절 한 줄 |
| `phrases/_sayings.yaml` | 사자성어·속담·고전 구절 (참고용, 아직 빌드 안 함) |
| `daily/texts.yaml` | 매일 인사 카드 기본 문구 |
| `seasons/calendar-plan.yaml` | 시즌팩 달력 |
| `images/shotlist.*` | 배경 제작 목록 (초안) |

## 문구 규칙
1. **직접 쓴 문장만.** 다른 앱·블로그·카드 문구를 복사해 고치지 않습니다. 시·가사·책 구절·성경·불경 번역문 금지.
2. 속담·사자성어는 자유롭게. 고전 구절은 저자 사후 70년이 지난 원문만 직접 번역하고 `_sayings.yaml`에 출처를 적습니다.
3. `{name}`은 문장 맨 앞 + 공백 한 칸에만. `{name}`을 지워도 문장이 자연스러워야 합니다.
4. 카드에 얹는 문구는 최소 글자 크기(56px)에서 3줄 안. 한 줄 17자 안팎. 빌드가 넘치는 문구를 경고합니다.
5. 조문·부고 답례는 문구 전용(이미지 없음). 느낌표·물결표·이모지 금지.
6. **번호는 바꾸지 않습니다.** 즐겨찾기가 ID로 저장되므로, 문구를 고칠 땐 같은 번호에서 글만 바꾸고, 지울 땐 번호를 비워 두고 새 문구는 다음 번호로.

## 빌드
```
pip install pyyaml
python3 scripts/build_phrases.py          # 검증 + public/v1/packs/phrases.json 생성
python3 scripts/build_phrases.py --check  # 검증만
```

## 배경·팩·달력 (개발방 파이프라인)

| 파일 | 내용 |
|---|---|
| `images/*.png·jpg·webp` | 배경 원본 1080×1350. 빌드가 WebP로 바꾸고 내용 해시 파일명으로 게시 |
| `fonts/` | 카드 글씨체(다운로드형) 원본 TTF + `OFL-<파일이름>.txt`. 수정하지 않은 OFL 글꼴만. 앱이 파일 이름·sha256으로 받는다. |
| `images.yaml` | 배경 메타: `id, file, theme(warm\|formal), textArea(top\|bottom), textColor(#1C1C1E\|#FFFFFF) 또는 textTone(dark\|light), shadow?, style(jeongmul\|drawn\|flower\|hanji), holiday?(seol\|chuseok\|xmas\|yearend\|newyear\|dongji), sub[], defaultText?` |
| `daily/YYYY-MM.yaml` | 날짜별 오늘의 카드 (이미지 id 목록) |
| `seasons/<팩 id>.yaml` | 시즌팩: `activeFrom, activeTo, images[]` |
| `calendar/<연도>.json` | 천문연 특일 정보. Actions "달력 데이터 받기"가 PR로 갱신 (손으로 고치지 않음) |

전체 빌드: `pip install pyyaml pillow && python3 scripts/build.py` → 문구(`build_phrases.py`)까지 한 번에 돌고 `public/`을 만듭니다.

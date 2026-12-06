# 원본 (사람이 편집)

- `images/` : 배경 원본(PNG/JPG/WebP, 1080×1350). 파일명 `묶음-세부-번호` (예: `seol-tteokguk-03.png`)
- `images.yaml` : 배경마다 메타 정보 (textZone, textTone, tags 등)
- `daily/YYYY-MM.yaml` : 날짜별 오늘의 3장
- `seasons/<id>.yaml` : 시즌팩 (설·추석 등)
- `phrases/*.yaml` : 관계 × 날 문구, 예절 한 줄

push하면 Actions가 검증 → WebP 변환 → JSON 생성 → GitHub Pages 배포를 합니다.

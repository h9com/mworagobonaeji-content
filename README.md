# mworagobonaeji-content

"뭐라고보내지" 앱이 내려받는 콘텐츠(문구 JSON, 배경 WebP, 달력)와 개인정보처리방침을 GitHub Pages로 게시하는 저장소입니다.

- 게시 주소: `https://h9com.github.io/mworagobonaeji-content/`
- 앱이 처음 읽는 파일: `v1/manifest.json`
- 개인정보처리방침: `privacy.html`

## 구조

```
src/          사람이 편집하는 원본 (src/README.md 참고)
  images/     배경 원본 1080×1350
  images.yaml 배경 메타 (textZone, textTone, tags, hasCharacter)
  daily/      날짜별 오늘의 3장
  seasons/    시즌팩
  phrases/    관계 × 날 문구, 예절 한 줄
  calendar/   천문연 특일 정보 (Actions가 PR로 갱신)
site/         루트에 그대로 올라가는 정적 파일 (privacy.html)
scripts/      build.py(검증·변환), fetch_calendar.py(천문연 API)
public/       빌드 결과 (커밋하지 않음, Actions가 생성)
```

## 작업 순서

1. `src/`를 고쳐서 push (또는 PR).
2. Actions "콘텐츠 검증·배포"가 검증 → WebP 변환 → `public/v1/*.json` 생성. main이면 Pages에 배포.
3. 앱은 하루 1회 `manifest.json`을 확인하고 바뀐 팩만 받습니다.
4. 바뀐 내용은 `src/changelog.yaml` 맨 위에 항목을 더해 적습니다(version +1). manifest의 `contentVersion`·`changelog`로 나가서 앱 설정의 업데이트 내역에 보입니다.

로컬 확인: `pip install pyyaml pillow && python3 scripts/build.py`

## 처음 한 번 설정 (저장소 주인)

- Settings › Pages › Build and deployment › Source: **GitHub Actions**
- Settings › Secrets and variables › Actions › New repository secret: `DATA_GO_KR_KEY` (공공데이터포털 일반 인증키 Decoding)
- Settings › Actions › General › Workflow permissions: **Allow GitHub Actions to create and approve pull requests** 체크 (달력 갱신 PR용)

## 검증 규칙

- 배경 1080×1350, WebP 150KB 이하, textZone `top|bottom`, textTone `dark|light`
- 조문 이미지는 만들지 않음 (문구만)
- 문구 자리표시자는 `{name}`만 허용
- 팩이 가리키는 이미지 id는 모두 `images.yaml`에 있어야 함

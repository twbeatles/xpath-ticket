# Changelog

## Unreleased

`multi-ticket-main` 2026-12 실측 덤프·계약(`dom_dumps/2026-12-19`, `SITE_DOM_CATALOG`,
`SITE_LIVE_VERIFICATION_20261219`)을 XPath 찾기 전용으로 반영했습니다. 자동 실행·예약·결제 기능은 건드리지 않았습니다.

### 사용자 기능
- 사이트 프리셋 4종을 실측 계약으로 교체했습니다(NOL react 달력·SVG 좌석·`EntCalendar` 날짜, Melon 예매 버튼·`dateSelect_`·`gd` 등급행·`volume_` 수량, YES24 팝업 날짜·`div[name='tk']` 가용 좌석·이미지맵, Ticketlink 상품 페이지 범위).
- XPath 템플릿에 실측 패턴 13개를 추가하고 결제 템플릿을 찾기 전용으로 명시했습니다.
- 옵티마이저가 해시 접미사 클래스 prefix 매칭, `aria`·`title`·`grade` 안정 속성, 숨은 입력 제외, 자손 텍스트 대응을 합니다.

### 문서
- 실측 근거·검증 수치·한계를 `docs/SITE_XPATH_CATALOG.md`에 정리했습니다.
- `config/xpath_config_20251211.json`(미참조 구샘플)을 삭제하고 현행 프리셋에서 재생성한 `config/xpath_config_sample.json`으로 교체했습니다.

## v4.5 - 2026-10-10

`PROJECT_AUDIT.md`(v4.4 기준) 후속 감사에서 확인한 항목을 반영한 릴리즈입니다.

### 사용자 기능
- **클릭 테스트 확인 절차**를 추가했습니다. 실클릭 전에 예매·결제 등 상태 변경 가능성을 안내하고, 클릭 성공 후 창/프레임 목록을 갱신합니다.
- **자동 저장 및 복구**를 추가했습니다. 항목 추가·수정·삭제·Undo/Redo 시 `~/.xpath_explorer/autosave.json`에 스냅샷을 남기고, 미저장 상태로 끝난 세션이 있으면 다음 시작 때 복원을 제안합니다. 명시적 저장·열기·새 설정 시 스냅샷을 지웁니다.
- **쿠키 도구가 활성 엔진 공용**이 되었습니다. Selenium이 꺼져 있고 Playwright가 켜져 있으면 Playwright 세션에서 저장·주입·삭제합니다.
- 시나리오 **재시도 상한 10회**를 추가했습니다(대기는 기존 60초 유지).

### 수정
- Playwright만 연결된 상태에서 시나리오를 실행하면 빈 결과로 "완료"되던 문제를 고쳤습니다. 요구 엔진이 꺼져 있으면 실패 사유를 명시하고, 팝업/창 전환 액션은 Selenium 전용임을 분명히 했습니다.
- v4.3 이전 `ai_config.json`에 남은 평문 API 키를 첫 로드 때 파일에서 자동 파기합니다. 파일 키는 사용하지 않으며 환경변수를 사용하세요.
- 쿠키 저장이 백업(`.bak`) 파일을 남기지 않습니다.
- 내보내기(CSV/Python/JS), DOM HTM 리포트, DOM 분석 번들(.zip), 시나리오·매크로 저장을 원자적 쓰기로 바꿨습니다.
- Diff 항목 분석 시작 전에 드라이버 바쁨 가드를 확인합니다. Diff 항목 분석은 Selenium 연결이 필요합니다.
- OpenAI 호출에 명시적 타임아웃(30초)을 두었습니다.
- 설정 저장 기본 파일명에서 경로 문자(`/ \ : * ? " < > |`)를 제거합니다.
- 앱 버전 상수를 v4.5로 맞췄습니다(문서는 v4.4인데 상수가 v4.3에 머물러 있었습니다).

## v4.4 - 2026-09-25

### 사용자 기능
- 편집기에 **클릭 테스트** 버튼을 추가했습니다. 입력된 XPath 요소를 실제 브라우저에서 직접 클릭해 보고, 실패 시 원인을 결과창에 표시합니다 (Selenium 스크롤·ActionChains 폴백 / Playwright 공용).
- 스캔 결과의 전체 XPath를 잘림 없이 복사합니다. 개별 `사용`은 편집기 입력과 동시에 클립보드에 복사하고, `스캔 XPath 모두 복사`로 전체 목록을 한 번에 복사합니다.
- 스캔 XPath 생성식이 `data-testid`·`placeholder`·`aria-label`·`type`·`class`까지 활용해 바로 쓸 수 있는 구체적인 XPath를 만듭니다.
- **DOM 분석 번들(.zip)** 저장을 추가했습니다. 보고서 HTM + manifest.json + 문서별 원본 HTML을 묶어 추후 재분석에 활용할 수 있습니다 (Selenium/Playwright 공용).

### 수정
- 자동 탐색 스캔 JS의 따옴표 토큰 오류로 모든 프레임 스캔이 V8 SyntaxError로 실패하던 문제를 고쳤습니다. 내비게이션 중인 프레임 하나가 전체 스캔을 죽이지 않도록 프레임 단위로 격리했습니다.
- 요소 선택기(picker) 주입 스크립트의 따옴표 토큰·CSS 이스케이프 오류로 주입이 조용히 실패하던 문제를 고쳤습니다.
- Selenium 클릭 경로를 추가하고 요소 탐색 실패 시 짧게 재시도하도록 했습니다.

## v4.3 - 2026-08-21

기능 감사(`PROJECT_AUDIT.md`)에서 확인한 사용자 기능·보안·안정성 이슈를 반영한 릴리즈입니다.

### 사용자 기능
- 오버레이 모드가 실제로 동작합니다. 기본값은 켜짐이며, 끄면 페이지 클릭이 전달됩니다.
- 종료/설정 열기/새 설정/프리셋 전환 시 저장하지 않은 XPath 목록을 확인합니다.
- Playwright로 스캔한 항목은 Playwright 세션이 살아 있으면 그 엔진으로 검증·하이라이트·미리보기합니다.
- Undo/Redo 한도를 문서와 UI에 최대 50단계로 명시합니다.

### 보안
- AI API 키는 `ai_config.json`에 저장하지 않습니다. 환경변수가 파일에 남은 키보다 우선합니다.
- 쿠키 저장 전 경고, 현재 페이지 도메인과 맞는 쿠키만 주입, `sameSite` 호환 처리, 원자적 쓰기.
- Picker 툴팁 HTML 이스케이프, CSV 수식 주입 방지, `javascript:`/`data:` URL 거부.

### 안정성
- 라이브 미리보기 워커가 이전 작업을 기다린 뒤 다시 시작합니다.
- 피커/검증/배치/시나리오가 같은 브라우저 드라이버를 동시에 쓰지 않습니다.
- 시나리오 wait/popup 대기 상한 60초.
- 설정 파일 `items`가 리스트가 아니면 로드를 실패시킵니다.
- QSettings 식별자를 `XPathExplorer`로 통일하고, 구 `MyCompany` 값을 한 번 이관합니다.

### 개발
- `xpath_explorer/browser/engine_router.py`, `tools/csv_safety.py`, `core/url_safety.py`, `core/cookie_safety.py`, `core/config_state.py`, `workers/driver_guard.py` 추가.
- 관련 단위 테스트와 문서 동기화 점검 보강.

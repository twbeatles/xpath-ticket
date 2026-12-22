# 사이트 XPath 카탈로그 — 실측 기반 찾기 전용 (2026-12)

이 프로그램은 매크로를 실행하지 않습니다. 아래 계약은 요소를 찾아 검증·복사하는
돕기용이며, 클릭·예약·결제·캡차 풀이 자동화는 범위 밖입니다.

## 근거 자료

- 참조 저장소: `C:\twbeatles-repos\multi-ticket-main`
- 실측 덤프: `dom_dumps/2026-12-19/` (매니페스트 `manifest.json`, 13건)
- 계약 문서: `docs/SITE_DOM_CATALOG_20261102.md`,
  `docs/SITE_LIVE_VERIFICATION_20261219.md`,
  `docs/MELON_YES24_DOM_DUMP_20261221.md`,
  `docs/YES24_POPUP_STRUCTURE_20260317.md`
- 2026-12-21 덤프는 git 제외 경로라 이 작업대에 없습니다. 12-21 내용은 요약
  문서로만 반영했고, 덤프 확보 후 재대조가 필요합니다.

## 사이트별 핵심 계약

### NOL (인터파크, `nol.yanolja.com`)

| 단계 | XPath (찾기용) | 주의 |
|---|---|---|
| 예매 버튼 | `//main//button[normalize-space()='예매하기']` | 2개 매칭 가능 |
| 예매 버튼 alt | `//button[contains(@class,'bg-fill-primary-main') ...]` | 구 `joint-button` 클래스는 소멸 확인 |
| 활성 날짜 | `//button[contains(@class,'react-calendar__tile') and not(@disabled) and .//abbr[@aria-label]]` | `abbr aria-label='YYYY년 M월 D일'`, 월 이동은 `navigation__label` |
| 회차 | `//button[.//time[@datetime]]` | `data-is-selected` 확인 |
| 좌석 블록 | `//*[local-name()='g'][starts-with(@id,'seat_block_')]` | 해시 접미사 무시 |
| 가용 좌석 | `//*[local-name()='circle'][contains(@class,'seatSvg') and not(contains(@class,'disabled'))]` | 불가 `fill=#edeff3`, 색 비의존 |
| 일정변경 날짜 | `//button[contains(@class,'EntCalendar_dateButton') and not(@disabled)]` | 연·월은 `h3.EntCalendar_month` 합성 (12-21 구조, 덤프 미보유) |
| 확인 가드 | `... not(ancestor::*[contains(@class,'ModalNonCancelable')])` | `확인하고 예매하기` 자동 확인 금지 |

### Melon (`ticket.melon.com`)

| 단계 | XPath (찾기용) | 주의 |
|---|---|---|
| 예매 버튼 | `//*[@id='ticketReservation_Btn']` | 덤프 1건 확인 |
| 안내 닫기 | `//a[contains(@class,'btn_layerpopup_close')]` | 1계정 1대기열 레이어, 덤프 8건 |
| 날짜 | `//li[starts-with(@id,'dateSelect_')]` | 캘린더 모드는 `button.ticketCalendarBtn` + `calendar_SelectId_YYYYMMDD` 폴백 |
| 프레임 | `//iframe[@id='oneStopFrame']` | 팝업은 `window.open` (확장 탭 그룹에 안 보임) |
| 등급행 | `//tr[starts-with(@id,'gd')]` | `divGradeSummary`/`partSeatGrade` 공용 |
| 좌석 후보 | `//*[local-name()='rect'][not(@fill='#DDDDDD') and not(@fill='none')]` | 배경 `none` 제외, 선택은 `stroke-width` 확인, 색 비의존 |
| 수량 | `//select[starts-with(@id,'volume_')]` | DP 코드 달라도 첫 항목 폴백 |
| 결제 | `//*[@id='btnFinalPayment']` | 찾기 전용, 클릭·결제 금지 |

### YES24 (`ticket.yes24.com`)

| 단계 | XPath (찾기용) | 주의 |
|---|---|---|
| 예매 버튼 | `//a[contains(@class,'rn-bb03')]` | 반드시 상품 페이지 클릭 경유 (직접 팝업 URL은 알림 후 차단) |
| 팝업 날짜 | `//*[@id='calendar']//td[contains(@class,'term') or contains(@class,'select')]//a[contains(@onclick,'fdc_CalDateClick')]` | 공연 없음 `td` 제외, `id/title/onclick` full-date 매칭 |
| 회차 | `//*[@id='PerfPlayTime']//a[contains(@onclick,'ChangePlayTime')] \| //*[@id='ulTime']//li` | 빈 `ulTime`은 정상 (로드 대기) |
| 좌석 버튼 | `//*[@id='btnSeatSelect']` | IMG, visible 대기 필수 |
| 가용 좌석 | `//*[@id='divSeatArray']//div[@name='tk' and @title and @grade and not(contains(@class,'s13'))]` | 일부 `s13`도 `title` 보유, `grade` null 필터 필수 |
| 개요 구역 | `//map//area[contains(@href,'ChangeBlock')]` | 덤프 href 마스킹됨, 라이브 기록 기준 유지 |
| 확정 | `//img[contains(@class,'booking')]` | 찾기용 |

### Ticketlink (`www.ticketlink.co.kr`, 상품 페이지까지만)

예매 이후 구간은 자동화 접속 감지로 세션 강제 종료되므로 접속하지 않고,
HTML 덤프 오프라인 검증만 합니다.

| 단계 | XPath (찾기용) |
|---|---|
| 예매일 | `//div[contains(@class,'product_reserve_date')]//div[contains(@class,'react-datepicker__day') and @aria-disabled='false']` |
| 회차 | `//button[contains(@class,'product_time_btn')]` |
| 예매하기 | `//a[contains(@class,'btn_primary') and contains(@class,'btn_medium')]` (ghost 제외) |

## 방법론 규칙 (옵티마이저·템플릿 공통)

- 해시 접미사 클래스(`SeatMap_seatSvg__xxx` 등)는 prefix `contains`만 쓰고 전체
  일치는 추천하지 않습니다.
- `type=hidden` 입력(`captchaEncStr` 등)은 찾기 대상에서 제외합니다.
- 좌석 색상은 공연마다 바뀌므로 색 의존 선택자를 만들지 않습니다.
- 결제 문구는 메뉴 탭(`btn_o_menu` 등)을 제외하고, 찾기 전용으로만 둡니다.
- 날짜는 텍스트만 보지 않고 `id/title/onclick/data-*` full-date로 매칭합니다.
- 캡차는 사용자가 직접 해결합니다. 개인정보 단계(NOL `preorder`, Melon
  `stepDelvy`, YES24 `step04`)는 덤프 저장·값 읽기를 하지 않습니다.

## 검증 증거 (2026-12-22, `dom_dumps/2026-12-19` 대상)

- NOL 상품: `react-calendar__tile` 41, `<time` 2, `bg-fill-primary` 2,
  `joint-button` 0 (Tailwind 전환 확정)
- NOL 좌석(GS): `seat_block_` 1302, `seatSvg` 2582, `SeatRefreshButton` 2
- Melon 상품: `ticketReservation_Btn` 1, `dateSelect_` 3,
  `ticketCalendarBtn` 31, `btn_layerpopup_close` 8
- Melon 블록: `divGradeSummary`·`list_area`·`ez_canvas`·`btnReloadSchedule`·
  `nextTicketSelection` 각 존재 확인
- YES24 상품/step01/구역101: `rncalendar`·`PerfPlayTime`·`ulTime`·
  `btnSeatSelect`·`divSeatArray`·`s13` 199/`booking` 2 확인
- 개요 이미지맵 덤프는 href가 마스킹되어 `ChangeBlock` 미확인 — 라이브 기록
  기준 계약 유지

## 남은 한계

- 12-21 덤프 부재: NOL `EntCalendar_*` 일정변경 레이어, Melon `onestop.htm`
  캡차, YES24 `step05` 가시 판정은 요약 문서 기준이며 덤프 재대조 필요
- NOL 고양 `/step2/detail` 가용 좌석(R2), 인스파이어 자체 가용 회차(R3) 미확인
- 네이버 예약 프리셋은 2024년 기준 그대로이며 실측 대상이 아닙니다

## 유지보수

- 사이트 구조가 바뀌면 `xpath_explorer/core/preset_constants.py`와
  `xpath_explorer/core/template_constants.py`를 먼저 고칩니다.
- `config/xpath_config_sample.json`은 코드에서 재생성합니다.
  (`SiteConfig.from_preset` → `to_dict`, 4개 프리셋 동봉)
- 회귀: `tests/test_optimizer_site_hardening.py`,
  `tests/test_xpath_safety.py`, `tests/test_xpath_template_library.py`

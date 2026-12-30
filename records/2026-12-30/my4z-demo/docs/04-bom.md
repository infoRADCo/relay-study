# 4. 부품과 가격

[← 이전: 위험과 보호 부품](03-risk.md) | [요약으로](../README.md)

2026-12-30에 조사했다. 재고와 가격은 바뀌므로 주문 전에 다시 확인한다. 같은 표는 [bom.csv](../bom.csv)에도 있다.

## 살 금액

| 만들 회로 | 부품 | 배송비 | 합계 |
|---|---|---|---|
| 스위치 확인 | 22,369원 | 8,700원 | **31,069원** |
| 전체 시스템, 필수품 | 39,551원 | 8,700원 | **48,251원** |
| 전체 시스템, 권장품 포함 | 41,663원 | 8,700원 | **50,363원** |

보유한 부품을 뺀 금액이다. DAVC, 센서, 케이블, 진공 장비, 노트북은 넣지 않았다.

## 주문 목록

| 판매처 | 스위치 확인에 필요 | 전체 시스템에 추가 | 배송비 |
|---|---|---|---|
| 영풍산전 | K1 | - | 3,000원 |
| 쿠팡 | X1 | - | 3,000원 |
| 디바이스마트 | FH1, F1, U1, Q1, D3, SW1, TB1\~TB5 | A2, A3, D2, C1, C2, WG1\~WG4 | 2,700원 |

디바이스마트는 한 번에 주문하면 배송비를 한 번만 낸다.

## 전체 부품

금액은 최소 주문 묶음 기준이다. 필요 수량에는 예비품이 들어 있다. "해외 참고"는 해외 판매처의 가격이고, 국내 구매는 infoRAD 견적이 필요하다.

### 센서와 진공

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | 게이지 튜브 (센서) | DV-4, 5, 6 중 A1과 같은 번호 | 1 | 확인 안 됨 | 해외 참고 $112.00 | 필수 | infoRAD 견적 ([해외 참고](https://www.pacifictestandmeasurement.com/teledyne-hastings-dv-6m-vacuum-gauge-tubebr-55-38-p-11696.html)) |
| A1 | DAVC 본체 (센서 리더기) | DAVC-4, 5, 6 중 하나 | 1 | 확인 안 됨 | 해외 참고 $746.20 | 필수 | infoRAD 견적 ([해외 참고](https://www.idealvac.com/en-us/Teledyne-Hastings-Digital-DAVC-6-Vacuum-Gauge-Controller-Torr-for-DV-series-Gauge-Tubes-PN:-DVAC-6-01-04/pp/P1011803)) |
| W1 | DAVC 케이블 | CB-DAVC-1.5m, 15핀 | 1 | 확인 안 됨 | 해외 참고 $178.09 | 필수 | infoRAD 견적 ([해외 참고](https://www.idealvac.com/en-us/Teledyne-Hastings-Digital-AVC-cable-for-DV-4-DV-5-DV-6-Thermocouple-Gauges-Controller-15-Meter-Long-PN:-CB-DAVC-15M/pp/P1011701)) |
| V1 | 진공 피팅과 실링 | 튜브와 챔버 포트 규격에 맞춤 | 1 | 확인 안 됨 | 규격 정한 뒤 | 필수 | - |
| V2 | 진공 펌프와 챔버 | 게이지 범위까지 도달하는 것 | 1 | 확인 안 됨 | 견적 필요 | 필수 | - |

### 노트북 연결

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PC1 | 노트북 | USB-A 포트 2개 | 1 | 확인 안 됨 | 보유품 사용 | 필수 | - |
| A2 | USB-RS232 변환기 | RS232 쪽 단자 사용 (TTL 아님) | 1 | 없음 | 9,900원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=14120456) |
| A3 | USB 디지털 입출력 모듈 | 요청 사양: 24V 입력, 24V 0.1A 이상 출력. 링크 제품은 출력만 있음 | 1 | 없음 | 5,500원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=15588595) |

### 전원과 보호

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| J1 | 24V 전원 어댑터 | DC 24V 1A 이상, 5.5×2.1mm | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=12233751) |
| J2 | DC 잭 단자 변환기 | 5.5×2.1mm 암, 단자 2P | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=12798088) |
| FH1 | 퓨즈 홀더 | 5×20mm 전선형 | 1 | 없음 | 726원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=35327) |
| F1 | 퓨즈 | 5×20mm, 500mA | 3 | 없음 | 363원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=4540) |
| D1 | 역접속 보호 다이오드 | 1N5819 | 2 | 2개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=27) |
| D2 | 과전압 보호 TVS | P6KE30A 단방향 | 2 | 없음 | 1,892원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/search?search_text=P6KE30A) |
| C1 | 전해 커패시터 | 100µF, 50V | 2 | 없음 | 660원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=12211043) |
| C2 | 세라믹 커패시터 | 100nF, 50V | 2 | 없음 | 330원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1399) |

### 릴레이 구동

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| K1 | 릴레이 | Omron MY4ZN DC24V | 1 | 없음 | 13,600원 | 필수 | [영풍산전](https://shopyp.co.kr/product/detail.html?product_no=1600) |
| X1 | 릴레이 소켓 | PYF14A 호환 14핀 | 1 | 없음 | 5,150원 | 필수 | [쿠팡](https://www.coupang.com/vp/products/9831990007?itemId=29449181721&vendorItemId=96358550599) |
| U1 | 포토커플러 | PC817C, DIP-4 | 2 | 없음 | 220원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=3581) |
| Q1 | NPN 트랜지스터 | 2N2222A 계열, 40V | 2 | 없음 | 550원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=3247) |
| D3 | 코일 보호 다이오드 | 1N4007 | 3 | 없음 | 220원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=3011) |
| R1, R4, R5 | 저항 4.7kΩ | 4.7kΩ, 1/2W | 5 | 5개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=983) |
| R2, R3 | 저항 10kΩ | 10kΩ, 1/8W | 4 | 4개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=2133) |
| SW1 | 시험 버튼 | 택트 스위치 6×6mm | 2 | 없음 | 440원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=15959206) |
| LED1 | 녹색 LED | 5mm | 2 | 2개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=3219) |
| LED2 | 적색 LED | 5mm | 2 | 2개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=3218) |

### 배선 재료

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BB1 | 브레드보드 | 830홀 | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1322408) |
| W2 | 점퍼선 | 수-수 | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1321196) |
| W3 | 단선 전선 | 0.6mm 단선, 적·흑·백 | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1153807) |
| TB1\~TB5 | 나사 단자대 | 2P, 5.08mm | 5 | 없음 | 1,100원 | 권장 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=10832973) |
| WG1\~WG4 | 레버형 커넥터 | 4선 결합 | 4 | 없음 | 1,012원 | 권장 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=10911192) |
| E1 | 페룰 단자 | AWG22용 | 10 | 10개 | 0원 | 권장 | - |
| E2 | 수축 튜브 | 2\~5mm 혼합 | 1 | 1개 | 0원 | 권장 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1320936) |

### 공구

| 번호 | 품명 | 사양 | 필요 | 보유 | 살 금액 | 구분 | 구매처 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | 멀티미터 | DC 전압, 저항 | 1 | 1개 | 0원 | 필수 | [다나와 최저가](https://prod.danawa.com/info/?pcode=6245217) |
| T2 | 와이어 스트리퍼 | AWG20\~30 | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=1330597) |
| T3 | 소형 드라이버 | 일자 2.5mm, 십자 | 1 | 1개 | 0원 | 필수 | [디바이스마트](https://www.devicemart.co.kr/goods/view?no=14113331) |
| T4 | 페룰 압착기 | AWG22 포함 | 1 | 1개 | 0원 | 권장 | [쿠팡 해외](https://prod.danawa.com/bridge/go_link_goods.php?cate_c1=57906&cate_c2=59491&cate_c3=0&cate_c4=0&cmpny_c=TP40F&link_prod_c=I26230317913) |

## 확인할 점

- K1은 MY4Z 대신 LED가 들어 있는 MY4ZN으로 골랐다. 핀 배치는 같고 14번이 +다.
- X1은 오므론 정품이 아니라 PYF14A 호환품이다.
- SW1은 정격 전압 표기가 없다. 이 회로에서는 24 V, 약 5 mA가 걸린다.
- D2는 해외 재고라 배송비가 따로 붙는지 확인한다.
- A3는 릴레이 출력만 있는 제품이다. 24 V 입력이 필요하면 다른 제품으로 바꾼다.
- Q1은 제조사마다 다리 순서가 다르다. 데이터시트로 확인한다.

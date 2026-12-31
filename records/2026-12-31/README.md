# 2026-12-31 기록: DV-6 4개를 DAVC-6 한 대로 읽기

진공 센서(DV-6) 4개를 릴레이로 하나씩 골라 리더기(DAVC-6) 한 대로 읽는 시험을 설계했다.

> **현재 상태**: 설계와 계산까지 했다. 구매와 실물 시험은 아직 하지 않았다.

## 결론

**JK-MR-4 2대로 시험할 수 있다.** 회로를 새로 만들지 않고 기성품과 전선으로 연결한다.

```mermaid
flowchart LR
    S["DV-6 4개"] --> R["JK-MR-4 2대<br>센서 고르기"] --> D["DAVC-6<br>압력 읽기"]
    D -- "RS232" --> PC["노트북"]
    PC -- "RS-485" --> R
```

- RS232는 DAVC에만 필요하다. 릴레이는 RS-485로 제어한다.
- 센서선 3가닥 중 5번은 공통으로 두고 3번과 7번만 전환한다. 한 번에 센서 하나만 켠다.

## 살 것

| 품목 | 수량 | 금액 |
|---|---|---|
| [JK-MR-4](https://www.devicemart.co.kr/goods/view?no=12521324) | 2 | 77,000원 |
| [USB-RS232 변환기](https://www.devicemart.co.kr/goods/catalog?code=000400020006) (FTDI, 9핀 수) | 1 | 16,830원 |
| [9핀 단자대 커넥터](https://www.devicemart.co.kr/goods/view?no=14566361) | 1 | 4,180원 |
| **합계** (부가세 포함, 배송비 별도) | | **98,010원** |

USB-RS485 변환기는 [12-28 시험](../2026-12-28/docs/converter.md)에 쓴 것을, 24 V 1 A 어댑터는 보유품을 쓴다. DAVC-6, DV-6 4개, 센서 연장 케이블 4개는 따로 준비한다.

## 정확도 (계산값)

100 mTorr, AWG18 전선 15 m, 4극 릴레이 기준이다.

| 원래 | 릴레이 없음, 보정 후 | 릴레이 있음, 보정 후 |
|---|---|---|
| ±16% | 16.7% | 18.2% |

**가장 큰 위험은 릴레이 접점이다.** 센서 신호는 10 mV 이하로, JK-MR-4 같은 전력용 릴레이에는 너무 약할 수 있다. 고진공에서 30번 전환해 DAVC 출력이 1% 안에서 반복되면 계속 쓰고, 넘으면 MY4ZN-D2를 쓰는 회로로 바꾼다.

## 자세히 보기

| 페이지 | 내용 |
|---|---|
| [1. 시험 회로](https://htmlpreview.github.io/?https://github.com/infoRADCo/relay-study/blob/main/records/2026-12-31/html/01-circuit.html) | 연결도, 회로도, 준비물, 명령 |
| [2. MY4ZN-D2 회로](https://htmlpreview.github.io/?https://github.com/infoRADCo/relay-study/blob/main/records/2026-12-31/html/02-circuit-my4zn.html) | 접점이 불안정할 때의 대안 |
| [3. 모듈 비교](https://htmlpreview.github.io/?https://github.com/infoRADCo/relay-study/blob/main/records/2026-12-31/html/03-modules.html) | 후보, 가격, 고른 이유 |
| [4. 길이와 정확도](https://htmlpreview.github.io/?https://github.com/infoRADCo/relay-study/blob/main/records/2026-12-31/html/04-accuracy.html) | 슬라이더 계산, 수식, 보정 방법 |

페이지가 열리지 않으면 [html](html/) 폴더의 파일을 내려받아 브라우저로 연다.

## 남은 일

- [ ] JK-MR-4의 RS232 단자 모양과 주소 변경 명령을 판매처에 묻는다.
- [ ] 센서 연장 케이블 4개가 있는지 확인한다.
- [ ] DAVC-6의 전원 극성과 히터 구동 방식을 제조사에 확인한다.

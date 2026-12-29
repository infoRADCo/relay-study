# 2026-12-28 NNK RS-485 릴레이 보드 추가 시험

NNK RLY_485_24V_8CH_DCM 보드 1대로 한 시험이다. 질문은 [디스커션 과제 1-2](https://github.com/infoRADCo/relay-study/discussions/2)에 있다.

## 질문별 기록

| 질문 | 기록 | 결과 |
|---|---|---|
| 1. 기능 코드 | [기능 코드 7종](docs/B_function-codes.md) | 01·03·04·05·06·0F·10 모두 정상 |
| 2. 통신속도 | [9600](docs/C2_9600.md) · [38400](docs/C2_38400.md) · [57600](docs/C2_57600.md) · [115200](docs/C2_115200.md) · [9600 응답시간](docs/C1_9600.md) | 네 속도 모두 오류 0건 |
| 2. 컨버터 설정 | [설정 방법과 비교](docs/converter.md) · [115200, 2ms](docs/C2_115200_2ms.md) · [115200, 1ms](docs/C2_115200_1ms.md) · [타이밍도](images/timing_115200_2ms.png) | 16ms → 2ms로 바꾸니 초당 62.5건 → 222.6건 |
| 3. 국번 | [16](docs/D1_ID16.md) · [17](docs/D1_ID17.md) · [32](docs/D1_ID32.md) | 맞춘 국번만 답함 |
| 3. 종단저항 120Ω | [OFF와 ON 비교](docs/C1_9600_120.md) | 짧은 배선, 보드 1대에서는 차이 없음 |
| 4. PC가 멈췄을 때 | [ERR ON](docs/A1.md) · [ERR OFF](docs/A2.md) · [읽기만 보낼 때](docs/A3-1.md) | ERR ON은 약 30초 뒤 모두 꺼짐, OFF는 40초 동안 유지 |
| 5. 전원 다시 켜기 | [ERR ON](docs/A6.md) · [ERR OFF](docs/A6_ERR-OFF.md) | 모두 꺼진 상태로 시작 |
| 6. 잘못된 요청 | [잘못된 요청](docs/E.md) | 답하지 않고 릴레이 상태도 그대로 |

## 폴더

| 폴더 | 내용 |
|---|---|
| [docs](docs/) | 시험별 기록 |
| [images](images/) | 보드 사진, 프로그램 화면, 타이밍도 |
| [logs](logs/) | 전체 통신 기록 (log.csv) |
| [Codes](Codes/) | 시험 프로그램. 마지막 버전은 [v6](Codes/nnk_test_v6_2026-12-28.py) |

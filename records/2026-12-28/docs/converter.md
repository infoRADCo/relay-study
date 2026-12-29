# 2026-12-28 USB 컨버터와 응답 시간 설정 기록

## 사용한 컨버터

![컨버터](../images/converter_photo.jpg)

| 항목 | 값 |
|---|---|
| 제품 | SystemBase Multi-1/USB combo Ver4.1 |
| 최대 통신속도 | 921.6Kbps ([제조사 스펙](https://sysbas.com/serial-to-usb/?idx=55)) |
| 칩 | FTDI (VID 0403, PID 6015) |
| 컨버터 스위치 | 1번 ON(RS485), 2번 OFF(Non-Echo), 3번 OFF, 4번 OFF(RS485 종단저항) |
| PC 포트 | COM9 |

제품 일련번호는 가렸다.

## 바꾼 설정

38400, 57600, 115200에서 최대 처리량이 모두 초당 약 62건이었다. 컨버터가 짧은 답을 최대 16ms 모았다가 PC로 보내기 때문으로 보여, 이 시간을 줄였다.

| 항목 | 바꾸기 전 | 바꾼 뒤 |
|---|---|---|
| 응답 시간 조정 (Latency Timer) | **16ms** | **2ms** |

다른 값은 바꾸지 않았다. FTDI가 1ms는 권하지 않아 2ms로 정했다. ([FTDI 설명](https://www.ftdichip.com/Support/Knowledgebase/settingacustomdefaultlaten.htm))

바꾸는 곳: 장치 관리자 → 포트(COM & LPT) → USB Serial Port(COM9) → 포트 설정 → 고급 → 응답 시간 조정(msec)

바꾸기 전 (16ms)

![바꾸기 전 16ms](../images/converter_16ms.png)

바꾼 뒤 (2ms)

![바꾼 뒤 2ms](../images/converter_2ms.png)

## 결과

115200bps에서 같은 시험(C2)을 설정만 바꿔 세 번 했다.

| 항목 | 16ms | 2ms | 1ms |
|---|---|---|---|
| 응답시간 중앙값 (연속 전송) | 14.1ms | **2.2ms** | 2.2ms |
| 응답시간 95% (연속 전송) | 14.2ms | **4.1ms** | 3.1ms |
| 최대 처리량 | 초당 62.5건 | **초당 222.6건** | 초당 234.9건 |
| 안정적 처리량 (1분) | 초당 50.0건 | **초당 178.1건** | 초당 187.9건 |
| 오류 | 0 / 5,854건 | 0 / 18,120건 | 0 / 18,832건 |
| 기록 | [16ms](C2_115200.md) | [2ms](C2_115200_2ms.md) | [1ms](C2_115200_1ms.md) |

- 16ms에서 2ms로 줄이면 최대 처리량이 약 3.6배가 된다. 초당 약 62건에서 막힌 원인은 보드가 아니라 이 설정이었다.
- 2ms에서 1ms로 줄이면 약 5.5%만 늘어난다. FTDI가 1ms를 권장하지 않으므로 2ms를 쓴다.

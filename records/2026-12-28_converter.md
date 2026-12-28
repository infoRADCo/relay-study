# 2026-12-28 USB 컨버터와 응답 시간 설정 기록

## 사용한 컨버터

![컨버터](2026-12-28_converter_photo.jpg)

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

![바꾸기 전 16ms](2026-12-28_converter_16ms.png)

바꾼 뒤 (2ms)

![바꾼 뒤 2ms](2026-12-28_converter_2ms.png)

## 결과

115200bps에서 최대 처리량 시험(C2)을 다시 할 예정이다. 비교할 값은 16ms일 때의 [초당 62.5건](2026-12-28_C2_115200.md)이다.

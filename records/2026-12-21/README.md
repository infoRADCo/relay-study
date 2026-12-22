# 2026-12-21 Numato 8채널 USB 릴레이 보드 통신 테스트

[과제 1. 릴레이 보드 통신 테스트](../../tasks/01_통신_테스트.md)의 Numato 보드 기록이다.

## 요약

- PC에서 USB로 릴레이를 켜고 끄고 상태를 읽었다. 정상 동작했다.
- 0번 하나, 0번과 3번, 8개 전체를 켜고 멀티미터 부저로 도통을 확인했다. 스위칭은 정상이었다.
- 전원 전압은 5 V 쪽 4.5 V, 12 V 쪽 11 V로 낮게 측정됐다. 멀티미터 교정이 필요하다.

## 보드와 통신 설정

| 항목 | 값 |
|---|---|
| 보드 | Numato Lab USB Relay 8 (8채널) |
| 릴레이 | HF3FF 012-1ZST (코일 12 V) |
| 연결 | USB (가상 시리얼 포트) |
| 포트 | COM3 |
| 프로그램 | [Tera Term](https://teratermproject.github.io/index-en.html) |
| 버전 (`ver`) | 00000008 |
| ID (`id get`) | 00000000 |

## 1. 배선

- 컴퓨터와 릴레이 보드를 USB로 연결했다.
- 릴레이 보드와 12 V SMPS를 연결했다.

![실제 배선](images/05_wiring.jpg)

| 보드 단자 | 연결 |
|---|---|
| USB | 노트북 |
| +12V | SMPS +V |
| G (GND) | SMPS −V |
| +5V | 연결하지 않음 (USB 전원 사용) |

시험 구성도는 아래와 같다. 그림에는 멀티미터가 DC 전압 모드로 되어 있지만, 실제 접점 확인은 부저 도통으로 했다.

![시험 구성도](images/06_test_setup.png)

제조사 연결도 (출처: [Numato Lab](https://numato.com/docs/8-channel-usb-relay-module/)). 그림은 2채널 보드 기준이다.

![제조사 연결도](images/07_numato_connection.png)

## 2. 전원 전압 측정

| 측정 위치 | 표시 전압 | 측정값 |
|---|---|---|
| 릴레이 보드 5 V | 5 V | 4.5 V |
| SMPS 출력 | 12 V | 11 V |

두 값이 모두 표시 전압보다 낮다. 멀티미터를 교정한 뒤 다시 잰다.

| 릴레이 보드 5 V | SMPS 12 V |
|---|---|
| ![보드 5 V 측정](images/03_5v_measure.jpg) | ![SMPS 12 V 측정](images/04_12v_measure.jpg) |

## 3. 터미널 테스트

### 방법

| 순서 | 확인 | 명령 | 정상 응답 |
|---|---|---|---|
| 1 | 접속 | `ver`, `id get` | 버전과 ID가 나온다 |
| 2 | 채널 하나 (0번 예시) | `relay on 0` → `relay read 0` | `on` |
| | | `relay off 0` → `relay read 0` | `off` |
| 3 | 8개 전체 | `relay writeall ff` → `relay readall` | `FF` |
| | | `relay writeall 00` → `relay readall` | `00` |

다른 채널은 숫자 0을 1~7로 바꿔 같은 방법으로 확인한다.

### 보낸 명령과 받은 응답

```
id get
00000000
>relay on 0
>relay read 0
on
>relay off 0
>relay read 0
off
>relay writeall ff
>rea
>relay readall
FF
>relay writeall 00
>relay readall
00
>ver
00000008
>
```

`rea`는 입력 중 잘못 보낸 것이다.

![터미널 테스트 화면](images/01_terminal_basic.png)

## 4. 릴레이 동작 측정

Tera Term 매크로로 릴레이를 켠 뒤 멀티미터 부저(BUZZ)로 도통을 확인했다.

| 매크로 파일 | 동작 |
|---|---|
| `1_relay0_on_60s.ttl` | 0번 켜기 → 60초 → 끄기 |
| `2_relay0_3_on_60s.ttl` | 0번, 3번 켜기 → 60초 → 끄기 |
| `3_all_on_60s.ttl` | 전체 켜기 → 60초 → 끄기 |
| `4_all_off_60s.ttl` | 전체 끄기 → 60초 유지 → 상태 확인 |
| `0_run_all.ttl` | 1~4번을 차례로 실행 (약 4분) |

결과: 부저가 울렸고 스위칭은 정상이었다.

| 0번 켜기 | 0번, 3번 켜기 | 전체 켜기 |
|---|---|---|
| ![0번 켜기](images/08_relay0_on.jpg) | ![0번과 3번 켜기](images/09_relay0_3_on.jpg) | ![전체 켜기](images/10_all_on.jpg) |

매크로를 실행할 때의 명령과 응답:

```
>relay writeall 01
>relay writeall 09
>relay writeall ff
>relay writeall 00
>relay readall
00
>
```

![매크로 실행 화면](images/02_terminal_macro.png)

## 막힌 곳과 남은 일

- [ ] 멀티미터를 교정하고 5 V, 12 V를 다시 잰다.
- [ ] 매크로 파일(`.ttl`)을 이 폴더에 올린다.
- [ ] 릴레이가 켜지고 꺼지는 영상을 올린다.
- [ ] 보드의 기능 표를 정리한다.
- [ ] NNK RLY_485_24V_8CH_DCM 보드의 기록을 올린다.

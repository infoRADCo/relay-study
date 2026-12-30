# MY4Z 진공 릴레이 시스템 LTspice 모델

실물을 조립하기 전에 릴레이 스위치와 보호 회로를 LTspice로 미리 시험한 회로 모델입니다. 진공 센서(DV-6)와 리더기(DAVC-6)가 설정 압력을 감지하면 포토커플러와 트랜지스터를 거쳐 MY4ZN 릴레이를 켭니다.

![전체 회로도](docs/images/02_schematic.png)

## 실행하기

1. [LTspice](https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html)를 설치합니다. 26.2.1에서 확인했습니다.
2. 이 저장소를 내려받아 `MY4Z/v2/02_full_system.asc`를 엽니다.
3. **Alt+R**로 실행하고 `ALARM`과 `NO5` 전선을 클릭합니다.
4. **Ctrl+L**로 로그를 엽니다. `t_on_vac`이 약 2.78이면 정상입니다.

`02_full_system.asc`는 계산에 50초쯤 걸릴 수 있습니다. 빨리 확인하려면 `01_switch_test.asc`를 먼저 엽니다. `.asc`, `.asy`, `.lib` 파일은 같은 폴더에 있어야 합니다.

## 파일

| 파일 | 용도 |
| --- | --- |
| `01_switch_test.asc` | 버튼으로 릴레이만 시험 |
| `02_full_system.asc` | 전원, 센서, 리더기, 릴레이 전체 |
| `03_rs232_link.asc` | 노트북과 리더기의 RS232 통신 |
| `04_fault_D3_reversed.asc` | D3를 거꾸로 꽂은 고장 |
| `05_fault_brown_to_24V.asc` | 갈색선을 +24V에 연결한 고장 |
| `06_sensor_play.asc` | 센서 수식과 파라미터 연습 (`v2`에만 있음) |
| `10_model_check.cir` | 부품 모델과 데이터시트 비교 (`v2`에만 있음) |
| `my4z_models.lib` | 부품 모델 |
| `my_*.asy` | 회로도 기호 |

- `MY4Z/v2/`: 제조사의 DV-6 수식을 넣은 현재 모델입니다. 새로 시험할 때 씁니다.
- `MY4Z/`: 센서 곡선을 가정했던 처음 모델입니다. `docs/results.md`의 캡처를 다시 확인할 때만 씁니다.

## 문서

- [매뉴얼](docs/manual.md): LTspice 소개, 실행, 측정, 값 바꾸기, 고장 진단
- [시스템 모델 설명서](docs/model.md): 회로 구성, 부품별 근거, 가정한 값
- [테스트 결과](docs/results.md): 18개 시험의 캡처와 판정
- [부품 모델 검사 로그](docs/10_model_check_result.txt)

## 결과와 한계

- 정상 동작과 고장 시험 18개가 모두 예상과 같았습니다.
- 퓨즈가 모든 실수를 막지는 못합니다. D3를 거꾸로 꽂으면 퓨즈가 끊어지지 않은 채 Q1이 과열됩니다. 갈색선을 +24V에 연결하면 퓨즈가 끊어지기 전에 A1으로 약 4.3 A가 흐릅니다.
- 시뮬레이션 결과이며 실물로 검증하지 않았습니다. 센서 반응 속도, 릴레이가 붙는 전류, 퓨즈가 끊어지는 시간은 가정한 값입니다.

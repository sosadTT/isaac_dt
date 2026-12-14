# 30×30 프로파일 작업대와 1축 볼스크류

Isaac Sim 4.5에서 볼스크류 레일의 캐리지를 수동으로 이동하거나 자동 왕복할 수 있습니다. ROS 2와 PlotJuggler를 연결하면 목표 위치와 실제 위치, 속도, 추종 오차를 실시간으로 비교할 수 있습니다.

![작업대 위 레일과 파란색 캐리지](results/manual/origin.png)

[왕복 영상](rail_motion.mp4) · [작업대 전체](results/160mm/desk.png) · [왼쪽 위치](results/160mm/left.png) · [오른쪽 위치](results/160mm/right.png) · [커버 장착](results/100mm/left.png)

## 처음 내려받을 때

```bash
gh repo clone sosadTT/isaac_dt ~/isaac_dt
cd ~/isaac_dt
./rail.sh --help
```

- 장면은 `rail.usda`와 `cad.usdc`로 구성됩니다. 원본 STEP 없이도 Isaac Sim에서 `rail.usda`를 열어 조립 구조를 확인할 수 있습니다.
- 수동 이동과 자동 왕복을 실행하려면 [실행 환경](#실행-환경)을 먼저 준비하세요. 실행 스크립트는 NVIDIA GPU를 사용할 수 있는 Docker와 기존 `isaac-sim-4.5` 컨테이너의 사용권 설정을 확인합니다. 그래프를 사용하려면 [ROS 2와 PlotJuggler](#ros-2와-plotjuggler)도 준비하세요.
- `results/`에는 대표 시험 기록과 캡처가 있습니다. 원본 STEP, Docker 이미지, 실행별 임시 폴더와 로그는 저장소에 포함하지 않습니다.

## 수동 이동

`./rail.sh`는 수동 모드로 시작합니다. 파란 캐리지는 중앙 0 mm에서 입력을 기다립니다. 실시간 그래프도 같이 보려면 아래처럼 실행하세요.

```bash
cd ~/isaac_dt
./rail.sh --plot
```

1. Isaac Sim을 재생 상태로 유지합니다. 오른쪽 **Stage**에서 `/World/Axis/Slide`를 선택합니다. 파란 부품을 직접 클릭하면 `P50` 메시가 선택되므로 Stage에서 다시 `Slide`를 선택하세요.
2. **중앙 기준 절대 위치**는 **Property → Drive → Linear → Target Position**에 **m** 단위로 입력합니다. 찾기 어려우면 Property의 검색칸에 `Target Position`을 입력합니다. 숫자 칸을 더블 클릭하거나 Ctrl을 누른 채 클릭한 뒤 값을 입력하고 Enter를 누릅니다. `0.05`는 +50 mm, `-0.04`는 −40 mm, `0`은 중앙입니다.
3. **현재 위치 기준 상대 이동**은 Property 검색칸에 `move`를 입력합니다. **Raw USD Properties**에서 `Move By (mm)`에 부호가 있는 **mm** 값을 입력하고 Enter를 누른 뒤 `Apply Move`를 한 번 체크합니다. 내부 속성명은 `moveByMm`과 `applyMove`입니다. 체크는 자동으로 풀립니다. +50 mm에 정지한 상태에서 `-20`을 적용하면 +30 mm로 이동합니다. 같은 값을 다시 적용할 수도 있습니다. 절대 위치를 다시 보려면 검색어를 지우세요.

+X는 모터 방향입니다. 목표 위치가 **−90~+90 mm**를 벗어나면 직전 유효 목표를 유지합니다. 이동 중 상대 명령을 내리면 그 시점에 측정한 위치가 기준입니다. 별도 제어 창은 만들지 않았습니다. 상대 명령 두 속성은 `run.py`가 실행 중에만 추가하고 기본 Property 편집기에서 조작합니다.

### 수동 이동 속도

기본 수동 모드는 강성 2 N/m, 감쇠 2 N·s/m로 맞춘 기준 동작보다 약 5배 느립니다. 창에서 `Slide → Property → Drive → Linear`의 **Target Velocity**는 0으로 두고 **Target Position**에 위치를 입력하세요. 예를 들어 60 mm는 `0.06`입니다. 정지한 상태에서 같은 거리를 이동할 때 기준 대비 시간 배율에 따라 강성은 배율의 제곱으로, 감쇠는 배율로 나눕니다. 질량은 0.5 kg 그대로입니다.

| 시간 배율 | 강성 (N/m) | 감쇠 (N·s/m) | 이미 PlotJuggler가 열려 있을 때 |
| --- | ---: | ---: | --- |
| 1배 | 2 | 2 | `./rail.sh --ros --manual-slowdown 1` |
| 5배 (기본) | 0.08 | 0.4 | `./rail.sh --ros` |
| 10배 | 0.02 | 0.2 | `./rail.sh --ros --manual-slowdown 10` |

수동 모드의 캐리지에만 절전과 저속 안정화 임계값을 0으로 적용했습니다. 속도가 낮아져도 목표까지 계속 계산하며, 정지점에 가까워질수록 천천히 접근합니다. `--auto`는 기존 궤적을 사용합니다.

## ROS 2와 PlotJuggler

- `--plot`은 ROS 2와 그래프를 함께 실행합니다. **Start Streaming? → Yes**를 선택하고 **Select ROS messages**에서 `/rail/` 토픽 7개가 선택될 때까지 기다린 뒤 **OK**를 누릅니다. 그래프 창을 닫았다면 실행 중인 시뮬레이션은 그대로 두고 다른 터미널에서 `cd ~/isaac_dt && ./plot.sh`를 실행하세요. 그래프가 이미 열려 있다면 다음 실행에서는 `./rail.sh --ros`만 사용하면 됩니다.
- 레이아웃으로 스트리밍을 시작해도 왼쪽 목록에 다른 플러그인 이름이 남아 있을 수 있습니다. **Stop** 버튼이 보이고 그래프의 시간축이 흐르면 이미 연결된 상태입니다. 수동으로 다시 연결할 때는 **ROS2 Topic Subscriber**를 선택한 뒤 **Start**를 누릅니다.
- **Linear rail** 탭의 위쪽 그래프는 주황색 목표와 파란색 PhysX 위치, 가운데는 속도, 아래는 오차(목표 − 위치)입니다. **Acceleration and screw** 탭은 가속도와 환산 RPM·각도를 보여 줍니다. 표시 구간은 왼쪽 **Buffer**에서 바꿀 수 있습니다. [이전 수동 시험 그래프](results/manual/plotjuggler.png)
- `--ros`는 그래프 없이 토픽만 발행합니다. 컨테이너는 네트워크 격리를 유지하고 출력 폴더의 단방향 FIFO를 통해 호스트의 ROS 2 Humble에 연결됩니다. 호스트에서 `ROS_LOCALHOST_ONLY=1`, 기본 도메인 67을 사용합니다. 변경하려면 실행 전 `export RAIL_DOMAIN_ID=원하는번호`를 지정하세요. 외부 구독 터미널에서는 아래처럼 설정합니다.

```bash
cd ~/isaac_dt
source ./ros_env.sh
ros2 topic echo /rail/joint_states --once
```

| 토픽 | 값 |
| --- | --- |
| `/rail/command_mm` · `/rail/position_mm` · `/rail/error_mm` | 목표, PhysX 위치, 추종 오차 (mm) |
| `/rail/velocity_mm_s` · `/rail/acceleration_mm_s2` | PhysX 속도 (mm/s), 속도 차분으로 계산한 가속도 (mm/s²) |
| `/rail/screw_rpm_derived` · `/rail/screw_deg_derived` | 가정한 리드와 캐리지 속도·변위로 계산한 회전수와 누적 각도 |
| `/rail/t_s` · `/rail/joint_states` | 시뮬레이션 경과 시간 (s), Slide 관절 위치 (m) 및 속도 (m/s) |

관절 상태만 `sensor_msgs/msg/JointState`이며 나머지는 `std_msgs/msg/Float64`입니다. 시작 로그의 `physics=`와 시험 결과의 `physics_hz`가 실제 물리 시간 간격의 역수입니다. 현재 환경에서는 60 Hz가 관측됐습니다. 화면은 기존대로 초당 최대 120번의 물리 스텝을 처리하므로 시뮬레이션 시간과 실제 경과 시간은 다를 수 있습니다. PlotJuggler의 가로축은 호스트 수신 시간을 따르므로 렌더링 부하와 일시 정지의 영향을 받습니다. 중계가 늦어지면 물리 계산을 유지하기 위해 일부 샘플을 건너뛸 수 있습니다. `results/run-*/ros_status.json`에서 중계 샘플 수, 마지막 값과 구독자 수를 확인할 수 있습니다. 정확한 시뮬레이션 시간축 분석에는 시험 CSV의 `t_s`를 사용하세요.

이 PC에서는 PlotJuggler와 Qt를 `~/.local/share/isaac-dt/plotjuggler`에 설치했습니다. 같은 Ubuntu 22.04 x86_64 및 ROS 2 Humble 환경에서 다시 설치할 때는 ROS apt 저장소가 설정된 상태에서 `./tools/install_plot.sh`를 실행하세요. `plot.sh`는 일반 PlotJuggler 설정과 분리된 프로필을 사용하며, 이 프로세스에서 온라인 버전 확인과 통계 전송을 차단하도록 설정했습니다.

## 다른 실행 방법

| 확인할 내용 | 명령 |
| --- | --- |
| 기본 수동 모드 | `./rail.sh` |
| 수동 이동과 실시간 그래프 | `./rail.sh --plot` |
| 수동 입력 9개 시험과 기록 | `./rail.sh --test --manual` |
| 기존 자동 왕복 | `./rail.sh --auto` |
| 자동 왕복과 그래프 | `./rail.sh --auto --plot` |
| 작업대 전체 배치 | `./rail.sh --wide` |
| 상부 커버가 장착된 모습 | `./rail.sh --cover` |
| 총 100 mm를 편도 2초에 이동 | `./rail.sh --travel-mm 100 --seconds 2` |
| 스크류 리드를 10 mm/회전으로 가정 | `./rail.sh --lead-mm 10` |
| 창 없이 한 번 왕복하고 결과 저장 | `./rail.sh --test` |
| 뷰포트 캡처 생략 | `./rail.sh --test --no-preview` |

`--travel-mm` 또는 `--seconds`를 지정하면 자동 모드가 됩니다. `--travel-mm`는 편도 총 이동거리입니다. 예를 들어 160을 주면 가이드 중심을 기준으로 −80 mm에서 +80 mm까지 이동한 뒤 원위치로 돌아옵니다. 기본 편도는 화면 재생 기준 3초(360스텝)이며 양 끝에서 정지하도록 5차 곡선으로 위치를 명령합니다. 정지 시간을 포함해 한 주기는 865스텝입니다.

## 실행 환경

호스트에 있는 `nvcr.io/nvidia/isaac-sim:4.5.0` 이미지와 `isaac-sim-4.5` 컨테이너의 기존 사용권 설정을 사용합니다. 매번 별도 컨테이너를 시작하고 종료 시 자동으로 정리합니다. 외부 네트워크는 연결하지 않으며, 프로젝트는 읽기 전용으로 마운트합니다. 호스트의 Isaac Sim 가상환경, 기존 컨테이너와 원본 STEP은 변경하지 않습니다.

GUI는 이 PC의 그래픽 데스크톱에 로그인한 터미널에서 실행합니다. 첫 실행 시 RTX 셰이더 준비로 몇 분이 소요될 수 있습니다. 캐시는 Docker 볼륨 `ahn-rail-45-kit`, `ahn-rail-45-user-cache`, `ahn-rail-45-nv`에 보관합니다.

창이 먼저 뜨면 터미널에서 `[Rail] 수동 제어 준비 완료` 또는 자동 모드의 `[Rail] 화면 렌더링 완료` 메시지를 확인하세요. 이 메시지는 뷰포트에서 세 프레임을 실제로 받은 뒤 표시합니다. 같은 캐시를 쓰는 컨테이너가 이미 실행 중이면 새 실행을 중단하고 기존 컨테이너의 이름과 상태를 표시합니다. 다른 옵션으로 실행하려면 현재 창을 닫고 종료될 때까지 기다리세요. 창을 닫은 뒤에도 실행 중인지 확인하려면 `docker ps --filter volume=ahn-rail-45-kit`을 사용하세요.

`rail.usda`와 `cad.usdc`를 같은 폴더에 두세요. Isaac Sim에서 `rail.usda`를 직접 열면 조립 구조 및 직선 관절을 편집할 수 있습니다. 수동 거리 입력, 자동 궤적 및 스크류 회전은 `run.py`에서 처리하므로 수동 시연에는 `./rail.sh`, 자동 왕복에는 `./rail.sh --auto`를 사용하세요.

## 원본과 좌표계

- 작업대는 `~/Windows_Backup/Desktop/CAD file/CATPart/Profile Desktop/Resfac/260707/Resface_desktop.stp`의 단일 작업대입니다. 프레임은 1,200 × 1,000 mm이고 발을 포함한 상판 높이는 약 923 mm입니다. 상판은 30 × 120 mm 단면 프로파일을 포함합니다.
- 레일은 `~/Downloads/3-axis gantry.stp`의 첫 번째 액추에이터입니다. 다른 두 축과 축간 연결물은 제외했습니다. STEP 이름이 `Rail 400mm`인 부품의 실제 CAD 길이는 265 mm이고 볼스크류 전체 길이는 301 mm입니다. 제품의 정격 스트로크와 리드는 확인이 필요합니다.
- 원본 STEP의 `볼스크류 v1`(P53)은 중앙부 지름 15.85 mm, 길이 270 mm인 매끈한 원통으로 나선 홈이 없습니다. CAD 메시를 그대로 변환하고 회전을 알아보기 쉽게 별도의 주황색 표시선을 붙였습니다.
- STEP에서 분리돼 있던 스크류 브래킷 P50을 축 방향으로 약 120 mm 옮겨 메인 블록 P01의 중심과 맞추고 이동 부품을 한 강체로 구성했습니다. 색상은 부품 식별용입니다. 커버는 내부를 볼 수 있도록 기본으로 숨겼습니다.
- USD 단위는 m, 위쪽은 +Z입니다. 상판 중앙에 가이드 중심을 두고 모터가 +X 쪽에 오도록 배치했습니다. 부품별 이름과 ID는 `parts.json`에서 확인할 수 있습니다.

| USD 경로 | 역할 |
| --- | --- |
| `/World/Desktop` | 작업대 35개 부품 |
| `/World/Axis/Fixed` | 가이드, 고정 브래킷, 모터 등 |
| `/World/Axis/Carriage` | 이동 블록과 파란 브래킷 |
| `/World/Axis/Slide` | PhysX X축 직선 관절과 위치 드라이브 |
| `/World/Axis/Screw` | 볼스크류와 커플링, 회전을 보여 주는 주황색 표시선 |
| `/World/Axis/Cover` | 상부 덮개와 체결 부품 |

## 시험 결과 해석

### 수동 모드

수동 모드에서 60 mm를 지시하고 98%까지 도달한 시각을 비교했습니다. 두 시험은 같은 캐리지와 시간 간격을 사용했습니다. 저속에서 목표 전에 멈추는 현상을 제거하기 위해 기준 시험에도 새 절전 및 안정화 설정을 동일하게 적용했습니다.

| 설정 | 98% 도달 시간 (시뮬레이션) | 최고 속도 | 기록 |
| --- | ---: | ---: | --- |
| 기준, 강성 2와 감쇠 2 | 2.90초 | 43.95 mm/s | [결과](results/manual_speed/reference.json) · [CSV](results/manual_speed/reference.csv) |
| 기본, 강성 0.08과 감쇠 0.4 | 14.57초 | 8.82 mm/s | [결과](results/manual_speed/slow.json) · [CSV](results/manual_speed/slow.csv) |

`./rail.sh --test --manual --no-preview`로 위 기본 시험을 수행할 수 있습니다. 기준 시험은 같은 명령에 `--manual-slowdown 1`을 추가합니다. 두 설정 모두 중앙 유지, +50 mm 절대 이동, −20 mm 상대 이동, 범위 초과 2건 거부, −40 mm 이동, 중앙 복귀, +60 mm 이동, −1 mm 상대 이동의 총 9개 시험을 통과했습니다. 기본 시험은 한 명령당 30초씩 총 270초의 물리 시간을 계산합니다. 그래프 연결 없이 실행하면 빠르게 계산합니다.

기존 7개 시험 기록은 변경 전 버전의 참고용입니다. 당시 CSV의 시간과 가속도는 요청한 120 Hz로 계산했으므로 현재 측정값과 직접 비교하지 마세요. [이전 시험](results/manual/result.json) · [이전 구독 상태](results/manual/ros_status.json) · [원점](results/manual/origin.png) · [+50 mm](results/manual/plus50.png) · [−40 mm](results/manual/minus40.png)

### 자동 모드

RTX 4080 SUPER에서 Isaac Sim 4.5.0 Docker 이미지로 창 없이 실행한 결과입니다. 아래 수치는 모터와 부하를 단순화한 모델에서 얻었습니다.

| 조건 | 시뮬레이션 위치 | 최대 추종 오차 | 정지 오차 | 기록 |
| --- | --- | --- | --- | --- |
| 커버 숨김, 편도 3초, 리드 5 mm/회전 가정 | −80 → +80 → −80 mm | 0.913 mm | 0.001 mm 미만 | [결과](results/160mm/result.json) · [궤적](results/160mm/trajectory.csv) |
| 커버 표시, 편도 2초, 리드 10 mm/회전 가정 | −50 → +50 → −50 mm | 0.856 mm | 0.001 mm 미만 | [결과](results/100mm/result.json) · [궤적](results/100mm/trajectory.csv) |

`--test` 실행마다 `results/run-*` 아래에 `trajectory.csv`와 `result.json`을 남깁니다. `x_mm`은 PhysX에서 읽은 캐리지 위치이고, `command_mm`은 목표 위치입니다. 캡처를 켜면 `desk.png`, `left.png`, `right.png`에 뷰포트 화면도 저장합니다. `--test --record`는 60 fps용 PNG 시퀀스를 추가 저장하므로 디스크 사용량이 커집니다.

새 녹화본은 `tools/preview.sh results/run-실행폴더명`으로 MP4 파일을 만들 수 있습니다. 이 단계는 호스트의 FFmpeg를 사용합니다.

- `max_settled_error_mm`은 양 끝과 복귀 후 정지 위치 오차의 최댓값입니다. `peak_tracking_error_mm`은 움직이는 중까지 포함한 최대 오차입니다.
- 시험 기준은 정지 오차 0.5 mm 미만 또는 이동거리의 5% 미만 중 더 엄격한 값, YZ 이탈 0.05 mm 미만, 회전 0.1° 미만입니다. 관절 한계는 ±90 mm로 임시 설정했습니다. 캡처 모드에서는 세 파일이 서로 다른지도 확인합니다.
- 캐리지는 PhysX 직선 관절로 움직입니다. 질량 0.5 kg, 자동 모드 강성 3,000 N/m, 감쇠 78 N·s/m, 최대 구동력 60 N은 시연용 설정입니다. 충돌은 단순화된 상판, 구동부, 캐리지 형상으로 계산합니다.
- 표시용 스크류 각도는 측정 변위 ÷ 리드 × 360°입니다. 기본 리드 5 mm/회전으로 160 mm 이동 시 32회전입니다. 리드 옵션은 표시 각도를 바꿉니다. 실제 모터 토크, 나사산 접촉, 백래시, 하중에 따른 오차는 모델링하지 않았습니다. 실물 정밀도나 간섭 여부를 보증하는 결과로 사용할 수 없습니다.
- 카메라 센서와 실장비 제어는 제외했습니다. 저장하는 이미지는 Isaac Sim 뷰포트 캡처입니다.

## CAD를 다시 변환할 때

일반 실행에는 변환 패키지가 필요 없습니다. 다시 변환할 때만 별도 Python 3.10 환경에서 `cadquery-ocp==7.7.2`, `usd-core==24.11`, `numpy`를 사용합니다. `python tools/build.py`로 `cad.usdc` 및 부품 목록을 생성하고 `python tools/stage.py`로 `rail.usda`를 재생성합니다. `python tools/check.py`로 메시, 참조, 이동 범위와 축을 확인합니다. 재생성은 해당 출력 파일을 덮어씁니다. 새 조립품에서는 부품 순서와 좌표가 바뀔 수 있으므로 `tools/build.py`의 부품 매핑을 확인하세요.

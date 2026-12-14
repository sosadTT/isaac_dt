# Isaac Sim 4.5 · 1축 볼스크류 레일

30×30 알루미늄 프로파일 작업대 위에서 파란 캐리지를 X축으로 이동하는 시뮬레이션입니다. Isaac Sim의 기본 **Property** 창에서 위치를 지정하고, ROS 2와 PlotJuggler로 위치·속도·추종 오차를 확인할 수 있습니다. 실장비에 명령을 보내지 않습니다.

[설치와 의존성](#실행-준비) · [이미지 설치](#isaac-sim-이미지-설치) · [첫 실행](#첫-실행) · [위치 입력](#위치-입력) · [속도 조절](#속도-조절) · [자동 왕복](#자동-왕복) · [실시간 그래프](#실시간-그래프) · [문제 해결](#문제-해결) · [시험 기록](#시험-기록)

## 빠른 시작

처음 설치한다면 [실행 준비](#실행-준비)를 먼저 확인하세요. 이미 환경이 갖춰진 PC에서는 그래픽 데스크톱의 터미널에서 다음 명령을 실행합니다.

```bash
cd ~/isaac_dt
./rail.sh
```

1. 터미널에 `[Rail] 수동 제어 준비 완료`가 나오면 캐리지가 중앙에서 입력을 기다립니다. 일시 정지 상태라면 왼쪽 **▶ Play**를 누릅니다.
2. 오른쪽 위 **Stage → World → Axis → Slide**를 선택합니다. `Slide`와 `Carriage`는 같은 단계에 있습니다.
3. 오른쪽 아래 **Property → Physics → Drive → Linear**를 펼칩니다. **Target Velocity**는 `0`으로 둡니다.
4. **Target Position** 숫자 칸을 더블 클릭하고 `0.06`을 입력한 뒤 **Enter**를 누릅니다. 캐리지가 중앙에서 모터 쪽으로 60 mm 이동합니다. `0`을 입력하면 중앙으로 돌아옵니다.

![오른쪽 Stage에서 Slide를 선택하고 아래 Drive의 Target Position 칸에 입력하는 화면](docs/slide-drive.png)

[입력 화면 크게 보기](docs/slide-drive.png) · [왕복 영상](rail_motion.mp4) · [작업대 전체](results/160mm/desk.png) · [커버 장착](results/100mm/left.png)

창을 닫으면 실행이 끝납니다. 실행 옵션을 바꿀 때는 기존 창이 종료된 뒤 아래 명령 중 하나를 선택합니다.

| 목적 | 명령 |
| --- | --- |
| 작업대 전체 보기 | `./rail.sh --wide` |
| 레일 위 커버 표시 | `./rail.sh --cover` |
| 스크류 리드를 10 mm/회전으로 가정 | `./rail.sh --lead-mm 10` |
| 수동 조작과 그래프 함께 열기 | `./rail.sh --plot` |
| 자동 왕복 시연 | `./rail.sh --auto` |

## 위치 입력

**절대 위치는 m, 상대 이동량은 mm**로 입력합니다. 중앙은 0 mm이며 +X는 모터 방향입니다. 최종 목표의 허용 범위는 **−90~+90 mm**입니다. 범위를 벗어나면 마지막으로 유효했던 목표를 유지합니다.

| 원하는 동작 | 입력할 항목 | 입력값 |
| --- | --- | ---: |
| 중앙으로 복귀 | Target Position | `0` |
| 중앙 기준 모터 쪽 60 mm | Target Position | `0.06` |
| 중앙 기준 모터 반대쪽 40 mm | Target Position | `-0.04` |
| 현재 위치에서 모터 쪽으로 10 mm 더 이동 | Move By (mm) → Apply Move | `10` |
| 현재 위치에서 모터 반대쪽으로 20 mm 이동 | Move By (mm) → Apply Move | `-20` |

### 상대 이동 예시

+50 mm에서 +30 mm로 이동하려면 다음 순서로 조작합니다.

1. `Slide`의 **Target Position**에 `0.05`를 입력하고 캐리지가 멈출 때까지 기다립니다.
2. **Property** 검색칸에 `move`를 입력하고 **Raw USD Properties**를 펼칩니다.
3. **Move By (mm)**에 `-20`을 입력하고 **Enter**를 누른 뒤 **Apply Move**를 한 번 체크합니다. 실행 후 체크는 자동으로 풀립니다.
4. 검색어를 지우면 **Target Position**이 약 `0.03`으로 바뀐 것을 확인할 수 있습니다.

이동 중에 **Apply Move**를 누르면 그 시점에 측정한 위치에서 거리를 더합니다. `moveByMm`과 `applyMove`는 수동 실행 시 [manual.py](manual.py)가 추가하는 USD 속성입니다. `rail.usda`만 직접 열면 이 항목은 나타나지 않습니다.

## 속도 조절

**위치에 맞춰 멈추려면 Target Velocity를 `0`으로 유지하세요.** 이 필드는 속도 목표(m/s)를 드라이브에 전달합니다. 속도 상한을 지정하는 기능은 없습니다. 예를 들어 `0.01`은 10 mm/s에 해당하지만, 위치 제어와 함께 사용하면 실제 속도가 10 mm/s를 넘거나 정지 위치가 달라질 수 있습니다. [OpenUSD 드라이브 동작 설명](https://openusd.org/release/api/class_usd_physics_drive_a_p_i.html)

### 같은 거리를 더 빠르게 또는 느리게 이동하기

실행 중에는 캐리지가 정지한 뒤 **Drive → Linear**의 **Damping**과 **Stiffness**를 같은 행의 값으로 바꾸세요. **Type**은 `force`, **Max Force**는 `60` N으로 유지합니다. 다음 실행에서는 명령줄의 `--manual-slowdown` 값으로 초기화됩니다. 생략하면 `5`이며 허용 범위는 `0.2`에서 `10`까지입니다.

| 원하는 반응 | Damping (N·s/m) | Stiffness (N/m) | 실행 명령 |
| --- | ---: | ---: | --- |
| 기준 속도 | 2 | 2 | `./rail.sh --manual-slowdown 1` |
| 기본보다 2배 빠르게 | 0.8 | 0.32 | `./rail.sh --manual-slowdown 2.5` |
| 기본 속도 | 0.4 | 0.08 | `./rail.sh` |
| 기본보다 2배 느리게 | 0.2 | 0.02 | `./rail.sh --manual-slowdown 10` |

시간 배율 `s`가 커지면 같은 거리를 더 천천히 이동합니다. 현재 캐리지 질량 0.5 kg에서 `Damping = 2 / s`, `Stiffness = 2 / s²`로 설정합니다. 저속에서 목표 전에 위치 갱신이 멈추지 않도록 수동 모드에서만 캐리지의 절전 및 안정화 임계값을 0으로 설정했습니다.

### 60 mm 이동할 때 최고 속도를 약 10 mm/s로 맞추기

```bash
cd ~/isaac_dt
./rail.sh --manual-slowdown 4.4 --plot
```

1. [실시간 그래프](#실시간-그래프)를 연결합니다. 그래프 없이 실행하려면 `--plot`을 빼세요.
2. 중앙에 정지한 상태에서 **Target Position**에 `0.06`을 입력합니다. 이미 열린 수동 창에서는 **Damping**을 `0.4545`, **Stiffness**를 `0.1033`으로 바꿔 같은 조건을 만들 수 있습니다.
3. PlotJuggler의 **Velocity (mm/s)**에서 최고 속도를 확인합니다. [이 조건의 시험 결과](results/manual_speed/peak_10.json)에서 최고 속도는 **10.02 mm/s**, 이동 거리의 98%에 도달한 시간은 **12.82초**였습니다.

캐리지는 출발한 뒤 가속하고 목표에 가까워지면 감속합니다. **일정 속도 유지와 최고 속도 제한은 현재 지원하지 않습니다.** 같은 배율 `4.4`에서도 50 mm 이동 시 최고 속도는 8.35 mm/s였습니다.

다른 거리나 속도를 원하면 아래 식으로 첫 배율을 추정한 뒤 그래프에서 확인하세요. 출발 시 정지해 있고 질량과 부하가 같은 경우에만 적용합니다. 이동 거리는 현재 위치와 목표 위치의 차이의 절댓값입니다.

```text
예상 시간 배율 ≈ (이동 거리[mm] / 60) × (43.95 / 원하는 최고 속도[mm/s])
예시 60 mm, 10 mm/s → (60 / 60) × (43.95 / 10) ≈ 4.4
```

## 자동 왕복

```bash
cd ~/isaac_dt
./rail.sh --auto --travel-mm 100 --seconds 2
```

이 예시는 −50 mm와 +50 mm 사이를 반복합니다. 편도 이동 시간을 늘리려면 `--seconds 4`처럼 값을 키우세요. 자동 모드에서는 [run.py](run.py)가 매 스텝 목표 위치를 갱신하므로 GUI에서 입력한 위치는 다음 스텝에 덮어씁니다.

| 옵션 | 기본값 | 의미 |
| --- | ---: | --- |
| `--travel-mm` | `160` | 양 끝 사이의 편도 거리, 1~180 mm |
| `--seconds` | `3` | 정지 구간을 뺀 편도 재생 시간, 0.5~120초 |
| `--lead-mm` | `5` | 스크류 1회전당 이동량, 0.01~1000 mm. 표시 각도와 환산 RPM에만 영향 |

`--travel-mm` 또는 `--seconds`만 지정해도 자동 모드가 됩니다. 수동 모드의 `--manual-slowdown`과 함께 사용할 수 없습니다. 자동 모드는 5차 곡선으로 가감속합니다. `--seconds 2`는 240스텝이며, 물리 엔진이 60 Hz로 동작하면 시뮬레이션 시간으로는 편도 4초입니다.

## 실시간 그래프

| 현재 상태 | 실행 방법 |
| --- | --- |
| Isaac Sim과 PlotJuggler를 함께 시작 | `./rail.sh --plot` |
| 기존 PlotJuggler 창에 새 수동 시뮬레이션 연결 | `./rail.sh --ros` |
| `--ros`로 실행 중인 시뮬레이션에 그래프 추가 | 다른 터미널에서 `cd ~/isaac_dt && ./plot.sh` |
| 자동 왕복과 실시간 그래프 | `./rail.sh --auto --plot` |

1. **Start Streaming? → Yes**를 선택합니다. **Select ROS messages**에서 `/rail/` 토픽 7개가 선택될 때까지 기다린 뒤 **OK**를 누릅니다.
2. **Linear rail** 탭에서 위쪽은 목표 위치(주황)와 PhysX 위치(파랑), 가운데는 속도, 아래는 추종 오차를 표시합니다. 음의 방향으로 움직이면 속도도 음수입니다. 빠르기를 비교할 때는 속도의 절댓값을 봅니다.
3. **Acceleration and screw** 탭에서 가속도와 환산 RPM·각도를 확인합니다. 이동 전체를 보려면 왼쪽 **Buffer**를 30초 이상으로 늘리세요. [그래프 화면 예시](results/manual/plotjuggler.png)

<details>
<summary>ROS 2 토픽과 시간 단위 확인</summary>

`--ros`는 그래프 없이 토픽만 발행합니다. 컨테이너는 네트워크 격리를 유지하고 출력 폴더의 단방향 FIFO를 통해 호스트의 ROS 2 Humble에 연결됩니다. 호스트에서 `ROS_LOCALHOST_ONLY=1`, 기본 도메인 67을 사용합니다. 변경하려면 실행 전 `export RAIL_DOMAIN_ID=원하는번호`를 지정하세요. 같은 PC의 다른 터미널에서는 아래처럼 설정합니다.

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

</details>

## 실행 준비

**Ubuntu 22.04 LTS x86_64와 Bash**를 기준으로 설명합니다. 새 PC에서는 아래 순서로 진행하고, 이미 확인한 단계는 건너뛰세요. GitHub에서 내려받는 파일에는 레일 코드와 변환된 USD 모델이 들어 있습니다. **Isaac Sim 이미지는 별도로 받습니다.**

[호스트 준비](#호스트-준비) → [Docker와 GPU 연결](#docker와-gpu-연결) → [이미지 설치](#isaac-sim-이미지-설치) → [컨테이너 생성](#컨테이너-생성) → [첫 실행](#첫-실행) → [그래프 설치](#그래프-설치)

### 의존성

| 사용할 기능 | 설치 위치 | 필요한 항목 |
| --- | --- | --- |
| 수동 이동, 자동 왕복, 창 없는 시험 | 호스트 | NVIDIA RTX GPU와 드라이버, Docker Engine, NVIDIA Container Toolkit, Bash, Python 3 |
| Isaac Sim 화면 | 호스트 | X11에 연결된 데스크톱 세션, `DISPLAY`와 X 인증 파일 |
| 시뮬레이션 엔진 | Docker 이미지 | `nvcr.io/nvidia/isaac-sim:4.5.0`에 내장된 Python, Isaac Sim, PhysX, OpenUSD |
| `--ros` | 호스트 | ROS 2 Humble, `rclpy`, `sensor_msgs`, `std_msgs` |
| `--plot` | 호스트 | 위 ROS 2 환경, PlotJuggler, ROS 2 플러그인, Qt 5 |
| 녹화 프레임을 MP4로 변환 | 호스트 | FFmpeg |
| 원본 STEP 재변환 | 별도 Python 3.10 가상환경 | [CAD 변환 의존성](#cad를-다시-변환할-때) |

기본 실행에는 호스트의 CUDA Toolkit, Isaac Sim Python 패키지, ROS 2, 원본 STEP이 필요 없습니다. [rail.sh](rail.sh)는 컨테이너의 `/isaac-sim/python.sh`로 [run.py](run.py)를 실행합니다.

검증한 PC는 Ubuntu 22.04.5, RTX 4080 SUPER, 드라이버 580.196.07, Docker Engine 29.10.2, NVIDIA Container Toolkit 1.20.2 환경입니다. 아래 설치 명령은 호스트 패키지의 버전을 고정하지 않습니다.

### 호스트 준비

1. 기본 도구를 설치하고 GPU가 보이는지 확인합니다.

```bash
sudo apt-get update
sudo apt-get install python3 ca-certificates curl gnupg software-properties-common
sudo add-apt-repository -y universe
sudo apt-get install git gh
nvidia-smi
```

`nvidia-smi`에 GPU와 드라이버 버전이 나오면 드라이버 설치는 건너뜁니다. 드라이버가 없는 새 Ubuntu PC에서는 [Ubuntu 드라이버 설치 안내](https://documentation.ubuntu.com/server/how-to/graphics/install-nvidia-drivers/)에 따라 `sudo apt-get install ubuntu-drivers-common`과 `sudo ubuntu-drivers install`을 실행하고 재부팅한 뒤 다시 확인합니다.

2. 프로젝트를 처음 내려받을 때만 실행합니다. 비공개 저장소에 접근할 수 있는 GitHub 계정이 필요합니다. 이미 로그인했다면 `gh auth login`은 생략합니다.

```bash
gh auth login
gh repo clone sosadTT/isaac_dt ~/isaac_dt
cd ~/isaac_dt
./rail.sh --help
```

`--help`는 실행 옵션만 표시합니다. 이미 프로젝트가 있으면 `cd ~/isaac_dt`에서 시작하세요.

### Docker와 GPU 연결

먼저 일반 사용자 터미널에서 `docker version`을 실행하세요. Client와 Server가 모두 나오면 Docker 설치를 건너뜁니다. GPU 연결까지 구성했다면 [이미지 설치](#isaac-sim-이미지-설치)로 이동합니다.

<details>
<summary>Docker Engine이 없는 새 Ubuntu 22.04 PC</summary>

[Docker 공식 Ubuntu 설치 안내](https://docs.docker.com/engine/install/ubuntu/)에 따라 패키지 저장소를 등록합니다. 기존 Docker나 containerd가 있는 PC에서는 기존 설치 방식과 충돌 여부를 먼저 확인하세요.

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<'EOF'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: jammy
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt-get update
sudo apt-get install docker-ce docker-ce-cli containerd.io
sudo systemctl enable --now docker
```

`rail.sh`는 현재 로그인한 계정으로 Docker를 호출합니다. `docker ps`가 권한 오류로 실패한다면 관리자가 허용한 계정에 한해 `sudo usermod -aG docker "$USER"`를 실행하고 로그아웃 후 다시 로그인합니다. [Docker 그룹은 호스트의 root 수준 권한을 부여합니다.](https://docs.docker.com/engine/install/linux-postinstall/)

</details>

<details>
<summary>NVIDIA Container Toolkit이 없거나 Docker에서 GPU를 찾지 못하는 경우</summary>

아래는 시스템 Docker 서비스 기준입니다. [NVIDIA 설치 안내](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)에 따라 새 PC에 저장소와 패키지를 설치합니다. 이미 설치돼 있다면 `nvidia-ctk --version`으로 확인하고 필요한 설정 단계만 수행하세요.

```bash
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey |
  sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list |
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' |
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
sudo apt-get update
sudo apt-get install nvidia-container-toolkit
```

다음 단계는 Docker 데몬 설정을 변경합니다. 서비스 재시작 시 다른 컨테이너가 중단될 수 있으므로 `docker ps`로 실행 중인 작업을 확인하고 재시작 가능한 시점에 진행하세요.

```bash
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker version
```

</details>

### Isaac Sim 이미지 설치

[NGC의 Isaac Sim 4.5.0](https://catalog.ngc.nvidia.com/orgs/nvidia/-/containers/isaac-sim/4.5.0)을 사용합니다. 이 PC에서 확인한 이미지 크기는 약 22.6 GB입니다. Docker 저장소에 이미지와 셰이더 캐시를 위한 여유 공간을 확보하세요. 아래 **A 또는 B 중 하나**를 선택합니다.

**A. 인터넷에서 직접 받기**

```bash
docker pull nvcr.io/nvidia/isaac-sim:4.5.0
```

인증이 필요한 경우에만 `docker login nvcr.io --username '$oauthtoken'`을 실행하고 암호 입력란에 NGC API 키를 입력한 뒤 다시 받습니다. [NGC 인증 안내](https://docs.nvidia.com/ngc/latest/ngc-catalog-user-guide.html)를 참고하세요. GitHub 로그인과 NGC 로그인은 별개입니다. 키를 명령줄이나 저장소에 기록하지 마세요.

**B. 기존 PC의 Docker 이미지 파일로 설치하기**

이미 `docker image save`로 만든 파일을 받았다면 새 PC의 불러오기 단계부터 진행합니다. 이 방법은 Isaac Sim 이미지만 옮깁니다. Git 저장소와 호스트 의존성은 따로 준비하세요.

기존 PC에서 [이미지를 저장](https://docs.docker.com/reference/cli/docker/image/save/)하고 두 파일을 새 PC의 홈 디렉터리로 복사합니다. 같은 이름의 백업이 있다면 새 파일명을 사용하세요.

```bash
cd ~
docker image save -o isaac-sim-4.5.0.tar nvcr.io/nvidia/isaac-sim:4.5.0
sha256sum isaac-sim-4.5.0.tar > isaac-sim-4.5.0.tar.sha256
```

새 PC에서 체크섬이 일치하면 [이미지를 불러옵니다](https://docs.docker.com/reference/cli/docker/image/load/). `docker export`로 내보낸 파일이나 프로젝트 ZIP에는 이 명령을 사용할 수 없습니다.

```bash
cd ~
sha256sum -c isaac-sim-4.5.0.tar.sha256 && docker image load -i isaac-sim-4.5.0.tar
```

두 방법 모두 설치 후 아래 명령에서 `linux/amd64`와 이미지 ID가 나오는지 확인하세요. [rail.sh](rail.sh)는 `--pull=never`를 사용하므로 실행 시 이미지를 자동으로 내려받지 않습니다.

```bash
docker image inspect nvcr.io/nvidia/isaac-sim:4.5.0 --format '{{.Os}}/{{.Architecture}} {{.Id}}'
```

### 컨테이너 생성

이 프로젝트는 같은 이미지로 두 종류의 컨테이너를 사용합니다.

| 이름 | 용도 | 직접 할 일 |
| --- | --- | --- |
| `isaac-sim-4.5` | 사용권 동의 설정을 읽는 기준 컨테이너 | 처음 한 번만 생성합니다. 중지된 상태여도 됩니다. |
| `ahn-isaac-dt-rail` | 실제 시뮬레이션 | `./rail.sh`가 실행할 때 생성하고 종료 시 정리합니다. |

먼저 `docker container inspect isaac-sim-4.5 --format '{{.Name}} {{.State.Status}}'`로 기존 컨테이너를 확인합니다. **없을 때만** 아래 명령을 실행하세요. `ACCEPT_EULA=Y`는 [NVIDIA 사용권 계약](https://docs.omniverse.nvidia.com/platform/latest/common/NVIDIA_Omniverse_License_Agreement.html)에 동의한다는 표시입니다. 계약을 검토하고 동의한 경우에만 생성합니다. [NVIDIA 컨테이너 설정 안내](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_container.html)

```bash
docker create --name isaac-sim-4.5 --env ACCEPT_EULA=Y nvcr.io/nvidia/isaac-sim:4.5.0
```

[`docker create`](https://docs.docker.com/reference/cli/docker/container/create/)는 컨테이너만 생성합니다. 따로 `docker start`를 실행할 필요가 없습니다. 이미지 파일을 불러온 경우에도 이 이름의 컨테이너를 별도로 준비해야 합니다.

다음 두 명령으로 **`EULA_OK`** 표시와 컨테이너 안의 **GPU 이름·드라이버 버전**을 확인하세요. 두 번째 명령은 네트워크 없이 GPU 정보만 조회하고 종료됩니다.

```bash
docker inspect --type container --format '{{.Name}} {{.Config.Image}} {{range .Config.Env}}{{if eq . "ACCEPT_EULA=Y"}}EULA_OK{{end}}{{end}}' isaac-sim-4.5
docker run --rm --network none --pull=never --gpus all --entrypoint nvidia-smi nvcr.io/nvidia/isaac-sim:4.5.0 --query-gpu=name,driver_version --format=csv
```

### 첫 실행

먼저 창 없이 기본 수동 시험을 실행합니다. **GPU는 이 시험에도 필요합니다.** 터미널에 `"passed": true`가 나오고 종료되면 설치한 환경에서 아홉 가지 입력 시험을 통과한 것입니다.

```bash
cd ~/isaac_dt
./rail.sh --test --manual --no-preview
```

이어서 데스크톱에 로그인한 계정의 터미널에서 실행합니다. `DISPLAY`에 화면 번호가 표시되어야 하며 인증 파일은 `XAUTHORITY` 또는 `~/.Xauthority`에서 읽습니다.

```bash
cd ~/isaac_dt
echo "$DISPLAY"
./rail.sh
```

[빠른 시작](#빠른-시작)에 따라 `0.06`을 입력해 이동을 확인합니다. 컨테이너는 외부 네트워크를 사용하지 않으며 프로젝트를 `/dt`에 읽기 전용으로, 실행 결과 폴더를 `/output`에 쓰기 가능하게 연결합니다. 캐시는 `ahn-rail-45-kit`, `ahn-rail-45-user-cache`, `ahn-rail-45-nv` Docker 볼륨에 남습니다.

### 그래프 설치

수동 이동과 자동 왕복만 사용한다면 이 단계는 생략하세요. ROS 2와 PlotJuggler는 **호스트**에 설치합니다. [ros_env.sh](ros_env.sh)는 `/opt/ros/humble/setup.bash`를 읽습니다.

<details>
<summary>Ubuntu 22.04에 ROS 2 Humble이 없는 경우</summary>

아래는 [ROS 공식 저장소 등록 패키지 1.3.0](https://github.com/ros-infrastructure/ros-apt-source/releases/tag/1.3.0)의 Jammy용 파일을 사용합니다. 시스템에 ROS 2 apt 저장소가 이미 등록돼 있다면 첫 번째 코드 블록을 생략하세요. 터미널에서 `locale charmap`이 `UTF-8`인지 확인합니다.

```bash
(
  set -e
  cd "$(mktemp -d)"
  curl -fL -o ros2-apt-source.deb https://github.com/ros-infrastructure/ros-apt-source/releases/download/1.3.0/ros2-apt-source_1.3.0.jammy_all.deb
  echo '110b9a462d55252decb8b7c816f61c2ba0d9890ce5fb93ac504e97cae5860d76  ros2-apt-source.deb' | sha256sum -c -
  sudo dpkg -i ros2-apt-source.deb
)
```

체크섬 검증과 저장소 등록이 성공한 뒤 [Humble 기본 패키지](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html)와 메시지 의존성을 설치합니다.

```bash
sudo apt-get update
sudo apt-get install ros-humble-ros-base ros-humble-ros2topic ros-humble-rclpy ros-humble-std-msgs ros-humble-sensor-msgs
```

</details>

토픽 발행만 필요하면 다음 확인 후 `./rail.sh --ros`로 실행합니다.

```bash
cd ~/isaac_dt
source ./ros_env.sh
/usr/bin/python3 -c 'import rclpy; from sensor_msgs.msg import JointState; from std_msgs.msg import Float64; print("ROS 2 OK")'
```

그래프를 보려면 다음 중 한 가지 방법으로 설치합니다.

| 설치 방식 | 호스트에서 실행할 명령 |
| --- | --- |
| 시스템 패키지로 설치하고 관련 의존성까지 자동 해결 | `sudo apt-get install ros-humble-plotjuggler ros-humble-plotjuggler-ros` |
| 검증 PC와 같이 사용자 폴더에 설치 | `cd ~/isaac_dt && ./tools/install_plot.sh` |

[사용자 설치 스크립트](tools/install_plot.sh)는 Ubuntu 22.04 x86_64에서 필요한 Qt와 PlotJuggler 패키지를 `~/.local/share/isaac-dt/plotjuggler`에 풉니다. [plot.sh](plot.sh)는 이 위치를 먼저 확인하고 없으면 `/opt/ros/humble`을 사용합니다. 검증 PC의 버전은 PlotJuggler 3.17.2와 ROS 플러그인 2.3.1입니다. 전용 설정으로 실행하며 온라인 버전 확인과 통계 전송을 차단하도록 설정했습니다.

기존 Isaac Sim 창을 닫은 후 아래 명령으로 실행하고 [실시간 그래프](#실시간-그래프)에서 토픽을 선택하세요.

```bash
cd ~/isaac_dt
QT_QPA_PLATFORM=offscreen ./plot.sh --version
./rail.sh --plot
```

### 녹화 도구 설치

`--test --record`로 저장한 프레임을 [tools/preview.sh](tools/preview.sh)로 MP4로 만들 때만 `sudo apt-get install ffmpeg`를 실행합니다. 이미 저장소에 있는 [왕복 영상](rail_motion.mp4)은 바로 재생할 수 있습니다.

## 문제 해결

| 증상 | 확인할 내용 |
| --- | --- |
| `permission denied`로 Docker 연결 실패 | 일반 사용자로 `docker ps`를 실행할 수 있는지 확인하세요. [Docker 설정](#docker와-gpu-연결)을 참고하세요. |
| `could not select device driver` 또는 GPU 조회 실패 | 호스트에서 `nvidia-smi`를 실행한 뒤 NVIDIA Container Toolkit 설정과 [컨테이너 GPU 확인](#컨테이너-생성)을 순서대로 점검하세요. |
| `No such image` 또는 `pull access denied` | [이미지 설치](#isaac-sim-이미지-설치)에서 NGC 인증과 정확한 `4.5.0` 태그를 확인하세요. |
| `No such object: isaac-sim-4.5` 또는 `EULA_OK`가 표시되지 않음 | [컨테이너 생성](#컨테이너-생성)에서 이름과 동의 설정을 확인하세요. 같은 이름의 컨테이너에 작업물이 있다면 삭제하지 말고 먼저 소유자와 설정을 확인하세요. |
| `/opt/ros/humble/setup.bash`를 찾지 못함 | [ROS 2 설치](#그래프-설치)를 완료하거나 그래프가 필요 없다면 `./rail.sh`로 실행하세요. |
| 처음에 검은 창이 보임 | RTX 셰이더 준비에 몇 분 걸릴 수 있습니다. 터미널에서 `[Rail] 수동 제어 준비 완료` 또는 `[Rail] 화면 렌더링 완료`를 확인하세요. |
| 파란 블록을 클릭했는데 Drive가 없음 | `P50`은 메시입니다. **Stage**에서 `/World/Axis/Slide`를 선택하고 **Property** 검색칸에 `Target Position`을 입력하세요. |
| 숫자를 입력해도 움직이지 않음 | **Play** 상태와 입력 단위를 확인하세요. 60 mm는 `0.06`입니다. `60`을 입력하면 범위를 벗어나 이전 목표를 유지합니다. |
| 목표 위치에서 조금 벗어나 멈춤 | `Target Velocity`를 `0`으로 되돌리고 감속이 끝날 때까지 기다리세요. |
| 새 실행이 차단됨 | 한 번에 한 창만 실행합니다. 다른 옵션을 쓰려면 기존 Isaac Sim 창을 닫고 `docker ps --filter volume=ahn-rail-45-kit`에서 종료를 확인하세요. |
| PlotJuggler에 선이 없음 | `--plot` 또는 `--ros`로 시작했는지 확인합니다. **ROS2 Topic Subscriber → Start**로 연결하세요. **Stop** 버튼이 보이고 시간축이 흐르면 이미 연결된 상태입니다. |

## 시험 기록

```bash
cd ~/isaac_dt
./rail.sh --test --manual --manual-slowdown 4.4 --no-preview
```

터미널의 `Results` 경로 아래 `result.json`에서 `passed`, `time_to_98pct_s`, `peak_speed_mm_s`를 확인합니다. `trajectory.csv`에는 시뮬레이션 시간 `t_s`, 목표 `command_mm`, 측정 위치 `x_mm`, 속도 `velocity_mm_s`, 오차 `error_mm` 등이 기록됩니다. 이 두 파일은 `--test`로 실행할 때 생성됩니다. 일반 GUI에서 ROS 중계를 켠 경우 `ros_status.json`에서 최신 측정값을 확인할 수 있습니다.

### 수동 모드

수동 모드에서 60 mm를 지시하고 98%까지 도달한 시각을 비교했습니다. 세 시험은 같은 캐리지와 시간 간격을 사용했습니다. 저속에서 목표 전에 멈추는 현상을 제거하기 위해 기준 시험에도 새 절전 및 안정화 설정을 동일하게 적용했습니다.

| 설정 | 98% 도달 시간 (시뮬레이션) | 최고 속도 | 기록 |
| --- | ---: | ---: | --- |
| 기준, 강성 2와 감쇠 2 | 2.90초 | 43.95 mm/s | [결과](results/manual_speed/reference.json) · [CSV](results/manual_speed/reference.csv) |
| 60 mm에서 최고 약 10 mm/s, 배율 4.4 | 12.82초 | 10.02 mm/s | [결과](results/manual_speed/peak_10.json) |
| 기본, 강성 0.08과 감쇠 0.4 | 14.57초 | 8.82 mm/s | [결과](results/manual_speed/slow.json) · [CSV](results/manual_speed/slow.csv) |

`./rail.sh --test --manual --no-preview`로 위 기본 시험을 수행할 수 있습니다. 기준 시험은 같은 명령에 `--manual-slowdown 1`을 추가합니다. 세 설정 모두 중앙 유지, +50 mm 절대 이동, −20 mm 상대 이동, 범위 초과 2건 거부, −40 mm 이동, 중앙 복귀, +60 mm 이동, −1 mm 상대 이동의 총 9개 시험을 통과했습니다. 기본 시험은 한 명령당 30초씩 총 270초의 물리 시간을 계산합니다. 그래프 연결 없이 실행하면 빠르게 계산합니다.

기존 7개 시험 기록은 변경 전 버전의 참고용입니다. 당시 CSV의 시간과 가속도는 요청한 120 Hz로 계산했으므로 현재 측정값과 직접 비교하지 마세요. [이전 시험](results/manual/result.json) · [이전 구독 상태](results/manual/ros_status.json) · [원점](results/manual/origin.png) · [+50 mm](results/manual/plus50.png) · [−40 mm](results/manual/minus40.png)

### 자동 모드

RTX 4080 SUPER에서 Isaac Sim 4.5.0 Docker 이미지로 창 없이 실행한 결과입니다. 아래 수치는 모터와 부하를 단순화한 모델에서 얻었습니다.

| 조건 | 시뮬레이션 위치 | 최대 추종 오차 | 정지 오차 | 기록 |
| --- | --- | --- | --- | --- |
| 커버 숨김, 편도 3초, 리드 5 mm/회전 가정 | −80 → +80 → −80 mm | 0.913 mm | 0.001 mm 미만 | [결과](results/160mm/result.json) · [궤적](results/160mm/trajectory.csv) |
| 커버 표시, 편도 2초, 리드 10 mm/회전 가정 | −50 → +50 → −50 mm | 0.856 mm | 0.001 mm 미만 | [결과](results/100mm/result.json) · [궤적](results/100mm/trajectory.csv) |

`./rail.sh --test`로 한 번 왕복합니다. 캡처를 켜면 `desk.png`, `left.png`, `right.png`에 뷰포트 화면도 저장합니다. `--test --record`는 60 fps용 PNG 시퀀스를 추가 저장하므로 디스크 사용량이 커집니다.

새 녹화본은 `tools/preview.sh results/run-실행폴더명`으로 MP4 파일을 만들 수 있습니다. 이 단계는 호스트의 FFmpeg를 사용합니다.

- `max_settled_error_mm`은 양 끝과 복귀 후 정지 위치 오차의 최댓값입니다. `peak_tracking_error_mm`은 움직이는 중까지 포함한 최대 오차입니다.
- 시험 기준은 정지 오차 0.5 mm 미만 또는 이동거리의 5% 미만 중 더 엄격한 값, YZ 이탈 0.05 mm 미만, 회전 0.1° 미만입니다. 관절 한계는 ±90 mm로 임시 설정했습니다. 캡처 모드에서는 세 파일이 서로 다른지도 확인합니다.
- 캐리지는 PhysX 직선 관절로 움직입니다. 질량 0.5 kg, 자동 모드 강성 3,000 N/m, 감쇠 78 N·s/m, 최대 구동력 60 N은 시연용 설정입니다. 충돌은 단순화된 상판, 구동부, 캐리지 형상으로 계산합니다.
- 표시용 스크류 각도는 측정 변위 ÷ 리드 × 360°입니다. 기본 리드 5 mm/회전으로 160 mm 이동 시 32회전입니다. 리드 옵션은 표시 각도를 바꿉니다. 실제 모터 토크, 나사산 접촉, 백래시, 하중에 따른 오차는 모델링하지 않았습니다. 실물 정밀도나 간섭 여부를 보증하는 결과로 사용할 수 없습니다.
- 카메라 센서와 실장비 제어는 제외했습니다. 저장하는 이미지는 Isaac Sim 뷰포트 캡처입니다.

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

## CAD를 다시 변환할 때

저장소에 포함된 `cad.usdc`와 `rail.usda`로 실행할 때는 이 과정을 생략하세요. 메시를 다시 생성할 때만 호스트에 별도 Python 3.10 환경을 준비합니다.

```bash
cd ~/isaac_dt
sudo apt-get install python3.10-venv libgl1 libx11-6
python3.10 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: 'cadquery-ocp==7.7.2' 'usd-core==24.11' 'numpy<2'
.venv/bin/python tools/check.py
```

마지막 명령은 기존 모델의 메시와 관절을 검사합니다. 변환을 다시 하려면 저장소에 포함되지 않은 원본 STEP 두 개를 준비하고 [tools/build.py](tools/build.py)의 `DESK`, `GANTRY` 경로를 맞추세요. 새 조립품에서는 부품 순서와 좌표가 바뀔 수 있으므로 부품 매핑을 확인합니다.

아래 명령은 `cad.usdc`, `parts.json`, `rail.usda`를 덮어씁니다. 편집본이 있다면 먼저 백업하세요.

```bash
.venv/bin/python tools/build.py
.venv/bin/python tools/stage.py
.venv/bin/python tools/check.py
```

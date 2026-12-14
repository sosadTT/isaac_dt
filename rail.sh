#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
case " $* " in
  *" --help "*) exec python3 run.py --help ;;
esac
# Reuse the installed image and the existing container's acceptance setting.
image="nvcr.io/nvidia/isaac-sim:4.5.0"
# Check the volume too, so we can recognize older, randomly named launches.
running="$(docker ps --filter volume=ahn-rail-45-kit --format '{{.ID}} {{.Names}} {{.Status}}')"
if [[ -n "$running" ]]; then
  echo "이미 이 레일 프로젝트의 Isaac Sim 캐시를 쓰는 컨테이너가 있습니다." >&2
  printf '%s\n' "$running" >&2
  echo "기존 창을 사용하거나, 그 창을 닫고 종료된 뒤 다시 실행하세요." >&2
  exit 75
fi
accept="$(docker inspect --format '{{range .Config.Env}}{{if eq . "ACCEPT_EULA=Y"}}Y{{end}}{{end}}' isaac-sim-4.5)"
if [[ "$accept" != Y ]]; then
  echo "기존 isaac-sim-4.5 컨테이너의 NVIDIA 사용권 설정을 확인하세요." >&2
  exit 1
fi
opts=(--rm --init --name ahn-isaac-dt-rail --pull=never --network none --gpus all --shm-size=2g
      -e PYTHONUNBUFFERED=1 -e TINI_KILL_PROCESS_GROUP=1
      -e ACCEPT_EULA="$accept" -e OMNI_KIT_ALLOW_ROOT=1 -e PRIVACY_CONSENT=N
      -v ahn-rail-45-kit:/isaac-sim/kit/cache
      -v ahn-rail-45-user-cache:/root/.cache
      -v ahn-rail-45-nv:/root/.nv
      -v "$PWD:/dt:ro" --entrypoint /isaac-sim/python.sh)
case " $* " in
  *" --test "*) ;;
  *)
    : "${DISPLAY:?GUI 실행에는 데스크톱 터미널이 필요합니다. 터미널에서는 --test를 사용할 수 있습니다.}"
    echo "[Rail] Isaac Sim GUI 시작 중입니다. RTX 준비 중에는 잠시 검은 창이 보일 수 있습니다."
    opts+=(-e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix:ro)
    auth="${XAUTHORITY:-$HOME/.Xauthority}"
    if [[ -f "$auth" ]]; then
      opts+=(-v "$auth:/root/.Xauthority:ro" -e XAUTHORITY=/root/.Xauthority --hostname "$(hostname)")
    fi ;;
esac
mkdir -p results
dest="$(mktemp -d "$PWD/results/run-$(date +%Y%m%d-%H%M%S)-XXXX")"
echo "Results: $dest"
if [[ " $* " == *" --ros "* || " $* " == *" --plot "* ]]; then
  (
    set +u
    source ./ros_env.sh
    exec /usr/bin/python3 -u ros_bridge.py "$dest"
  ) >"$dest/ros.log" 2>&1 &
  relay=$!
  finish_relay() {
    touch "$dest/relay.stop"
    wait "$relay" || cat "$dest/ros.log" >&2
  }
  trap finish_relay EXIT
  for ((i=0; i<150; i++)); do
    [[ -s "$dest/ros_status.json" ]] && break
    kill -0 "$relay" 2>/dev/null || exit 1
    sleep 0.1
  done
  if [[ ! -s "$dest/ros_status.json" ]]; then
    echo "ROS 2 시작 시간 초과. $dest/ros.log 를 확인하세요." >&2
    kill -TERM "$relay" 2>/dev/null || true
    exit 1
  fi
  echo "[Rail] ROS 2 /rail/* (localhost, domain ${RAIL_DOMAIN_ID:-67})"
  if [[ " $* " == *" --plot "* ]]; then
    ./plot.sh >"$dest/plot.log" 2>&1 &
    echo "[Rail] PlotJuggler에서 Yes 선택 후 /rail 항목이 선택되면 OK를 누르세요."
  fi
fi
docker run "${opts[@]}" -v "$dest:/output:rw" "$image" /dt/run.py "$@" --output /output 2>&1 | tee "$dest/isaac.log"
if [[ " $* " == *" --test "* ]]; then
  test -s "$dest/result.json"
  python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["passed"] else 1)' "$dest/result.json"
fi

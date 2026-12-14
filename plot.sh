#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./ros_env.sh
prefix="$HOME/.local/share/isaac-dt/plotjuggler"
lib="$prefix/opt/ros/humble/lib"
if [[ -x "$lib/plotjuggler/plotjuggler" ]]; then
    export LD_LIBRARY_PATH="$prefix/usr/lib/x86_64-linux-gnu:$lib:${LD_LIBRARY_PATH:-}"
    export QT_PLUGIN_PATH="$prefix/usr/lib/x86_64-linux-gnu/qt5/plugins"
    export AMENT_PREFIX_PATH="$prefix/opt/ros/humble:${AMENT_PREFIX_PATH:-}"
else
    lib="/opt/ros/humble/lib"
fi
if [[ ! -f "$lib/plotjuggler_ros/libDataStreamROS2.so" ]]; then
    echo 'PlotJuggler ROS 2 플러그인을 설치하세요. Ubuntu 22.04에서는 ./tools/install_plot.sh 를 사용할 수 있습니다.' >&2
    exit 1
fi
export XDG_CONFIG_HOME="$HOME/.config/isaac-dt"
# Disable online release checks and telemetry lookups for this viewer process.
export RES_OPTIONS="attempts:0"
export http_proxy="http://127.0.0.1:9" https_proxy="http://127.0.0.1:9"
exec "$lib/plotjuggler/plotjuggler" -n --disable_opengl -l "$PWD/rail_plot.xml" --window_title "Rail Monitor" "$@"

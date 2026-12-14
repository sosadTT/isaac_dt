#!/usr/bin/env bash
# Ubuntu 22.04 x86_64 with ROS 2 Humble base already installed.
set -eo pipefail
cache="$HOME/.cache/ahn-rail/apt"
prefix="$HOME/.local/share/isaac-dt/plotjuggler"
mkdir -p "$cache" "$prefix"
cd "$cache"
apt-get download liblua5.1-0 libmd4c0 libpcre2-16-0 libqt5concurrent5 libqt5core5a libqt5dbus5 libqt5gui5 libqt5network5 libqt5opengl5 libqt5printsupport5 libqt5svg5 libqt5websockets5 libqt5widgets5 libqt5x11extras5 libqt5xml5 libxcb-xinerama0 libxcb-xinput0 ros-humble-data-tamer-cpp ros-humble-data-tamer-msgs ros-humble-mcap-vendor ros-humble-plotjuggler ros-humble-plotjuggler-msgs ros-humble-plotjuggler-ros
for pkg in ./*.deb; do dpkg-deb -x "$pkg" "$prefix"; done

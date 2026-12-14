# Source only in the host relay or PlotJuggler process.
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
export ROS_DOMAIN_ID="${RAIL_DOMAIN_ID:-67}"

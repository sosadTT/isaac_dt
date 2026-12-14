"""Publish local-only ROS 2 measurements received from Isaac via a one-way FIFO."""

import json
import os
import select
import sys
import time
from pathlib import Path

import rclpy
from rclpy.time import Time
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64

from telemetry import COLUMNS, RECORD


def stream(node, dest):
    signals = {
        name: name
        for name in (
            "command_mm",
            "velocity_mm_s",
            "acceleration_mm_s2",
            "error_mm",
            "screw_rpm_derived",
            "screw_deg_derived",
            "t_s",
        )
    }
    signals["position_mm"] = "x_mm"
    pubs = {
        name: node.create_publisher(Float64, "/rail/" + name, 10) for name in signals
    }
    joints = node.create_publisher(JointState, "/rail/joint_states", 10)
    pipe = dest / "rail.fifo"
    os.mkfifo(pipe, 0o600)
    fd = os.open(pipe, os.O_RDWR | os.O_NONBLOCK)
    parent = os.getppid()
    count = 0
    last = {}
    pending = bytearray()
    deadline = 0
    stop = dest / "relay.stop"

    def status():
        tmp = dest / "ros_status.tmp"
        tmp.write_text(
            json.dumps(
                dict(
                    samples=count,
                    last=last,
                    subscribers={
                        name: pub.get_subscription_count() for name, pub in pubs.items()
                    },
                ),
                indent=2,
            )
            + "\n"
        )
        tmp.replace(dest / "ros_status.json")

    try:
        while rclpy.ok():
            if select.select([fd], [], [], 0.1)[0]:
                pending.extend(os.read(fd, 65536))
                size = len(pending) // RECORD.size * RECORD.size
                for row in RECORD.iter_unpack(pending[:size]):
                    last = dict(zip(COLUMNS, row))
                    for name, pub in pubs.items():
                        pub.publish(Float64(data=last[signals[name]]))
                    joint = JointState()
                    joint.header.stamp = Time(seconds=last["t_s"]).to_msg()
                    joint.name = ["Slide"]
                    joint.position = [last["x_mm"] / 1000]
                    joint.velocity = [last["velocity_mm_s"] / 1000]
                    joints.publish(joint)
                    count += 1
                del pending[:size]
            elif stop.exists() or os.getppid() != parent:
                break
            if time.monotonic() >= deadline:
                status()
                deadline = time.monotonic() + 1
        if rclpy.ok():
            status()
    finally:
        os.close(fd)
        pipe.unlink(missing_ok=True)
        stop.unlink(missing_ok=True)


if __name__ == "__main__":
    rclpy.init(args=[])
    node = rclpy.create_node("isaac_dt_rail")
    try:
        stream(node, Path(sys.argv[1]))
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

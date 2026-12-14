"""Fixed-size records shared by the simulator, CSV writer and host ROS relay."""

from struct import Struct

COLUMNS = (
    "t_s",
    "command_mm",
    "x_mm",
    "y_mm",
    "z_deviation_mm",
    "tilt_deg",
    "screw_deg_derived",
    "velocity_mm_s",
    "acceleration_mm_s2",
    "error_mm",
    "screw_rpm_derived",
)
RECORD = Struct(f"<{len(COLUMNS)}d")

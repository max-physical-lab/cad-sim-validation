"""CAD workspace sweep. Collision negative control raises on an overlap."""
from build123d import Box, Pos, Rot
import spec as s


def check_collision(parts):
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            common = a & b
            if common and common.volume > 1e-6:
                raise ValueError(f"collision {common.volume:.6f} mm³")


bar = Box(s.LINK_WIDTH_MM, s.LINK_WIDTH_MM, s.LENGTH_MM - 2*s.END_GAP_MM)
base = Pos(0, 0, s.BASE_HEIGHT_MM / 2) * Box(50, 50, s.BASE_HEIGHT_MM)
for shoulder in range(-90, 91, 15):
    for elbow in range(-90, 91, 15):
        t = Pos(0, 0, s.BASE_HEIGHT_MM + s.SHOULDER_CLEARANCE_MM) * Rot(Y=shoulder)
        upper = t * Pos(0, 0, s.LENGTH_MM / 2) * bar
        lower = t * Pos(0, 0, s.LENGTH_MM) * Rot(Y=elbow) * Pos(0, 0, s.LENGTH_MM / 2) * bar
        check_collision([base, upper, lower])
try:
    check_collision([base, base])
except ValueError:
    print("negative overlap correctly rejected")
else:
    raise AssertionError("negative control failed")
print("169 poses clear, including base to lower link")

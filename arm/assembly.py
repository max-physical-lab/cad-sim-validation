"""Khana static claims for rigid arm envelopes in the home pose."""
from build123d import Box, Pos
from cad_khana.mechanism.assembly import Assembly
import spec as s


def assembly():
    base = Pos(0, 0, s.BASE_HEIGHT_MM / 2) * Box(50, 50, s.BASE_HEIGHT_MM)
    upper = Pos(0, 0, s.BASE_HEIGHT_MM + s.SHOULDER_CLEARANCE_MM + s.LENGTH_MM / 2) * Box(s.LINK_WIDTH_MM, s.LINK_WIDTH_MM, s.LENGTH_MM - 2*s.END_GAP_MM)
    lower = Pos(0, 0, s.BASE_HEIGHT_MM + s.SHOULDER_CLEARANCE_MM + 1.5 * s.LENGTH_MM) * Box(s.LINK_WIDTH_MM, s.LINK_WIDTH_MM, s.LENGTH_MM - 2*s.END_GAP_MM)
    a = Assembly().with_part("base", base).with_part("upper", upper).with_part("lower", lower)
    return (a.assert_solid_count("base", eq=1).assert_solid_count("upper", eq=1)
            .assert_solid_count("lower", eq=1).assert_no_interference("base", "upper")
            .assert_no_interference("upper", "lower").assert_no_interference("base", "lower"))

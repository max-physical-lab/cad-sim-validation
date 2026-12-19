"""Six telescopic legs, fixed base and freely moving platform, MuJoCo MJCF."""
import math
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

R, PLATE_R, Z, BASE_Z = .09, .075, .12, .005
LENGTH = math.sqrt(R**2 + PLATE_R**2 - 2*R*PLATE_R*math.cos(math.radians(12)+.4) + (Z-BASE_Z)**2)


def build(path=Path(__file__).with_name("physics.xml")):
    root = Element("mujoco", model="stewart")
    SubElement(root, "compiler", angle="radian")
    SubElement(root, "option", timestep=".001", gravity="0 0 0", integrator="implicitfast")
    asset = SubElement(root, "asset")
    SubElement(asset, "mesh", name="bearing", file="components/bearing.stl", scale=".001 .001 .001")
    world = SubElement(root, "worldbody")
    SubElement(world, "geom", type="plane", size="1 1 .01")
    base = SubElement(world, "body", name="base")
    SubElement(base, "geom", type="cylinder", size=".11 .005", rgba=".25 .3 .35 1")
    plate = SubElement(world, "body", name="platform", pos=f"0 0 {Z}")
    SubElement(plate, "freejoint", name="platform_free")
    SubElement(plate, "geom", type="cylinder", size=".08 .005", mass=".3", rgba=".6 .65 .7 1", contype="0", conaffinity="0")
    eq = SubElement(root, "equality")
    acts = SubElement(root, "actuator")
    for i in range(6):
        angle = math.radians(60*i + (12 if i%2 else -12))
        c,s=math.cos(angle),math.sin(angle)
        top_angle = math.radians(60*i) + (-1)**i * .4
        tx, ty = PLATE_R*math.cos(top_angle), PLATE_R*math.sin(top_angle)
        dx, dy = tx-R*c, ty-R*s
        horizontal = math.hypot(dx,dy)
        theta=math.atan2(horizontal,Z-BASE_Z)
        ax, ay = -dy/horizontal, dx/horizontal
        pivot=SubElement(base,"body",name=f"pivot{i}",pos=f"{R*c} {R*s} {BASE_Z}")
        SubElement(pivot,"joint",name=f"yaw{i}",type="hinge",axis="0 0 1",damping=".1")
        SubElement(pivot,"inertial",pos="0 0 0",mass=".005",diaginertia=".000001 .000001 .000001")
        SubElement(pivot,"geom",name=f"bearing{i}",type="mesh",mesh="bearing",mass="0",contype="0",conaffinity="0",rgba=".6 .6 .6 1")
        rod=SubElement(pivot,"body",name=f"rod{i}",quat=f"{math.cos(theta/2)} {ax*math.sin(theta/2)} {ay*math.sin(theta/2)} 0")
        SubElement(rod,"joint",name=f"pitch{i}",type="hinge",axis=f"{ax} {ay} 0",damping=".1")
        SubElement(rod,"geom",type="capsule",fromto=f"0 0 0 0 0 {LENGTH*.6}",size=".003",mass=".025",contype="0",conaffinity="0")
        slider=SubElement(rod,"body",name=f"slider{i}")
        SubElement(slider,"joint",name=f"length{i}",type="slide",axis="0 0 1",range="-.03 .03",damping="2")
        SubElement(slider,"geom",type="capsule",fromto=f"0 0 {LENGTH*.4} 0 0 {LENGTH}",size=".002",mass=".012",contype="0",conaffinity="0")
        SubElement(slider,"site",name=f"tip{i}",pos=f"0 0 {LENGTH}",size=".002")
        SubElement(plate,"site",name=f"target{i}",pos=f"{tx} {ty} 0",size=".002")
        SubElement(eq,"connect",site1=f"tip{i}",site2=f"target{i}",solref=".003 1")
        SubElement(acts,"position",name=f"length{i}",joint=f"length{i}",kp="100",ctrlrange="-.003 .003",ctrllimited="true")
    ElementTree(root).write(path,encoding="unicode")
    return path


if __name__=="__main__":
    print(build())

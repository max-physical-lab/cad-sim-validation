"""Export MJCF dimensions from the same CAD spec."""
from pathlib import Path
import spec as s

L=s.LENGTH_MM/1000
W=s.LINK_WIDTH_MM/1000
H=s.BASE_HEIGHT_MM/1000
xml=f'''<mujoco model="validation_arm">
<compiler angle="radian" meshdir="meshes"/>
<option timestep="{s.DT}" gravity="0 0 {s.GRAVITY}" integrator="implicitfast"/>
<asset><mesh name="link" file="link.stl" scale=".001 .001 .001"/></asset>
<worldbody>
<geom name="floor" type="plane" size="1 1 .1"/>
<body name="base" pos="0 0 {H/2}"><geom type="box" size=".025 .025 {H/2}" rgba=".4 .4 .4 1"/>
<geom name="joint_support" type="cylinder" size=".005 {s.SHOULDER_CLEARANCE_MM/2000}" pos="0 0 {H/2+s.SHOULDER_CLEARANCE_MM/2000}" rgba=".35 .35 .38 1" contype="0" conaffinity="0"/>
<body name="upper" pos="0 0 {H/2+s.SHOULDER_CLEARANCE_MM/1000}"><joint name="shoulder" type="hinge" axis="0 1 0" range="-1.57 1.57" damping="{s.DAMPING}"/>
<geom name="shoulder_cover" type="sphere" size="{s.END_GAP_MM/1000}" mass="0" rgba=".35 .35 .38 1" contype="0" conaffinity="0"/>
<geom name="elbow_cover" type="sphere" size="{s.END_GAP_MM/1000}" pos="0 0 {L}" mass="0" rgba=".35 .35 .38 1" contype="0" conaffinity="0"/>
<geom name="upper_visual" type="mesh" mesh="link" pos="0 0 {L/2}" contype="0" conaffinity="0" mass="0" rgba=".9 .5 .1 1"/>
<geom name="upper_collision" type="box" size="{W/2} {W/2} {(L-2*s.END_GAP_MM/1000)/2}" pos="0 0 {L/2}" density="{s.DENSITY}" group="3"/>
<body name="lower" pos="0 0 {L}"><joint name="elbow" type="hinge" axis="0 1 0" range="-1.57 1.57" damping="{s.DAMPING}"/>
<geom name="lower_visual" type="mesh" mesh="link" pos="0 0 {L/2}" contype="0" conaffinity="0" mass="0" rgba=".9 .5 .1 1"/>
<geom name="lower_collision" type="box" size="{W/2} {W/2} {(L-2*s.END_GAP_MM/1000)/2}" pos="0 0 {L/2}" density="{s.DENSITY}" group="3"/>
<site name="tip" pos="0 0 {L}" size=".004"/></body></body></body></worldbody>
<contact><exclude body1="world" body2="upper"/><exclude body1="upper" body2="lower"/></contact>
<actuator><position name="shoulder" joint="shoulder" kp="{s.KP}"/><position name="elbow" joint="elbow" kp="{s.KP}"/></actuator>
</mujoco>'''
Path(__file__).with_name("arm.xml").write_text(xml)

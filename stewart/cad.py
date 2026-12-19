"""Build a static assembly of a simplified six-leg platform, in millimetres."""
import hashlib
import math
from pathlib import Path
from build123d import Align, Compound, Cylinder, Sphere, Pos, Vector, Axis, import_step, export_step
import model

here = Path(__file__).resolve().parent
source = here / 'components' / 'bearing.step'
if not source.is_file():
    raise FileNotFoundError("Generate bearing with hwparts make bearing -p designation=608 --out components")
bearings = import_step(source)
parts = []
base = Cylinder(110, 10)
base.label='base'
parts.append(base)
plate = Pos(0,0,model.Z*1000)*Cylinder(80,10)
plate.label='platform'
parts.append(plate)
for i in range(6):
    a=math.radians(60*i+(-12 if i%2==0 else 12))
    b=math.radians(60*i)+(-1)**i*.4
    start=Vector(model.R*1000*math.cos(a),model.R*1000*math.sin(a),model.BASE_Z*1000)
    end=Vector(model.PLATE_R*1000*math.cos(b),model.PLATE_R*1000*math.sin(b),model.Z*1000)
    v=end-start
    theta=math.degrees(math.acos(v.Z/v.length))
    axis=Vector(-v.Y,v.X,0).normalized()
    # Match the two physical capsule geoms at zero extension.
    for name, radius, begin, finish in (('outer',3.,0.,.6),('inner',2.,.4,1.)):
        length=v.length*(finish-begin)
        body=Cylinder(radius,length,align=(Align.CENTER,Align.CENTER,Align.MIN))
        body=body.fuse(Sphere(radius),Pos(0,0,length)*Sphere(radius))
        body=body.translate((0,0,begin*v.length)).rotate(Axis((0,0,0),axis),theta).translate(start)
        bb=body.bounding_box()
        aa=start+v*begin
        zz=start+v*finish
        lo,hi,aav,zzv=tuple(bb.min),tuple(bb.max),tuple(aa),tuple(zz)
        for k in range(3):
            assert abs(lo[k]-(min(aav[k],zzv[k])-radius)) < 1e-5
            assert abs(hi[k]-(max(aav[k],zzv[k])+radius)) < 1e-5
        body.label=f'{name}{i}'
        parts.append(body)
    bearing = bearings.translate(start)
    bearing.label=f'bearing{i}'
    parts.append(bearing)

assembly=Compound(children=parts,label='stewart_static')
assert assembly.is_valid
export_step(assembly,here/'assembly.step')
print('valid',assembly.is_valid,'solids',len(assembly.solids()),'asset',str(source))

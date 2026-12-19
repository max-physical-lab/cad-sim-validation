"""Checks MJCF closure, actuation and controllability independently of the CAD."""
import math
import mujoco as mj
import numpy as np
import model

m=mj.MjModel.from_xml_path(str(model.build()))
d=mj.MjData(m)
mj.mj_forward(m,d)
def sid(name):
    return mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,name)
def error():
    return max(np.linalg.norm(d.site_xpos[sid(f"tip{i}")]-d.site_xpos[sid(f"target{i}")]) for i in range(6))
home=error()
assert home<1e-8, home
targets=np.array([d.site_xpos[sid(f"target{i}")] for i in range(6)])
tips=targets - np.array([0,0,model.Z])
base=np.array([[model.R*math.cos(math.radians(60*i+(-12 if i%2==0 else 12))),model.R*math.sin(math.radians(60*i+(-12 if i%2==0 else 12))),model.BASE_Z] for i in range(6)])
u=(targets-base)/np.linalg.norm(targets-base,axis=1)[:,None]
J=np.column_stack((u,np.cross(tips,u)))
sv=np.linalg.svd(J,compute_uv=False)
assert min(sv)>1e-4,sv
start=d.xpos[mj.mj_name2id(m,mj.mjtObj.mjOBJ_BODY,"platform")].copy()
d.ctrl[:]=[.005,-.003,.004,-.002,.003,-.004]
for i in range(3000):
    mj.mj_step(m,d)
end=d.xpos[mj.mj_name2id(m,mj.mjtObj.mjOBJ_BODY,"platform")]
assert np.linalg.norm(end-start)>1e-4
assert error()<1e-3, error()
print("home residual m",home,"minimum Jacobian singular value",min(sv),"end residual m",error(),"platform displacement m",np.linalg.norm(end-start))

def segment_gap(a,b,c,e):
    u,v=b-a,e-c
    w=a-c
    A,B,C,D,E=np.dot(u,u),np.dot(u,v),np.dot(v,v),np.dot(u,w),np.dot(v,w)
    def dist(x,y):
        return np.linalg.norm((a+x*u)-(c+y*v))
    candidates=[dist(0,np.clip(E/C,0,1)),dist(1,np.clip((E+B)/C,0,1)),
                dist(np.clip(-D/A,0,1),0),dist(np.clip((B-D)/A,0,1),1)]
    denom=A*C-B*B
    if abs(denom)>1e-15:
        x,y=(B*E-C*D)/denom,(A*E-B*D)/denom
        if 0<=x<=1 and 0<=y<=1:
            candidates.append(dist(x,y))
    return min(candidates)

def nonadjacent_clearance():
    starts=[d.xpos[mj.mj_name2id(m,mj.mjtObj.mjOBJ_BODY,f'rod{i}')].copy() for i in range(6)]
    ends=[d.site_xpos[sid(f'tip{i}')].copy() for i in range(6)]
    return min(segment_gap(starts[i],ends[i],starts[j],ends[j])-.006 for i in range(6) for j in range(i+1,6))

min_clearance=math.inf
# Each independent actuator visits both ends of the demonstrated ±3 mm command range.
for leg in range(6):
    for amount in np.linspace(-.003, .003, 7):
        d.ctrl[:]=0
        d.ctrl[leg]=amount
        for _ in range(2000):
            mj.mj_step(m,d)
        mj.mj_forward(m,d)
        min_clearance=min(min_clearance,nonadjacent_clearance())
        assert min_clearance>0, (leg,amount,min_clearance)
        assert error()<.0001, (leg,amount,error())
        assert np.isfinite(d.qpos).all()
print('swept all six actuators over seven targets from -3 mm to +3 mm; conservative leg clearance m',min_clearance)

# Negative control verifies closure measurement is sensitive to a damaged anchor.
m.site_pos[sid('target0'),0] += .01
mj.mj_forward(m,d)
assert error()>.009
print('negative control detected 10 mm displaced anchor')

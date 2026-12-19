"""Map simulated MuJoCo state onto a separate hwc-compatible viewer tree."""
import math
import mujoco as mj
import numpy as np

def transfer(pm, pd, vm, vd):
    for i in range(vm.njnt):
        name=mj.mj_id2name(vm,mj.mjtObj.mjOBJ_JOINT,i)
        if name and not name.startswith('view_'):
            src=mj.mj_name2id(pm,mj.mjtObj.mjOBJ_JOINT,name)
            if src<0:
                raise ValueError(f'missing physical joint {name}')
            vd.qpos[vm.jnt_qposadr[i]]=pd.qpos[pm.jnt_qposadr[src]]
    bid=mj.mj_name2id(pm,mj.mjtObj.mjOBJ_BODY,'platform')
    x,y,z=pd.xpos[bid]
    # Nested X, Y, Z hinges compose Rx @ Ry @ Rz.
    r=pd.xmat[bid].reshape((3,3))
    ry=math.asin(max(-1., min(1.,r[0,2])))
    if abs(math.cos(ry))<1e-7:
        raise ValueError('viewer Euler representation at gimbal lock')
    rx=math.atan2(-r[1,2],r[2,2])
    rz=math.atan2(-r[0,1],r[0,0])
    import model
    for name,value in zip(('px','py','pz','rx','ry','rz'),(x,y,z-model.Z,rx,ry,rz),strict=True):
        jid=mj.mj_name2id(vm,mj.mjtObj.mjOBJ_JOINT,'view_'+name)
        vd.qpos[vm.jnt_qposadr[jid]]=value
    mj.mj_forward(vm,vd)

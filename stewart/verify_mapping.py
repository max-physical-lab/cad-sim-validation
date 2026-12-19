import mujoco as mj
import numpy as np
import model,view,mapping
import json
from hwc.kin import fk

pm=mj.MjModel.from_xml_path(str(model.build()))
vm=mj.MjModel.from_xml_path(str(view.build()))
pd,vd=mj.MjData(pm),mj.MjData(vm)
robot=json.loads((model.Path(__file__).parent / "assets/robot.json").read_text())
zero=mj.MjData(vm)
mj.mj_forward(vm,zero)
body_names=[b["name"] for b in robot["kin"]["bodies"]]
maxpos=maxrot=maxwire=maxwire_rot=0.
for k in range(2001):
    if k:
        pd.ctrl[:]=np.sin(k*.003+np.arange(6))*.004
        mj.mj_step(pm,pd)
    else:
        mj.mj_forward(pm,pd)
    if k%100: continue
    mj.mj_forward(pm,pd)
    mapping.transfer(pm,pd,vm,vd)
    q=[]
    for joint in robot["joints"]:
        jid=mj.mj_name2id(vm,mj.mjtObj.mjOBJ_JOINT,joint["name"])
        value=vd.qpos[vm.jnt_qposadr[jid]]
        q.append(value*1000 if joint["type"]=="slide" else value)
    transforms=fk(robot,q)
    for name in ['platform',*[f'rod{i}' for i in range(6)],*[f'slider{i}' for i in range(6)]]:
        a=mj.mj_name2id(pm,mj.mjtObj.mjOBJ_BODY,name)
        b=mj.mj_name2id(vm,mj.mjtObj.mjOBJ_BODY,name)
        kbody=body_names.index(name)
        home=np.append(zero.xpos[b]*1000,1.)
        predicted=(transforms[kbody]@home)[:3]
        maxwire=max(maxwire,np.linalg.norm(predicted-pd.xpos[a]*1000))
        rot=transforms[kbody][:3,:3] @ zero.xmat[b].reshape((3,3))
        maxwire_rot=max(maxwire_rot,np.max(np.abs(rot-pd.xmat[a].reshape((3,3)))))
        maxpos=max(maxpos,np.linalg.norm(pd.xpos[a]-vd.xpos[b]))
        maxrot=max(maxrot,np.max(np.abs(pd.xmat[a]-vd.xmat[b])))
assert maxpos<1e-8 and maxrot<1e-8 and maxwire<1e-5 and maxwire_rot<1e-8,(maxpos,maxrot,maxwire,maxwire_rot)
print("hwc wire FK max position error mm",maxwire,"rotation matrix error",maxwire_rot)
print('21 physical snapshots, all 13 bodies, max position m',maxpos,'max rotation matrix error',maxrot)

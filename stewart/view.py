"""Construct viewer tree for hwc/1; physics remains physics.xml."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import model

HERE=Path(__file__).resolve().parent

def build():
    tree=ET.parse(model.build())
    root=tree.getroot()
    world=root.find('worldbody')
    base=world.find("body[@name='base']")
    plate=world.find("body[@name='platform']")
    world.remove(plate)
    plate.remove(plate.find('freejoint'))
    parent=base
    for kind,axis,name in (('slide','1 0 0','px'),('slide','0 1 0','py'),('slide','0 0 1','pz'),('hinge','1 0 0','rx'),('hinge','0 1 0','ry'),('hinge','0 0 1','rz')):
        if name == 'rx':
            parent=ET.SubElement(parent,'body',name='view_origin',pos=f'0 0 {model.Z}')
        child=ET.SubElement(parent,'body',name='view_'+name)
        ET.SubElement(child,'joint',name='view_'+name,type=kind,axis=axis)
        ET.SubElement(child,'inertial',pos='0 0 0',mass='.0001',diaginertia='.000001 .000001 .000001')
        parent=child
    plate.set('pos','0 0 0')
    parent.append(plate)
    for tag in ('equality','actuator'):
        el=root.find(tag)
        if el is not None:
            root.remove(el)
    path=HERE/'view.xml'
    tree.write(path,encoding='unicode')
    (HERE/'actuators.json').write_text(json.dumps({'description':'physics.xml owns actual position actuators'}))
    (HERE/'hwc.json').write_text(json.dumps({'schema':'hwc.config/1','id':'stewart_demo','assets':'assets','scenes':{'default':'view.xml'},'base':{'kind':'fixed','body':'base'},'joints':None,'rate':{'frame_hz':50,'ctrl_hz':100},'actuators':{'kind':'external','spec':'actuators.json'},'modes':['simulate']},indent=2))
    return path

if __name__=='__main__':
    print(build())

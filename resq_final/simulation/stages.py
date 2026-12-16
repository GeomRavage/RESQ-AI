"""Simulation-only choreography. No operational emergency instructions.
Adapter methods perform actual Gazebo create/set_pose/remove service calls.
"""
import time
import xml.etree.ElementTree as ET
COLORS={'medical':(.95,.95,.95),'traffic':(.10,.12,.20),'fire':(.65,.02,.04),'rescue':(.65,.15,.60),'tow':(.65,.55,.15)}
SERVICE_ORDER=('medical','fire','traffic','rescue','tow')
CREW=('officer1','officer2','medic1','medic2')
EXTRAS=CREW+('barrier','patient','water')

def perform(adapter,zone,stage,services,flags):
    if zone not in ('Z1','Z2','Z3') or stage not in ('arrive','secure','suppress','rescue','tow','depart'):raise ValueError('Invalid stage')
    chosen=set(services); hazards=set(flags)
    if not chosen<=set(SERVICE_ORDER):raise ValueError('Invalid department')
    x=adapter.zone_x(zone)
    def name(s):return zone+'_response_'+s
    def frame(positions):
        if hasattr(adapter,'move_group'):
            adapter.move_group(positions)
        else:
            for position in positions:
                adapter.move(*position)
    selected=[s for s in SERVICE_ORDER if s in chosen]
    def bay(j):
        return x+(-2.8 if j%2==0 else 2.8), -6.5-7*(j//2)
    def walk(role,service,target,reverse=False):
        bx,by=bay(selected.index(service))
        start=(bx+(-1.47 if bx>x else 1.47),by+(1 if role.endswith('1') else -1))
        if not reverse:
            adapter.spawn(name(role),zone,COLORS[service],kind='officer' if service=='traffic' else 'paramedic')
        for i in range(21):
            t=1-i/20 if reverse else i/20
            adapter.move(name(role),start[0]+t*(target[0]-start[0]),start[1]+t*(target[1]-start[1]),.015)
            time.sleep(.085)
        if reverse: adapter.remove(name(role),missing_ok=True)
    posts=(('officer1',(x-1.36,-3.6)),('officer2',(x+1.36,-3.6)))
    demo = 'fire' in chosen and 'fire' in hazards and hasattr(adapter,'spray')
    if stage=='arrive':
        # Remove old response models (e.g. a revised plan), not incident actors.
        for s in SERVICE_ORDER+EXTRAS: adapter.remove(name(s),missing_ok=True)
        frames=60 if demo else 36
        for j,s in enumerate(selected):
            adapter.spawn(name(s),zone,COLORS[s],kind='truck' if s in ('fire','tow') else 'car')
            bx,by=bay(j)
            adapter.move(name(s),bx,by-21,.65)
        for k in range(1,frames+1):
            remaining=21*(1-k/frames)**1.5
            frame([(name(s),bay(j)[0],bay(j)[1]-remaining,.65) for j,s in enumerate(selected)])
            time.sleep(.23 if demo else .15)
        if demo:
            time.sleep(3)
        return 'Approved response models arrived at the staged incident'
    if stage=='secure':
        if 'traffic' not in chosen:raise ValueError('Traffic department not approved')
        adapter.spawn(name('barrier'),zone,(.9,.9,.9),kind='barrier');adapter.move(name('barrier'),x,-2.96,.35)
        for role,target in posts: walk(role,'traffic',target)
        return 'Police team on scene with two officers and barrier'
    if stage=='suppress':
        if 'fire' not in chosen:raise ValueError('Fire department not approved')
        if demo:
            truck_index = [s for s in SERVICE_ORDER if s in chosen].index('fire')
            nozzle = (*bay(truck_index),2.0)
            return adapter.spray(zone,nozzle)
        adapter.move(zone+'_fire',x,0,-15);adapter.move(zone+'_smoke',x,0,-15)
        return 'Staged flame and smoke geometry removed from camera view'
    if stage=='rescue':
        if not chosen & {'medical','rescue'}:raise ValueError('Medical or rescue department not approved')
        service='medical' if 'medical' in chosen else 'rescue'
        bx,by=bay(selected.index(service))
        for i,dx in enumerate((-.54,.54),1):
            walk(f'medic{i}',service,(x+dx,-5.20))
        adapter.spawn(name('patient'),zone,(.85,.85,.85),kind='patient')
        # Carry the stretcher through the central aisle to the rear doors.
        for k in range(41):
            t=k/40
            u=x+(bx-x)*max(0,(t-.75)*4)
            v=-5.20+(by+1.5)*min(1,t/.75)
            frame([(name('patient'),u,v,.86),(name('medic1'),u-.54,v,.015),
                   (name('medic2'),u+.54,v,.015)])
            time.sleep(.12)
        for role in ('patient','medic1','medic2'): adapter.remove(name(role),missing_ok=True)
        return 'Two paramedics transferred the simulated patient to '+service
    if stage=='tow':
        if 'tow' not in chosen or 'traffic' not in chosen:raise ValueError('Towing and traffic departments must be approved')
        if not hazards & {'collision','overturned'}:raise ValueError('No observed vehicle hazard')
        if hasattr(adapter,'clear_road'):
            return adapter.clear_road(zone,hazards)
        # Move both staged vehicles away after fire / rescue stages completed.
        for k in range(1,13):
            adapter.move(zone+'_blue',x-1.2,-1.6-14*k/12,.65)
            adapter.move(zone+'_green',x+1.2,1.6-14*k/12,.65)
            time.sleep(.12)
        adapter.move(zone+'_blue',x,0,-15);adapter.move(zone+'_green',x,0,-15)
        return 'Staged collision vehicles cleared from the road'
    if demo:
        time.sleep(4)
    if 'traffic' in chosen:
        adapter.remove(name('barrier'),missing_ok=True)
        for role,target in posts: walk(role,'traffic',target,True)
    for k in range(1,25):
        for j,s in enumerate(selected):
            if s=='tow' and hasattr(adapter,'clear_road') and hazards & {'collision','overturned'}:
                continue
            bx,by=bay(j)
            adapter.move(name(s),bx,by-21*(k/24)**1.4,.65)
        time.sleep(.14)
    for s in SERVICE_ORDER+EXTRAS: adapter.remove(name(s),missing_ok=True)
    return 'Response actors departed; human must verify and close'

# All geometry is generated here rather than downloaded.
def model_xml(name,kind,color,x,y,z):
    service = name.rsplit("_",1)[-1]
    if kind in ("officer","paramedic"):
        from city_models import actor_xml
        return actor_xml(name,kind,position=(x,y,z))
    if kind in ("car","truck") and service in SERVICE_ORDER:
        from city_models import actor_xml
        # Response paths use +Y as their forward direction.
        sdf = ET.fromstring(actor_xml(name,service,position=(x,y,z)))
        ET.SubElement(sdf.find("model/link"),"pose").text="0 0 -.65 0 0 1.57079632679"
        return ET.tostring(sdf,encoding="unicode")
    size={'truck':'1.9 4.8 1.35','car':'1.65 3.6 .8','barrier':'3.8 .22 .55','patient':'.42 1.4 .28'}[kind]
    c=' '.join(map(str,color))+' 1'
    parts=f'<visual name="body"><geometry><box><size>{size}</size></box></geometry><material><ambient>{c}</ambient><diffuse>{c}</diffuse></material></visual>'
    if kind in ('car','truck'):
        parts+='<visual name="cab"><pose>0 .8 .65 0 0 0</pose><geometry><box><size>1.35 1.1 .65</size></box></geometry><material><ambient>.20 .22 .25 1</ambient><diffuse>.20 .22 .25 1</diffuse></material></visual>'
        parts+='<visual name="lightbar"><pose>0 .55 1.1 0 0 0</pose><geometry><box><size>1.1 .22 .16</size></box></geometry><material><ambient>.95 .95 .95 1</ambient><diffuse>.95 .95 .95 1</diffuse><emissive>.6 .6 .6 1</emissive></material></visual>'
        for j,(a,b) in enumerate([(-.8,-1.15),(.8,-1.15),(-.8,1.15),(.8,1.15)]):
            parts+=f'<visual name="wheel{j}"><pose>{a} {b} -.3 0 1.5708 0</pose><geometry><cylinder><radius>.36</radius><length>.22</length></cylinder></geometry><material><ambient>.04 .04 .04 1</ambient><diffuse>.04 .04 .04 1</diffuse></material></visual>'
    return f'<sdf version="1.8"><model name="{name}"><static>true</static><pose>{x} {y} {z} 0 0 0</pose><link name="body">{parts}</link></model></sdf>'

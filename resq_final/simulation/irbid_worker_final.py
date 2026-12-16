"""Wrapper for your teammate's original Gazebo worker. Does not modify its files.
Uses original Irbid.move/send/frame mapping and original scenario choreography.
"""
import json,sys,os,math,time,threading
from pathlib import Path
REPO=Path(__file__).resolve().parents[2];sys.path.insert(0,str(REPO))
from stages import perform,model_xml,SERVICE_ORDER,EXTRAS
import irbid_agent,irbid_worker
from resq_effects import Effects, flames, plume, shop, water, vent, impact_detail
from irbid_traffic import EntityFactory_V
from resq_assets import ZONES, model, pose, visual
from irbid_traffic import Boolean, Entity, EntityFactory, Pose
from gz.msgs10.gui_camera_pb2 import GUICamera
from gz.msgs10.cameratrack_pb2 import CameraTrack


def focus(app, zone, asset=None):
    pitch,yaw=math.pi/4,math.pi/2
    if asset is None:
        x,y,z,_,_=app.frames[zone]
        distance,title=22,zone
        eye=(x,y-distance,z+distance)
    else:
        records=json.loads((REPO/'boxed_irbid/landmarks.json').read_text())
        record=next((r for r in records if r.get('id')==asset),None)
        if record is None:
            raise ValueError('Unknown city marker')
        title=record['title']
        if 'eye' in record:
            eye,pitch,yaw=record['eye'],record['pitch'],record['yaw']
        else:
            x,y,z=record['x'],record['y'],record['anchor']
            distance=46 if record['badge']=='R' else 53
            eye=(x,y-distance,z+distance)
    request=GUICamera()
    pose=request.pose
    pose.position.x,pose.position.y,pose.position.z=eye
    pose.orientation.x=-math.sin(yaw/2)*math.sin(pitch/2)
    pose.orientation.y=math.cos(yaw/2)*math.sin(pitch/2)
    pose.orientation.z=math.sin(yaw/2)*math.cos(pitch/2)
    pose.orientation.w=math.cos(yaw/2)*math.cos(pitch/2)
    node=irbid_agent.Node()
    confirmed=threading.Event()
    def observe(received):
        p=received.position
        if math.dist((p.x,p.y,p.z),eye)<1:
            confirmed.set()
    topic='/gui/camera/pose'
    node.subscribe(Pose,topic,observe)
    try:
        tracker=node.advertise('/gui/track',CameraTrack)
        tracking=CameraTrack(track_mode=CameraTrack.NONE)
        tracker.publish(tracking)
        time.sleep(.15)
        tracker.publish(tracking)
        ok,reply=node.request('/gui/move_to/pose',request,GUICamera,Boolean,2500)
        if not ok or not reply.data or not confirmed.wait(5):
            raise RuntimeError('Open the Gazebo city viewer and try focusing again')
    finally:
        node.unsubscribe(topic)
    return f'Gazebo viewpoint confirmed over {title}'


class IrbidAdapter:
    def __init__(self,app):self.app=app
    def zone_x(self,z):return ZONES[z]
    def move(self,*a):return self.app.move(*a)
    def move_group(self,positions):
        self.app.move_group(positions)

    def clear_models(self,names):
        for model_name in names:
            self.remove(model_name,missing_ok=True)
        deadline=time.monotonic()+8
        while set(names).intersection(self.app.state()['xyz']):
            if time.monotonic()>deadline:
                raise RuntimeError("Gazebo did not confirm removal of "+str(names))
            time.sleep(.1)

    def clear_road(self,zone,hazards):
        """Recover cars along the open side of the staged road, one per pass."""
        x=ZONES[zone]
        truck=zone+'_response_tow'
        blue,green=zone+'_blue',zone+'_green'
        self.clear_models([zone+'_response_barrier'])
        # The green reference vehicle is parked beyond the rollover.
        targets=[green,blue] if 'collision' in hazards else [blue]
        if green not in targets:
            self.clear_models([green])
        for target in targets:
            cx,cy,_=self.local_position(zone,target)
            for i in range(25):
                t=i/24
                self.move(truck,cx,cy+5.1+15*(1-t)**2,.65)
                time.sleep(.10)
            if 'overturned' in hazards and target==blue:
                for i in range(17):
                    angle=(1-i/16)*math.pi/2
                    self.move(blue,cx,cy,.65+.35*math.sin(angle),0,angle,angle)
                    time.sleep(.1)
            for i in range(41):
                distance=21*(i/40)**1.45
                self.move_group([(truck,cx,cy+5.1+distance,.65),
                                 (target,cx,cy+distance,.65,0,0,math.pi if target==green else 0)])
                time.sleep(.13)
            self.clear_models([target])
        self.clear_models([truck,zone+'_impact'])
        return 'Gazebo confirmed recovery and removal of staged vehicles'

    def spawn(self,name,zone,color,kind):
        u,v,h,*_=self.app.frames[zone]
        self.app.send('create',EntityFactory(sdf=model_xml(name,kind,color,u,v,h-15)))
    def remove(self,name,missing_ok=False):
        if missing_ok and name not in self.app.state()['xyz']:return
        self.app.send('remove',Entity(name=name,type=Entity.MODEL))

    def local_position(self, zone, actor):
        x,y,z=self.app.state()['xyz'][actor]
        u,v,h,yaw,slope=self.app.frames[zone]
        dx,dy=x-u,y-v
        across=-dx*math.sin(yaw)+dy*math.cos(yaw)
        return (ZONES[zone]+dx*math.cos(yaw)+dy*math.sin(yaw), across, z-h-slope*across)

    def stop_effects(self,zone):
        fx=getattr(self.app,'effects',{}).pop(zone,None)
        if fx:
            fx.finish()
        self.clear_models([zone+'_'+key for key in ('flame1','flame2','plume1','plume2','plume3','shop','vent','impact')])

    def start_effects(self,zone,event):
        fx=Effects(self.app,zone,event)
        u,v,h,*_=self.app.frames[zone]
        extra={zone+f'_plume{k}':plume(k,fx.steam) for k in range(1,4)}
        if not fx.steam:
            extra.update({zone+f'_flame{k}':flames(k) for k in (1,2)})
        if fx.steam:
            extra[zone+'_vent']=vent()
        if fx.store:
            extra[zone+'_shop']=shop()
        models=[EntityFactory(sdf='<sdf version="1.8">'+model(key,pose(u,v,h-15),parts)+'</sdf>')
                for key,parts in extra.items()]
        self.app.send('create_multiple',EntityFactory_V(data=models))
        if fx.steam:
            self.move(zone+'_vent',ZONES[zone]+4.6,.48,0)
        if fx.store:
            self.move(zone+'_shop',ZONES[zone]+4.85,0,0)
        if not hasattr(self.app,'effects'):
            self.app.effects={}
        self.app.effects[zone]=fx
        expected=set(extra)|{zone+'_fire',zone+'_smoke'}
        deadline=time.monotonic()+6
        while not expected.issubset(self.app.state()['xyz']):
            if time.monotonic()>deadline:
                self.app.effects.pop(zone,None)
                raise RuntimeError('Missing Gazebo effects: '+str(expected-set(self.app.state()['xyz'])))
            time.sleep(.1)
        self.move_group(fx.positions(0))
        fx.thread.start()

    def spray(self,zone,nozzle):
        fx=self.app.effects[zone]
        fx.finish()
        name=zone+'_response_water'
        self.remove(name,missing_ok=True)
        source=(ZONES[zone]+(4.3 if fx.store else .47),0,1.3)
        nozzle=(nozzle[0]+.24,nozzle[1]+.78,2.82)
        delta=tuple(b-a for a,b in zip(nozzle,source))
        u,v,h,*_=self.app.frames[zone]
        xml=model(name,pose(u,v,h-15),water(delta))
        self.app.send('create',EntityFactory(sdf='<sdf version="1.8">'+xml+'</sdf>'))
        try:
            for i in range(105):
                fraction=i/104
                self.app.scenarios[zone]['progress']=round(100*fraction)
                jet=(name,*nozzle,.017*math.sin(i*.6),.025*math.cos(i*.42),.052*math.sin(i*.21))
                self.move_group([jet,*fx.positions(i*.19,fraction)])
                time.sleep(.18)
            self.clear_models(fx.names)
            self.app.effects.pop(zone,None)
        finally:
            self.remove(name)
        return 'Water spray completed and Gazebo confirmed flame and smoke removal'

old_run=irbid_agent.Irbid.run;old_state=irbid_agent.Irbid.state

def run(self,event,zone='Z1'):
    if not event.startswith('resq-final:'):return old_run(self,event,zone)
    job=json.loads(event[len('resq-final:'):]);result={'id':job['id'],'ok':False,'detail':''}
    try:
        if zone!=job['zone']:raise ValueError('Zone mismatch')
        if job['action']=='focus':
            detail=focus(self,zone,job["payload"].get("asset"))
        elif job['action']=='scene':
            event=job['payload']['event']
            adapter=IrbidAdapter(self)
            if event!='add-fire':
                adapter.stop_effects(zone)
            old_run(self,event,zone,validated_dashboard=True)
            if event in ('collision','collision-fire','escalation'):
                name=zone+'_impact'
                u,v,h,yaw,slope=self.frames[zone]
                xml=model(name,pose(u,v,h,math.atan(slope),0,yaw),impact_detail())
                self.send('create',EntityFactory(sdf='<sdf version="1.8">'+xml+'</sdf>'))
            if event in ('fire','steam','add-fire','collision-fire'):
                adapter.start_effects(zone,event)
            scene=self.scenarios.get(zone,{})
            if job['payload'].get('display_event')=='escalation':
                scene.update(event='escalation',status='waiting_approval')
            elif event=='add-fire':
                scene.update(event='collision-fire',status='active')
            if event=='reset':
                adapter=IrbidAdapter(self)
                for role in SERVICE_ORDER+EXTRAS:
                    adapter.remove(f'{zone}_response_{role}',missing_ok=True)
            detail='Irbid scenario applied; camera agent analyzes independently'
        else:
            stage=job['action']
            scene=self.scenarios.setdefault(zone,{'event':'response'})
            scene.update(status=stage,incident=job['incident'],revision=job['revision'])
            scene.pop('progress',None)
            adapter=IrbidAdapter(self)
            detail=perform(adapter,zone,stage,job['payload']['services'],job['payload']['flags'])
            if stage=='depart':
                adapter.stop_effects(zone)
                adapter.clear_models([zone+'_'+role for role in ('blue','green','fire','smoke')])
                adapter.clear_models([zone+'_response_'+role for role in SERVICE_ORDER+EXTRAS])
                scene['status']='ready_to_close'
            else:
                scene['status']=stage+'_complete'
        result.update(ok=True,detail=detail)
    except Exception as e:result['detail']=str(e)
    self._resq_final_ack=result

def state(self):
    value=old_state(self);value['final_ack']=getattr(self,'_resq_final_ack',None);return value

irbid_agent.Irbid.run=run;irbid_agent.Irbid.state=state
if __name__=='__main__':irbid_worker.main()

"""Check actor pivots and wheel contacts with the SDF that the Irbid driver uses."""
import math
import xml.etree.ElementTree as ET
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from irbid_traffic import Vehicle
from resq_final.simulation.city_models import actor_xml


def check_actor(kind):
    model=ET.fromstring(actor_xml("check",kind))
    wheels=[v for v in model.findall(".//visual") if v.get("name").startswith("tire_")]
    assert len(wheels)==(2 if "motorcycle" in kind else 4),kind
    for v in wheels:
        x,y,z,roll,_,_=map(float,v.findtext("pose").split())
        radius=float(v.findtext("geometry/cylinder/radius"))
        assert abs(z-radius)<1e-8 and abs(roll-math.pi/2)<1e-8,(kind,x,y,z,radius)
    return len(wheels)


def check_turn(index,kind):
    samples=[[8*math.cos(a),8*math.sin(a),a*.4,4] for a in [n*.08 for n in range(35)]]
    vehicle=Vehicle(index,samples,kind)
    yaw=[]
    for d in (0,5,10,15):
        vehicle.distance=d
        p=vehicle.pose()
        q=p.orientation
        vx=1-2*(q.y*q.y+q.z*q.z)
        vy=2*(q.x*q.y+q.z*q.w)
        nxt=vehicle.at(d+.6)
        assert (nxt[0]-p.position.x)*vx+(nxt[1]-p.position.y)*vy>0,(kind,index,d)
        yaw.append(round(math.atan2(vy,vx),2))
    assert len(set(yaw))==len(yaw),(kind,yaw)


def check_live():
    """Run temporary model checks along a real turn near the street inspection camera."""
    import json
    import time
    from irbid_traffic import Node, WORLD, EntityFactory, Entity, Boolean, Pose, Pose_V
    root=Path(__file__).resolve().parent/"boxed_irbid"
    paths=json.loads((root/"routes.json").read_text())
    view=next(r for r in json.loads((root/"landmarks.json").read_text()) if "eye" in r)
    center=view["x"],view["y"]
    choices=[]
    for path in paths:
        for i,p in enumerate(path[2:-9],2):
            if math.dist(p[:2],center)>67:
                continue
            a,b=path[i+4],path[i+8]
            u=math.atan2(a[1]-p[1],a[0]-p[0])
            v=math.atan2(b[1]-a[1],b[0]-a[0])
            turn=abs(math.remainder(v-u,math.tau))
            if turn>.22:
                choices.append((math.dist(p[:2],center)+math.dist(a[:2],center),path[i-2:i+10]))
    assert choices,"No test turn near the street camera"
    section=min(choices,key=lambda option:option[0])[1]
    node=Node()
    latest={}
    def receive(msg):
        for p in msg.pose:
            if p.name.startswith("geometry_review_"):
                latest[p.name]=(p.position.x,p.position.y,p.position.z,p.orientation.z,p.orientation.w)
    assert node.subscribe(Pose_V,WORLD+"pose/info",receive)

    def send(action,request):
        ok,result=node.request(WORLD+action,request,type(request),Boolean,3500)
        assert ok and result.data,action

    for style in ("compact","sedan","hatchback","suv","pickup","van","utility","bus","motorcycle",
                  "police_motorcycle","fire","medical","rescue","traffic","tow"):
        kind = "motorcycle" if "motorcycle" in style else "bus" if style=="bus" else "car"
        v=Vehicle(0,section,kind)
        v.name="geometry_review_"+style
        v.distance=1.5
        send("create",EntityFactory(sdf=actor_xml(v.name,style),pose=v.pose()))
        try:
            observed=[]
            for d in (1.5,v.s[-1]*.30,v.s[-1]*.59,v.s[-1]*.80):
                v.distance=d
                request=v.pose()
                send("set_pose",request)
                deadline=time.monotonic()+2
                target=(request.position.x,request.position.y,request.position.z)
                while time.monotonic()<deadline:
                    actual=latest.get(v.name)
                    if actual and math.dist(actual[:3],target)<.04:
                        observed.append(actual)
                        break
                    time.sleep(.027)
                else:
                    raise AssertionError(f"No Gazebo pose confirmation for {style} at {d:.2f} m")
            headings=[math.atan2(2*q[3]*q[4],1-2*q[3]**2) for q in observed]
            assert abs(math.remainder(headings[-1]-headings[0],math.tau))>.10, (style,headings)
            print(style,"park and turn confirmed by Gazebo",flush=True)
        finally:
            send("remove",Entity(name=v.name,type=Entity.MODEL))

if __name__=="__main__" and "--live" in sys.argv:
    check_live()
elif __name__=="__main__":
    styles=("compact","sedan","hatchback","suv","pickup","van","utility","bus","motorcycle",
            "police_motorcycle","fire","medical","rescue","traffic","tow")
    for role in styles:
        print(role,check_actor(role),"grounded tires")
    for kind,count in (("car",7),("bus",1),("motorcycle",1)):
        for index in range(count):
            check_turn(index,kind)
    print("All traffic classes face their direction of travel through the test turn.")

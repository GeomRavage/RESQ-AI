"""Scripted, repeatable Gazebo scenes. The agent never receives scenario names.
Cars approach and touch; this is staged kinematics, not a crash dynamics model.
"""
import argparse, subprocess, time, math, re
if __package__:
    from .make_world import ZONES
else:
    from make_world import ZONES
EVENTS = ('collision','collision-fire','escalation','add-fire','fire','steam','overturned','normal','reset','simultaneous')


def move(name,x,y,z=.65,roll=0,pitch=0,yaw=0):
    # quaternion for roll around X followed by yaw around Z
    cr,sr=math.cos(roll/2),math.sin(roll/2); cp,sp=math.cos(pitch/2),math.sin(pitch/2); cy,sy=math.cos(yaw/2),math.sin(yaw/2)
    request=f'name: "{name}" position: {{x: {x} y: {y} z: {z}}} orientation: {{x: {sr*cp*cy-cr*sp*sy} y: {cr*sp*cy+sr*cp*sy} z: {cr*cp*sy-sr*sp*cy} w: {cr*cp*cy+sr*sp*sy}}}'
    result=subprocess.run(['gz','service','-s','/world/resq_city/set_pose','--reqtype','gz.msgs.Pose','--reptype','gz.msgs.Boolean','--timeout','2000','--req',request],capture_output=True,text=True,timeout=5)
    if result.returncode or not re.search(r'data:\s*true',result.stdout,re.I): raise RuntimeError(f'Gazebo pose update failed for {name}: {result.stdout} {result.stderr}')
def reset(zone):
    x=ZONES[zone]; move(zone+'_blue',x-1,-7);move(zone+'_green',x+1,7,yaw=math.pi);move(zone+'_fire',x,0,-10);move(zone+'_smoke',x,0,-10)
def crash(zone):
    x=ZONES[zone]; move(zone+'_blue',x,-7);move(zone+'_green',x,7,yaw=math.pi)
    for frame in range(1,29):
        t=frame/28
        d=7-5.27*(1.36*t-.36*t*t)
        offset=.39-.23*t
        move(zone+'_blue',x-offset,-d,pitch=.025*t,yaw=-.042*t)
        move(zone+'_green',x+offset,d,pitch=.032*t,yaw=math.pi-.055*t)
        time.sleep(.09)
    for frame in range(1,13):
        t=frame/12
        rebound=.12*(1-math.exp(-5*t))
        rock=.115*math.sin(10*t)*math.exp(-3*t)
        move(zone+'_blue',x-.16,-1.73-rebound,roll=rock,pitch=-rock,yaw=-.042-.065*t)
        move(zone+'_green',x+.16,1.73+rebound,roll=-rock,pitch=-rock,yaw=math.pi-.055-.055*t)
        time.sleep(.069)
    print('Cars in contact. Camera agent should assess collision evidence.',flush=True)
def flames(zone,shop=False):
    x=ZONES[zone]+(4.3 if shop else .85); y=0;z=2.3 if shop else .75
    move(zone+'_fire',x,y,z);move(zone+'_smoke',x+.15,y+.85,z+1.2)
def run(zone,kind):
    x=ZONES[zone]
    if kind=='add-fire': flames(zone);return
    reset(zone);time.sleep(2)
    if kind=='reset':return
    if kind in ('collision','collision-fire','escalation'):
        crash(zone)
        if kind=='collision-fire':flames(zone)
        elif kind=='escalation':
            if __name__=='__main__':
                input('Approve the P2 incident in the dashboard, then press Enter to add fire: ')
                flames(zone)
            else:
                return 'waiting_approval' 
    elif kind=='fire':flames(zone,shop=True)
    elif kind=='steam':move(zone+'_smoke',x+4.3,0,2.3)
    elif kind=='overturned':
        for frame in range(1,25):
            t = frame/24
            turn = t*t*(3-2*t)
            move(zone+'_blue',x-1+turn,-7+6.5*(2*t-t*t),
                 .65+.35*turn+.48*math.sin(turn*math.pi),
                 pitch=turn*math.pi/2,yaw=turn*math.pi/2)
            time.sleep(.06)
        move(zone+'_green',x+1,7,yaw=math.pi)
    elif kind=='normal':
        for j in range(21):
            d=-7+j*.7;move(zone+'_blue',x-1.15,d);move(zone+'_green',x+1.15,-d,yaw=math.pi);time.sleep(.12)
        reset(zone)
    print('Scene ready. Watch the live camera and dashboard.',flush=True)
def send_ros(kind,zone):
    """Send one sandbox scene command over the running ROS domain."""
    import json, rclpy
    from std_msgs.msg import String
    rclpy.init()
    node = rclpy.create_node("resq_scenario_operator")
    pub = node.create_publisher(String,"/irbid/command",1)
    try:
        deadline = time.monotonic()+10
        while not pub.get_subscription_count():
            if time.monotonic()>deadline: raise TimeoutError("Start the Irbid bridge first")
            rclpy.spin_once(node,timeout_sec=.15)
        pub.publish(String(data=json.dumps(dict(zone=zone,event=kind))))
        time.sleep(.4)
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kind',choices=EVENTS);p.add_argument('--zone',choices=ZONES,default='Z1');p.add_argument("--ros",action="store_true");a=p.parse_args()
    if a.ros:send_ros(a.kind,a.zone)
    elif a.kind=='simultaneous':run('Z1','collision');run('Z2','fire')
    else:run(a.zone,a.kind)

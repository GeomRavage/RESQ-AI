"""Synthetic scene generator and independent multi-frame pixel detector.
Labels are never passed into detect(). This is not a real-world detector.
"""
import random
import math
from pathlib import Path
import cv2
import numpy as np

KINDS = ('collision', 'escalation', 'fire', 'normal', 'steam', 'overturned')

def generate(path, kind, seed):
    if kind not in KINDS or not 0 <= seed <= 1000000:
        raise ValueError('Unknown synthetic scene or seed')
    rng = random.Random(seed)
    shift, dy = rng.randint(-28,28), rng.randint(-7,7)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'VP80'), 8, (480,270))
    if not out.isOpened(): raise RuntimeError('WebM encoder unavailable')
    for t in range(32):
        im = np.full((270,480,3),(77,107,86),np.uint8)
        cv2.rectangle(im,(0,92),(479,218),(58,60,65),-1)
        for x in range(0,480,60): cv2.line(im,(x,155),(x+28,155),(180,180,180),2)
        cv2.rectangle(im,(300,13),(450,81),(114,131,148),-1)
        cv2.rectangle(im,(315,27),(435,62),(55,63,72),-1)
        cv2.putText(im,'SHOP / SYNTHETIC',(318,48),cv2.FONT_HERSHEY_SIMPLEX,.39,(220,220,220),1)
        y=125+dy; x=150+shift
        if kind in ('collision','escalation','overturned'):
            a=x; b=x+43
        else:
            a=10+(t*10)%330; b=410-(t*8)%300
        def car(cx,cy,color,vertical=False):
            w,h=(19,43) if vertical else (42,20)
            cv2.rectangle(im,(cx,cy),(cx+w,cy+h),color,-1)
            cv2.rectangle(im,(cx+5,cy+5),(cx+w-5,cy+h-5),tuple(int(v*.72) for v in color),-1)
        car(a,y,(205,72,35),kind=='overturned')
        car(b,y if kind in ('collision','escalation','overturned') else 177,(42,175,42))
        if kind=='fire' or (kind=='escalation' and t>=12):
            fx=365 if kind=='fire' else x+25; fy=72 if kind=='fire' else 123
            for k in range(3):
                cv2.circle(im,(fx+k*8,fy-k*9),(12+(t+k)%5),(10,120+((t+k)%4)*12,245),-1)
            for k in range(3): cv2.circle(im,(fx+k*8,fy-25-k*8),10,(145,145,145),-1)
        if kind=='steam':
            for k in range(4): cv2.circle(im,(352+k*10,75-k*10),13,(151,151,151),-1)
        cv2.putText(im,'RESQ AI  |  GENERATED SCENE',(12,252),cv2.FONT_HERSHEY_SIMPLEX,.53,(238,238,238),1)
        out.write(im)
    out.release()
    return path

def detect(path):
    cap=cv2.VideoCapture(str(path)); frames=0; hits=dict(collision=0,fire=0,smoke=0,overturned=0)
    def boxes(mask):
        n,_,stats,_=cv2.connectedComponentsWithStats(mask)
        return [tuple(map(int,s[:4])) for s in stats[1:] if s[4]>100]
    try:
        while True:
            ok,im=cap.read()
            if not ok: break
            frames+=1; hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
            blue=boxes(cv2.inRange(hsv,(95,95,80),(130,255,255)))
            green=boxes(cv2.inRange(hsv,(40,85,75),(85,255,255)))
            if any(abs((a[0]+a[2]/2)-(b[0]+b[2]/2))<65 and abs(a[1]-b[1])<24 for a in blue for b in green): hits['collision']+=1
            if any(h>w*1.5 for x,y,w,h in blue): hits['overturned']+=1
            if cv2.countNonZero(cv2.inRange(hsv,(3,145,185),(35,255,255)))>180: hits['fire']+=1
            # Restrict low-saturation mid-gray evidence to above the roadway.
            if cv2.countNonZero(cv2.inRange(hsv[:92],(0,0,130),(179,24,172)))>180: hits['smoke']+=1
    finally: cap.release()
    if frames<4: raise ValueError('Unreadable or too-short camera clip')
    flags=[k for k,v in hits.items() if v>=max(4,frames//5)]
    return {'frames':frames,'hits':hits,'flags':flags,'uncertainty':'Synthetic color/geometry cues; injuries and real-world validity unknown.'}


class QueueDetector:
    """Require four slow vehicles near the same camera for three simulated seconds."""
    def __init__(self):
        self.previous = None
        self.since = {}

    def update(self,state):
        now,xyz = state["seconds"],state["xyz"]
        previous,self.previous = self.previous,(now,xyz)
        if not previous or not 0 < now-previous[0] < 2:
            self.since.clear()
            return {}
        dt = now-previous[0]
        slow = [p for k,p in xyz.items() if k.startswith(("irbid_car_","irbid_bus_","irbid_motorcycle_"))
                and k in previous[1] and math.dist(p[:2],previous[1][k][:2]) < 1.2*dt]
        result = {}
        for zone,center in state.get("zones",{}).items():
            count = sum(math.dist(center[:2],p[:2])<35 for p in slow)
            if count<4:
                self.since.pop(zone,None)
            elif now-self.since.setdefault(zone,now)>=3:
                result[zone] = dict(count=count,confidence=min(.95,.55+.05*count))
        return result


def detect_gazebo(path):
    """Independent image-based detector for the supplied color-coded 3D world.
    Thresholds are provisional until checked on real Gazebo camera frames.
    """
    cap=cv2.VideoCapture(str(path)); frames=0
    hits=dict(collision=0,fire=0,smoke=0,overturned=0)
    flame_centres = []
    rollover_centres = []
    def boxes(mask,minimum):
        n,_,stats,_=cv2.connectedComponentsWithStats(mask)
        return [tuple(map(int,s[:4])) for s in stats[1:] if s[4]>=minimum]
    try:
        while True:
            ok,im=cap.read()
            if not ok:break
            frames+=1; im=cv2.resize(im,(640,360)); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
            # Reconnect painted hood, roof and trunk across the window seams.
            def painted(mask):
                kernel=cv2.getStructuringElement(cv2.MORPH_RECT,(21,3))
                return boxes(cv2.morphologyEx(mask,cv2.MORPH_CLOSE,kernel),120)
            blue=painted(cv2.inRange(hsv,(95,138,100),(135,255,255)))
            green=painted(cv2.inRange(hsv,(38,100,65),(85,255,255)))
            orange=cv2.inRange(hsv,(2,145,170),(32,255,255))
            # Head-on contact: aligned bodies with a small horizontal edge gap.
            if any(abs((a[1]+a[3]/2)-(b[1]+b[3]/2)) < .55*min(a[3],b[3]) and
                   abs((a[0]+a[2]/2)-(b[0]+b[2]/2)) < .5*(a[2]+b[2])+12
                   for a in blue for b in green):hits['collision']+=1
            rollover_centres.append([(x+w/2,y+h/2) for x,y,w,h in blue
                                     if w>=14 and h>=24 and h>w*1.65 and
                                     190<x+w/2<450 and 45<y+h/2<315])
            # A passing yellow/orange car sweeps across the image. The staged flame
            # must be compact and persist at the same place across the clip.
            flame_centres.append([(x+w/2,y+h/2) for x,y,w,h in boxes(orange,160)
                                  if w>=12 and h>=12 and .38<w/h<2.1 and 190<x+w/2<450])
            # Light gray smoke shapes with midrange brightness in the deliberately dark scene.
            gray=cv2.inRange(hsv,(0,0,126),(179,24,224))
            contours,_ = cv2.findContours(gray,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                x,y,w,h = cv2.boundingRect(contour)
                area = cv2.contourArea(contour)
                # Reject rectangular vehicles, paving stripes and fragmented masks.
                if (18<=w<=135 and 18<=h<=120 and .45<w/h<2.4 and
                        205<x+w/2<435 and area>=210 and .38<area/(w*h)<.90):
                    hits["smoke"]+=1
                    break
    finally:cap.release()
    if frames<4:raise ValueError('Unreadable or too-short camera clip')
    def persistent_hits(centres):
        return max((sum(any(math.dist(center,other)<16 for other in candidates)
                        for candidates in centres)
                    for group in centres for center in group),default=0)
    hits["fire"]=persistent_hits(flame_centres)
    hits["overturned"]=persistent_hits(rollover_centres)
    flags=[k for k,v in hits.items() if v>=max(4,(frames*3+4)//5)]
    return {'frames':frames,'hits':hits,'flags':flags,'uncertainty':'Gazebo color/geometry cues only; not a real-world detector. No injury assessment.'}

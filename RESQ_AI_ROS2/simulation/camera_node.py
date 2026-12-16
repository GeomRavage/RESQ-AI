"""ROS 2 Image -> multi-frame video -> local agent. No scenario labels or pose data.
Run using system Python (ROS Jazzy / apt python3-opencv) with project root on sys.path.
"""
import os, sys, time, uuid, threading, argparse, queue
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
from std_msgs.msg import String
from resq.vision import QueueDetector
import cv2, numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from resq.transport import call
from resq.store import RUNTIME

class CameraNode(Node):
    def __init__(self,zones,goal):
        super().__init__('resq_camera_agent');self.goal=goal;self.port=int(os.environ.get('RESQ_PORT','8765'))
        self.buffers={z:[] for z in zones}; self.last={z:0.0 for z in zones};self.jobs=queue.Queue(maxsize=6);self.stop=threading.Event()
        self.detector = QueueDetector()
        self.counts = {z:0 for z in zones}
        self.rates = {}
        self.begin = time.monotonic()
        self.sample = float(os.getenv("RESQ_ANALYSIS_HZ","8"))
        if not 1<=self.sample<=60: raise ValueError("Invalid analysis rate")
        self.create_subscription(String,"/irbid/state",self.state_update,1)
        self.subs=[self.create_subscription(Image,f'/resq/{z}/image',lambda m,z=z:self.receive(z,m),qos_profile_sensor_data) for z in zones]
        self.worker=threading.Thread(target=self.process,daemon=True);self.worker.start();self.get_logger().info('Monitoring '+', '.join(zones)+'; actual sensor images only.')
    def state_update(self,msg):
        state = json.loads(msg.data)
        queues = self.detector.update(state)
        now = time.monotonic()
        if now-self.begin>=3:
            self.rates = {z:round(n/(now-self.begin),2) for z,n in self.counts.items()}
            self.counts = dict.fromkeys(self.counts,0)
            self.begin = now
        RUNTIME.mkdir(parents=True,exist_ok=True)
        path = RUNTIME/"live.tmp"
        path.write_text(json.dumps(dict(seen=time.time(),seconds=state["seconds"],
            entities=len(state["xyz"]),zones=state.get("zones",{}),fps=self.rates,
            scenarios=state.get("scenarios",{}),queues=queues)),encoding="utf8")
        try:path.replace(RUNTIME/"live.json")
        except PermissionError:pass

    def receive(self,z,m):
        self.counts[z]+=1
        now=time.monotonic()
        if now-self.last[z]<1/self.sample:return
        self.last[z]=now
        try:
            if m.encoding.lower() not in ('rgb8','bgr8','rgba8','bgra8'):raise ValueError('Unsupported camera encoding '+m.encoding)
            channels=4 if 'a8' in m.encoding.lower() else 3
            arr=np.frombuffer(m.data,dtype=np.uint8).reshape(m.height,m.step)[:,:m.width*channels].reshape(m.height,m.width,channels)
            if m.encoding.lower()=='rgb8':arr=cv2.cvtColor(arr,cv2.COLOR_RGB2BGR)
            elif m.encoding.lower()=='rgba8':arr=cv2.cvtColor(arr,cv2.COLOR_RGBA2BGR)
            elif m.encoding.lower()=='bgra8':arr=cv2.cvtColor(arr,cv2.COLOR_BGRA2BGR)
            self.buffers[z].append(arr if arr.shape[:2]==(360,640) else cv2.resize(arr,(640,360)))
            if len(self.buffers[z])>=8:
                frames=self.buffers[z];self.buffers[z]=[]
                try:self.jobs.put_nowait((z,frames))
                except queue.Full:self.get_logger().warning('Agent busy; skipped window for '+z)
        except (ValueError,cv2.error) as e:self.get_logger().error(str(e))
    def process(self):
        while not self.stop.is_set():
            try:z,frames=self.jobs.get(timeout=.25)
            except queue.Empty:continue
            folder=RUNTIME/'incoming';folder.mkdir(parents=True,exist_ok=True);path=folder/(uuid.uuid4().hex+'.webm')
            try:
                preview=RUNTIME/'preview';preview.mkdir(parents=True,exist_ok=True)
                temp=preview/(z+'.tmp.jpg')
                if cv2.imwrite(str(temp),frames[-1]):
                    try:temp.replace(preview/(z+'.jpg'))
                    except PermissionError:pass  # A reader may still hold the previous image.
                out=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'vp80'),8,(640,360))
                if not out.isOpened():raise ValueError('VP8 encoder unavailable; check local OpenCV wheel')
                try:
                    for f in frames:out.write(f)
                finally:out.release()
                result=call(self.port,'observe',{'zone':z,'clip':path.name,'goal':self.goal})
                if 'id' in result:self.get_logger().info(f"{z}: {result['id']} {result['priority']} {result['status']} — review dashboard")
            except Exception as e:self.get_logger().warning(f'{z}: {e}')
            finally:path.unlink(missing_ok=True);self.jobs.task_done()
    def finish(self):self.stop.set();self.worker.join(timeout=16)

def main():
    p=argparse.ArgumentParser();p.add_argument('--zones',nargs='+',choices=['Z1','Z2','Z3'],default=['Z1','Z2','Z3']);p.add_argument('--goal',choices=['coordinate','review'],default='coordinate');a=p.parse_args()
    rclpy.init();node=CameraNode(a.zones,a.goal)
    try:rclpy.spin(node)
    except KeyboardInterrupt:pass
    finally:
        node.finish();node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()

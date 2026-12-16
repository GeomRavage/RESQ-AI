"""Bounded ROS CLI checks. Run under setup.bat or setup.ps1."""
import os
from pathlib import Path
import subprocess
import sys
import time
import json

def check():
    cli = [sys.executable,"-u",str(Path(os.environ["IRBID_ROS_ROOT"])/"ros2-windows/Scripts/ros2-script.py")]
    subprocess.run(cli+["topic","list","-t"],check=True,timeout=15)
    topics = ["/resq/Z1/image","/resq/Z1/camera_info","/clock","/irbid/state"]
    if "--multi" in sys.argv:
        topics += ["/resq/Z2/image","/resq/Z3/image"]
    import rclpy
    from std_srvs.srv import Trigger
    from sensor_msgs.msg import Image, CameraInfo
    from rosgraph_msgs.msg import Clock
    from std_msgs.msg import String
    from rclpy.qos import qos_profile_sensor_data
    from collections import deque
    rclpy.init()
    node = rclpy.create_node("irbid_check")
    images = deque(maxlen=1)
    arrivals = {name: [] for name in topics}
    types = {"image": Image, "camera_info": CameraInfo, "clock": Clock, "state": String}
    def callback(name):
        def receive(msg):
            arrivals[name].append(time.monotonic())
            if name == topics[0]:
                images.append(msg)
        return receive
    for name in topics:
        node.create_subscription(types[name.split("/")[-1]],name,callback(name),qos_profile_sensor_data)
    end = time.monotonic()+7
    while time.monotonic()<end:
        rclpy.spin_once(node,timeout_sec=.25)
    for name,times in arrivals.items():
        if len(times)<2:
            raise RuntimeError("Insufficient samples on "+name)
        print(name,"average rate:",round((len(times)-1)/(times[-1]-times[0]),2))
    client = node.create_client(Trigger,"/irbid/get_state")
    assert client.wait_for_service(timeout_sec=10)
    future = client.call_async(Trigger.Request())
    rclpy.spin_until_future_complete(node,future,timeout_sec=8)
    result = future.result()
    assert result.success
    print("Service entities",len(json.loads(result.message)["xyz"]))
    deadline=time.monotonic()+8
    while not images and time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.2)
    if not images:
        raise RuntimeError("No camera sample received on "+topics[0])
    m = images[-1]
    assert len(m.data)==m.step*m.height and len(set(m.data[::31]))>5
    print(m.width,m.height,m.encoding,len(m.data))
    node.destroy_node()
    rclpy.shutdown()

if __name__=="__main__":
    check()

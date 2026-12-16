"""Offline calibration utility: print actual detector output and save mask panels."""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cv2,numpy as np
from resq.vision import detect_gazebo
p=argparse.ArgumentParser();p.add_argument('clip');p.add_argument('--output',default='calibration.png');a=p.parse_args()
print(json.dumps(detect_gazebo(a.clip),indent=2))
cap=cv2.VideoCapture(a.clip);ok,frame=cap.read();cap.release()
if not ok:raise SystemExit('Cannot read first frame')
frame=cv2.resize(frame,(640,360));hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
images=[frame]
for name,lo,hi in [('Blue',(95,95,65),(135,255,255)),('Green',(38,100,65),(85,255,255)),('Fire',(2,120,155),(32,255,255)),('Gray',(0,0,105),(179,30,207))]:
 mask=cv2.cvtColor(cv2.inRange(hsv,lo,hi),cv2.COLOR_GRAY2BGR);cv2.putText(mask,name,(12,30),cv2.FONT_HERSHEY_SIMPLEX,1,(0,150,255),2);images.append(mask)
images.append(np.zeros_like(frame));out=np.vstack([np.hstack(images[:3]),np.hstack(images[3:])]);cv2.imwrite(a.output,out);print('Saved',a.output)

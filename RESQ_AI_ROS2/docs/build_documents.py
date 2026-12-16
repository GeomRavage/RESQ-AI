from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.enums import TA_LEFT
D=Path(__file__).parent; W,H=A4; navy=HexColor('#192f46'); wine=HexColor('#873d4b'); gray=HexColor('#526071'); pale=HexColor('#eff1f4'); line=HexColor('#cfd3d8')
body=ParagraphStyle('body',fontName='Times-Roman',fontSize=11,leading=13.8,textColor=navy,spaceAfter=0)
small=ParagraphStyle('small',parent=body,fontSize=10.2,leading=12.3)
header=ParagraphStyle('header',parent=small,fontName='Times-Bold',textColor=white)

def page(c,n,label):
 c.setFillColor(wine);c.setFont('Times-Bold',10);c.drawRightString(W-48,H-28,'RESQ AI  |  ROBOCRAFT 2.0.0');c.setStrokeColor(line);c.line(48,H-36,W-48,H-36);c.line(48,42,W-48,42);c.setFont('Times-Roman',10);c.setFillColor(gray);c.drawRightString(W-48,28,f'{label}  |  {n}');return H-53

def para(c,y,t,style=body):
 p=Paragraph(t,style);_,h=p.wrap(W-96,800);p.drawOn(c,48,y-h);return y-h-8

def title(c,y,t,sub):
 c.setFillColor(wine);c.setFont('Times-Roman',10);c.drawString(48,y,'GEOMRAVAGE  /  EMERGENCY & CRISIS MANAGEMENT');y-=33;c.setFillColor(navy);c.setFont('Times-Bold',32);c.drawString(48,y,t);y-=20;c.setFillColor(wine);c.setFont('Times-Bold',16);c.drawString(48,y,sub);y-=10;c.setStrokeColor(wine);c.setLineWidth(1.5);c.line(48,y,W-48,y);return y-16

def section(c,y,t):
 c.setFillColor(navy);c.setFont('Times-Bold',17);c.drawString(48,y-14,t);return y-23

def table(c,y,rows,widths):
 data=[[Paragraph(x,header if i==0 else small) for x in r] for i,r in enumerate(rows)];t=Table(data,colWidths=widths);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[pale,white]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));_,h=t.wrap(W-96,800);t.drawOn(c,48,y-h);return y-h-11

def close(c,y):
 assert y>52,y;c.showPage()

c=canvas.Canvas(str(D/'GeomRavage_Phase_Two_Technical_Description.pdf'),pagesize=A4)
c.setTitle('RESQ AI | Phase Two Technical Description');c.setAuthor('GeomRavage')
y=page(c,1,'Phase Two | Technical Description');y=title(c,y,'RESQ AI','Integrated ROS 2 and Gazebo prototype')
y=para(c,y,'RESQ AI coordinates a response to visible road accidents and fires using synthetic camera evidence. It preserves the Phase One concept: one shared incident, adaptive planning, separate service requests and dispatcher supervision. This is a local test environment only.')
y=section(c,y,'I. System architecture')
y=table(c,y,[['Component','Implemented role'],['Gazebo Harmonic','Three fictional camera zones, roads, shops, staged vehicle contact, fire/smoke geometry and rollover scenes.'],['ROS 2 Jazzy','ros_gz_bridge converts Gazebo camera images to sensor_msgs/Image; camera node buffers actual frames into video windows.'],['Vision and planner','OpenCV color/geometry cues across frames; symbolic action search selects tools and goals, replans when evidence changes.'],['Local HTTP tools','Camera registry, SQLite resource lookup, shortest-path routing and independent test notification service.'],['Dispatcher and database','Evidence, priority queue, candidate routes, exact-revision approval, receipts and audit trail.']],[142,W-238])
y=section(c,y,'II. Agent workflow and decision engine')
y=para(c,y,'Gazebo camera → ROS 2 bridge → image window → hazard assessment → registry and resource tools → computed routes → dispatcher approval → test department inboxes. The agent searches action preconditions/effects to reach a coordination or review goal. It does not receive the scenario label. Symbolic planning is used instead of an LLM for reproducibility, low cost and explainable decisions.')
y=section(c,y,'III. Human supervision')
y=para(c,y,'The operator sees video evidence, uncertainty, service needs, units and routes. The backend rejects unapproved or stale revisions. New hazards, edits and resource failures require renewed approval. A stale live camera blocks approval; rejection prevents delivery; closure is human-controlled. All requests are local and fictional.')
close(c,y)
y=page(c,2,'Phase Two | Technical Description');y=title(c,y,'Implementation status','Scenarios, validation and operating cost')
y=section(c,y,'IV. Scenario targets')
y=table(c,y,[['Evidence / priority','Proposed test service response'],['Collision / P2','Medical and traffic support.'],['Collision + fire / P1','Medical, traffic, firefighting and rescue; same incident on escalation.'],['Independent fire / P1','Firefighting, rescue and medical.'],['Rollover / P1','Medical, rescue and traffic.'],['Ambiguous plume / P3','Human verification only; no dispatch.'],['Normal / no priority','No emergency proposal. Simultaneous cases use a priority queue.']],[170,W-266])
y=section(c,y,'V. What is completed and what is not')
y=para(c,y,'<b>Implemented:</b> runnable Python backend, independent test service, dashboard, symbolic planner, SQLite audit, generated 2D fallback, SDF world, scenario scripts, ROS bridge and camera-ingestion node. The source package contains launch and commissioning instructions.')
y=para(c,y,'<b>Verified:</b> 19 original integration checks, 30/30 controlled fallback priority classifications, and 17 additional camera-ingestion checks on 2D proxy images. These results are not measurements of Gazebo detection or real-world performance. SDF is XML-checked; JavaScript is syntax-checked.')
y=para(c,y,'<b>Pending:</b> actual ROS/Gazebo execution, camera calibration, clean-machine browser validation, independent scene tests, manual-versus-agent timing, repository publication and real video. Staged geometry is not collision physics or combustion. No real feeds, medical diagnosis or actual dispatch are supported.')
y=section(c,y,'VI. Cost and impact')
y=para(c,y,'Estimated recurring software/API cost: JOD 0/month for local open-source operation on existing hardware; optional hosting or hardware is excluded. Evaluate detection and service agreement, approval safety and time from visible event to approved request. No time-saving or lives-saved result has been established.')
close(c,y);c.save()
c=canvas.Canvas(str(D/'GeomRavage_Phase_Two_Data_Source_Statement.pdf'),pagesize=A4);c.setTitle('RESQ AI | Data Source Statement');c.setAuthor('GeomRavage')
y=page(c,1,'Phase Two | Data Source Statement');y=title(c,y,'Data source statement','Synthetic simulation and fictional records')
y=para(c,y,'<b>Team:</b> GeomRavage &nbsp; | &nbsp; <b>Track:</b> Emergency &amp; Crisis Management &nbsp; | &nbsp; <b>Project:</b> RESQ AI')
y=section(c,y,'I. Approved source category')
y=para(c,y,'The prototype uses procedurally generated synthetic data (AI-assisted implementation supplied for team development). It does not use personal records, real surveillance footage, real vehicle registration numbers, actual emergency dispatch records or identifiable people.')
y=table(c,y,[['Data','Source and use'],['Gazebo world','Procedural SDF geometry; three fictional zones, blue/green vehicles, staged contact and colored hazard geometry. Rendered sensor footage is generated locally at runtime; not yet verified in Gazebo.'],['2D fallback and proxy data','Procedural OpenCV clips and independently drawn proxy images. Used for automated integration and controlled classification tests. No real imagery.'],['Operational records','Fictional graph, eight mock response units, incident records, test requests, acknowledgments and audit logs generated locally.'],['Problem evidence','Phase One aggregate public traffic/emergency statistics are contextual evidence only, not model training or operational input.']],[150,W-246])
y=section(c,y,'II. Privacy and restrictions')
y=para(c,y,'No face recognition, plate reading, identity tracking, medical diagnosis or real calls are permitted. The camera node processes only the bundled simulation topics. Test messages remain on localhost. Do not connect live camera feeds, include secrets, or submit any real personal information.')
y=section(c,y,'III. Verification before submission')
y=para(c,y,'The team must inspect any additional assets, verify the final repository and clips contain synthetic data only, and update this statement if the source changes. Do not claim real-camera access or actual emergency deployment.')
close(c,y);c.save()

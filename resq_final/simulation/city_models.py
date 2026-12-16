"""Shared lightweight SDF actors. Vehicle geometry faces +X."""
import math
import xml.etree.ElementTree as ET

DARK = (.045,.052,.064)
GLASS = (.075,.17,.23)
WHITE = (.88,.91,.92)
CHROME = (.43,.48,.52)
RED = (.83,.03,.035)
NAVY = (.045,.12,.27)
YELLOW = (.94,.73,.045)
COLORS = (WHITE, (.56,.59,.62), (.085,.11,.14), (.045,.26,.69),
          (.64,.055,.06), (.89,.58,.035), (.18,.42,.16))


class Model:
    def __init__(self, name, position, heading=0):
        self.root=ET.Element("sdf",version="1.8")
        self.model=ET.SubElement(self.root,"model",name=name)
        ET.SubElement(self.model,"static").text="true"
        ET.SubElement(self.model,"pose").text=f"{position[0]} {position[1]} {position[2]} 0 0 {heading}"
        self.link=ET.SubElement(self.model,"link",name="body")

    def part(self,name,position,dimensions,color,shape="box",rotation=(0,0,0),emissive=False):
        v=ET.SubElement(self.link,"visual",name=name)
        ET.SubElement(v,"cast_shadows").text="false"
        ET.SubElement(v,"pose").text=" ".join(map(str,(*position,*rotation)))
        geom=ET.SubElement(ET.SubElement(v,"geometry"),shape)
        if shape=="box":
            ET.SubElement(geom,"size").text=" ".join(map(str,dimensions))
        elif shape=="ellipsoid":
            ET.SubElement(geom,"radii").text=" ".join(map(str,dimensions))
        else:
            ET.SubElement(geom,"radius").text=str(dimensions[0])
            if shape=="cylinder":
                ET.SubElement(geom,"length").text=str(dimensions[1])
        mat=ET.SubElement(v,"material")
        paint=" ".join(map(str,(*color,1)))
        for tag in ("ambient","diffuse"):
            ET.SubElement(mat,tag).text=paint
        if emissive:
            ET.SubElement(mat,"emissive").text=" ".join(map(str,(*(c*.55 for c in color),1)))

    def xml(self):
        return ET.tostring(self.root,encoding="unicode")


def lights(model, front, rear, width, height, head=WHITE):
    for i, side in enumerate((-1,1)):
        model.part(f"headlamp{i}",(front,side*width,height),(.09,.26,.14),head,emissive=True)
        model.part(f"tail{i}",(rear,side*width,height),(.08,.22,.17),RED,emissive=True)


def wheels(m, axles, track, radius, detailed=False):
    for i,x in enumerate(axles):
        for j,y in enumerate((-track,track) if track else (0,)):
            m.part(f"tire_{i}_{j}",(x,y,radius),(radius,.18 if track else .13),
                   DARK,"cylinder",(math.pi/2,0,0))
            if detailed:
                m.part(f"hub_{i}_{j}",(x,y+math.copysign(.095,y),radius),(radius*.47,.025),
                       CHROME,"cylinder",(math.pi/2,0,0))


def passenger(m, kind, color):
    length,width,height,_ = {
        "compact":(3.5,1.62,1.45,.85),"sedan":(4.35,1.75,1.47,1.23),
        "hatchback":(3.95,1.72,1.53,1.02),"suv":(4.44,1.83,1.78,.98),
        "pickup":(4.55,1.86,1.71,1.21),"van":(4.38,1.82,1.99,1.07),
        "utility":(4.55,1.86,1.98,1.09),"police":(4.42,1.81,1.56,1.12),
    }[kind]
    service = kind=="police"
    radius = .34 if kind in ("suv","pickup","van","utility","police") else .32
    axle = length*(.30 if kind in ("van","utility") else .315)
    chassis_bottom = radius + .02
    shoulder = .91 if height>1.6 else .80
    m.part("sills",(0,0,chassis_bottom+.11),(length*.91,width*.94,.22),DARK)
    m.part("body",(0,0,(shoulder+chassis_bottom)/2),
           (length*.86,width,shoulder-chassis_bottom),color)
    for end in (-1,1):
        m.part(f"body_end_{end}",(end*length*.429,0,shoulder-.165),
               (length*.080,width*.501,.215),color,"ellipsoid")
    cabin_length = length*(.58 if kind in ("suv","van","utility") else .51)
    center = .31 if kind in ("pickup","utility") else -.22
    roof_length = cabin_length*(.80 if kind=="van" else .66)
    cabin_width = .81*width
    roof_height = .075
    belt = shoulder-.015
    window_top = height-roof_height
    rise = window_top-belt
    span = cabin_length/2
    roof_half = roof_length/2
    tilt = math.atan2(span-roof_half,rise)
    for end in (-1,1):
        windshield_center = center+end*(span+roof_half)/2
        m.part(f"windshield_{end}",(windshield_center,0,belt+rise/2),
               (.065,cabin_width*.98,math.hypot(rise,span-roof_half)),GLASS,
               rotation=(0,-end*tilt,0))
        for side in (-1,1):
            m.part(f"pillar_{end}_{side}",(windshield_center,side*cabin_width*.49,belt+rise/2),
                   (.08,.065,math.hypot(rise,span-roof_half)),color,rotation=(0,-end*tilt,0))
    m.part("roof",(center,0,height-roof_height/2),(roof_length,cabin_width,roof_height),color)
    for side in (-1,1):
        m.part(f"side_glass_{side}",(center,side*cabin_width*.482,belt+rise*.49),
               (roof_length,.035,rise*.96),GLASS)
        m.part(f"door_pillar_{side}",(center,side*cabin_width*.502,belt+rise*.49),
               (.074,.046,rise),color)
    m.part("front_bumper",(length*.491,0,.39),(.14,width*.91,.15),DARK)
    wheels(m,(-axle,axle),width*.5-.022,radius,service)
    lights(m,length*.48,-length*.48,width*.34,.68 if height>1.6 else .63)
    if kind in ("pickup","utility"):
        for side in (-1,1):
            m.part(f"bed_side_{side}",(-1.36,side*width*.44,.97),(1.5,.12,.27),color)
        if kind=="utility":
            m.part("service_box",(-1.24,0,1.33),(1.74,1.69,.93),(.63,.38,.11))
    if service:
        m.part("white_doors",(0,0,.68),(1.65,width+.018,.42),WHITE)
        for side in (-1,1):
            for idx in range(6):
                m.part(f"check_{side}_{idx}",(-.67+idx*.24,side*(width*.5+.015),.48+(idx%2)*.16),
                       (.22,.019,.13),NAVY)
        beacons(m,height+.03)


def beacons(m,height):
    m.part("blue_beacon",(.52,-.30,height),(.25,.48,.14),(.055,.28,1),emissive=True)
    m.part("red_beacon",(.52,.30,height),(.25,.48,.14),RED,emissive=True)


def bus(m,color):
    m.part("floor_and_body",(0,0,1.02),(9.28,2.36,1.15),color)
    m.part("window_band",(.01,0,2.02),(9.16,2.31,.89),GLASS)
    m.part("roof",(0,0,2.54),(9.28,2.37,.22),WHITE)
    m.part("roof_hvac",(-1.2,0,2.7),(2.3,1.35,.14),color)
    for i,x in enumerate((-3.1,-1.75,-.4,.95,2.3,3.65)):
        m.part(f"window_frame_{i}",(x,0,2.02),(.07,2.35,.9),color)
    m.part("destination_panel",(4.67,0,2.3),(.046,1.10,.16),(.98,.63,.087),emissive=True)
    lights(m,4.67,-4.67,.82,.79)
    wheels(m,(-3.2,3.0),1.05,.43)


def motorcycle(m,color,police=False):
    wheels(m,(-.72,.72),0,.295,police)
    m.part("tank",(.16,0,.68),(.43,.23,.28),color,"ellipsoid")
    m.part("engine",(-.1,0,.39),(.56,.37,.33),CHROME)
    m.part("seat",(-.38,0,.76),(.60,.34,.13),DARK)
    m.part("fork",(.65,0,.54),(.06,.42,.59),CHROME,rotation=(0,-.24,0))
    m.part("handlebar",(.52,0,.91),(.10,.62,.07),DARK)
    m.part("light",(.67,0,.83),(.16,.35,.2),WHITE,emissive=True)
    if police:
        m.part("panniers",(-.52,0,.65),(.53,.79,.25),WHITE)
        m.part("blue_beacon",(-.59,0,1.02),(.12,.21,.14),(.07,.23,1),emissive=True)
    else:
        m.part("rider",(-.2,0,1.04),(.23,.23,.36),DARK,"ellipsoid")
        m.part("helmet",(.03,0,1.45),(.145,.145,.157),color,"ellipsoid")


def person(m,color,role="adult",variant=0):
    scale={"child":.69,"youth":.86,"adult":1}.get(role,1)
    skin=((.74,.51,.37),(.53,.32,.21),(.85,.65,.48))[variant%3]
    def part(name,pos,sizes,paint,shape="box",rotation=(0,0,0)):
        m.part(name,tuple(v*scale for v in pos),tuple(v*scale for v in sizes),paint,shape,rotation)
    part("jacket",(0,0,1.11),(.18,.23,.33),color,"ellipsoid")
    part("head",(.035,0,1.56),(.125,.112,.152),skin,"ellipsoid")
    part("hair",(-.018,0,1.63),(.112,.120,.106),DARK,"ellipsoid")
    for i,side in enumerate((-1,1)):
        part(f"arm_{i}",(.06*side,side*.24,1.04),(.082,.073,.27),color,"ellipsoid",(0,side*.19,0))
        part(f"leg_{i}",(.09*side,side*.10,.40),(.094,.087,.375),NAVY,"ellipsoid",(0,side*.18,0))
        part(f"shoe_{i}",(.055+.16*side,side*.10,.07),(.26,.17,.13),DARK)
    if variant%5==0:
        part("backpack",(-.17,0,1.12),(.19,.30,.38),(.30,.23,.15))


def emergency(m, role):
    if role=="traffic":
        return passenger(m,"police",NAVY)
    color={"fire":RED,"medical":WHITE,"rescue":(.89,.21,.055),"tow":YELLOW}[role]
    long=role in ("fire","tow")
    end=3.02 if long else 2.64
    width=2.05 if long else 1.97
    roof=2.58 if long else 2.28
    m.part("chassis",(0,0,.55),(end*2,width,.59),DARK)
    m.part("cab",(end-1.0,0,1.28),(1.87,width,1.47),color)
    m.part("cab_glazing",(end-1.0,0,1.93),(1.83,width*.91,.50),GLASS)
    m.part("cab_roof",(end-1.0,0,2.23),(1.9,width,.18),color)
    m.part("cab_grille",(end-.03,0,1.04),(.075,width*.66,.39),DARK)
    if role=="tow":
        m.part("flatbed",(-.91,0,.88),(3.96,width,.23),CHROME)
        m.part("winch",(.7,0,1.23),(.53,.92,.42),color)
    else:
        m.part("equipment_body",(-.90,0,1.55),(3.26,width,roof-.68),color)
        stripe=YELLOW if role=="fire" else (RED if role=="medical" else WHITE)
        m.part("belt_livery",(-.75,0,1.12),(3.58,width+.024,.19),stripe)
        if role=="fire":
            for side in (-1,1):
                for i,x in enumerate((-1.89,-.91,.04)):
                    m.part(f"rollup_{side}_{i}",(x,side*(width/2+.014),1.70),(.81,.035,.99),CHROME)
                m.part(f"ladder_{side}",(-.63,side*.24,roof+.12),(3.82,.09,.13),CHROME)
            m.part("roof_monitor",(.78,0,roof+.14),(.5,.33,.17),DARK)
        elif role=="medical":
            for side in (-1,1):
                m.part(f"rear_door_{side}",(-2.545,side*.48,1.67),(.04,.9,1.04),WHITE)
                m.part(f"rear_window_{side}",(-2.573,side*.48,1.84),(.025,.62,.44),GLASS)
                m.part(f"rear_beacon_{side}",(-2.58,side*.76,2.24),(.06,.28,.13),RED)
                m.part(f"cab_stripe_{side}",(1.66,side*.99,1.12),(1.80,.028,.19),RED)
                y=side*(width*.5+.023)
                m.part(f"medical_cross_h_{side}",(-.67,y,1.77),(.54,.021,.14),(.06,.29,.68))
                m.part(f"medical_cross_v_{side}",(-.67,y,1.77),(.15,.025,.54),(.06,.29,.68))
        for i in range(5):
            m.part(f"rear_mark_{i}",(-2.55,-.77+.38*i,.94+abs(i-2)*.10),
                   (.06,.30,.14),YELLOW if i%2==0 else RED,rotation=(.35*(-1 if i<2 else 1),0,0))
    lights(m,end,-end+.08,width*.36,.75)
    wheels(m,(-1.65,1.62),width*.44,.38,True)
    beacons(m,2.37)


def actor_xml(name, kind, variant=0, color=None, position=(0,0,0), heading=0):
    """Build a traffic, emergency, or pedestrian model with stable entity names."""
    m = Model(name,position,heading)
    paint=COLORS[variant%len(COLORS)] if color is None else color
    if kind in ("officer","paramedic"):
        uniform=NAVY if kind=="officer" else RED
        person(m,uniform,"adult",2)
        m.part("cap",(0,0,1.74),(.31,.30,.10),uniform)
        m.part("visor",(.16,0,1.71),(.15,.21,.025),uniform)
        m.part("reflector",(0,0,1.07),(.34,.39,.055),YELLOW if kind=="officer" else WHITE)
    elif kind in ("adult","youth","child","pedestrian"):
        person(m,paint,kind,variant)
    elif kind in ("motorcycle","police_motorcycle"):
        motorcycle(m,paint,kind=="police_motorcycle")
    elif kind=="bus":
        bus(m,paint)
    elif kind in ("traffic","fire","medical","rescue","tow"):
        emergency(m,kind)
    else:
        passenger(m,kind,paint)
    return m.xml()

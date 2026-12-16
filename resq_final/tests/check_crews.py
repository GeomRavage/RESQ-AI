"""Exercise generated response SDF and movements without dispatch or a live server."""
from pathlib import Path
import sys
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"simulation"))
from stages import perform, model_xml


class Scene:
    def __init__(self):
        self.models={}
        self.moves={}

    def zone_x(self,zone):
        return 0

    def spawn(self,name,zone,color,kind):
        assert name not in self.models
        xml=ET.fromstring(model_xml(name,kind,color,0,0,-15))
        assert xml.find("model").get("name")==name
        self.models[name]=kind

    def move(self,name,*xyz):
        assert name in self.models or name in ("Z3_fire","Z3_smoke")
        self.moves.setdefault(name,[]).append(xyz)

    def remove(self,name,missing_ok=False):
        assert missing_ok or name in self.models
        self.models.pop(name,None)


with patch("stages.time.sleep"):
    scene=Scene()
    for stage in ("arrive","secure","suppress","rescue","depart"):
        perform(scene,"Z3",stage,["traffic","fire","medical","rescue"],["fire"])
        if stage=="secure":
            assert list(scene.models.values()).count("officer")==2
        if stage=="rescue":
            for role in ("medic1","medic2","patient","officer1","officer2","medical","traffic"):
                assert len(set(scene.moves["Z3_response_"+role]))>10
    assert not scene.models
    print("PASS simulated crew motion, vehicle SDF and departure cleanup")

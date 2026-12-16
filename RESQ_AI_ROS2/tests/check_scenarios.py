"""Deterministic offline checks for uploaded scene choreography and traffic cues."""
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation import scenario
from resq.vision import QueueDetector
from resq.agent import assess

def test_paths():
    for kind in scenario.EVENTS:
        jobs = [("Z1","collision"),("Z2","fire")] if kind=="simultaneous" else [("Z1",kind)]
        for zone,event in jobs:
            with patch.object(scenario,"move") as move, patch.object(scenario.time,"sleep") as sleep:
                result = scenario.run(zone,event)
                assert move.called
                if event in ("collision","collision-fire","escalation"):
                    assert [c.args[0] for c in sleep.call_args_list]==[2]+[.12]*12+[.05]*4
                if event=="normal":
                    assert [c.args[0] for c in sleep.call_args_list]==[2]+[.12]*21
                fire = any(c.args[0].endswith("_fire") and c.args[3]>0 for c in move.call_args_list)
                assert fire == (event in ("fire","collision-fire","add-fire"))
                assert (result=="waiting_approval") == (event=="escalation")
        print("PASS",kind)

def test_queue():
    detector = QueueDetector()
    state = dict(zones={"Z1":[0,0],"Z2":[500,0]},xyz={f"irbid_car_{i}":[i*6,0] for i in range(4)})
    for t in range(5):
        observed = detector.update(dict(state,seconds=t))
        assert ("Z1" in observed)==(t>=4) and "Z2" not in observed
    assert assess({"flags":["congestion"]})[:2]==("P3",["traffic"])
    assert not detector.update(dict(state,seconds=5,xyz={}))
    print("PASS queue duration, location and clearance")

if __name__=="__main__":
    test_paths()
    test_queue()

"""Offline synthetic WebM dataset. Never opens the live dispatch database."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
from .agent import assess
from .vision import generate, detect, KINDS


def build(folder, repeats):
    folder.mkdir(parents=True,exist_ok=True)
    database=folder/"synthetic.sqlite"
    db=sqlite3.connect(database)
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS clips(
            source TEXT NOT NULL CHECK(source='synthetic'), zone TEXT NOT NULL,
            scenario TEXT NOT NULL, seed INTEGER NOT NULL, file TEXT UNIQUE NOT NULL,
            frames INTEGER NOT NULL, evidence TEXT NOT NULL, priority TEXT NOT NULL,
            services TEXT NOT NULL, PRIMARY KEY(zone,scenario,seed))""")
        for i in range(repeats):
            for z in range(1,4):
                for j,scenario in enumerate(KINDS):
                    seed=100*i+10*z+j
                    name=f"Z{z}_{scenario}_{seed}.webm"
                    path=folder/name
                    if not path.exists():
                        tmp=folder/("partial_"+name)
                        generate(tmp,scenario,seed)
                        if detect(tmp)["frames"]!=32:
                            raise ValueError(f"Incomplete video {name}")
                        tmp.replace(path)
                    evidence=detect(path)
                    if evidence["frames"]!=32:
                        raise ValueError(f"Incomplete video {name}")
                    priority,services,_=assess(evidence)
                    with db:
                        db.execute("INSERT OR REPLACE INTO clips VALUES (?,?,?,?,?,?,?,?,?)",
                            ("synthetic",f"Z{z}",scenario,seed,name,evidence["frames"],
                             json.dumps(evidence),priority,json.dumps(services)))
        print(database,db.execute("SELECT count(*),sum(frames) FROM clips").fetchone())
    finally:
        db.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats",type=int,default=2)
    args=parser.parse_args()
    if not 1<=args.repeats<=1000:
        parser.error("repeats must be 1..1000")
    build(Path(os.environ.get("LOCALAPPDATA",Path.home()))/"RESQ_Irbid"/"synthetic",args.repeats)

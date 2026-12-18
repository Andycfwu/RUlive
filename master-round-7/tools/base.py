import os,sys,struct, json, csv, math
from pathlib import Path
import numpy as np,shapely as sh
os.chdir(Path(__file__).resolve().parents[1])
sys.path[:0]=['../master-round-5/tools','../master-round-6/field-2026-12-17/tools']
from grounds import glb
host=Path('../master-round-6/assets/Livingston.glb')
def rows(f):return list(csv.DictReader(open(f)))
def frm(e,n,angle):
 a=np.radians(angle);v=np.array([np.cos(a),np.sin(a)])
 return np.array([e-235,849-n]),np.array([[-v[1],-v[0]],[v[0],-v[1]]])
frames=dict(patio=frm(283.5855285,658.5594445,144),dining=frm(269.352227,589.230375,54),club=frm(222.19601,582.892719,144),beck=frm(118.94428,579.020107,math.degrees(math.atan2(2.180,1.591))),carr=frm(328.025865,540.252395,math.degrees(math.atan2(.80713868,.59036187))))
def loc(tag,p):
 o,m=frames[tag];return (p-o)@m.T
def xz(tag,q):
 o,m=frames[tag];return np.asarray(q)@m+o
def select(n):return n.startswith(('Terrain / Fit ','Paths / Student Center plazas','Terrain / South Lawns','Terrain / South Walkways','Paths / 4160'))

import numpy as np, shapely as sh,csv,json
from pathlib import Path
from shapely.geometry import Polygon,box
from PIL import Image,ImageDraw,ImageFont
P=Path('../../../phase-1a')
D=Path('../../../research/livingston/4176/measurements')
read=lambda path:list(csv.DictReader(open(path)))
a=np.deg2rad(-36)
R=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
verts=np.array([[float(x['E']),float(x['N'])] for x in read(D/'footprint.csv')])
O=(verts[0]+verts[53])/2
uv=(verts-O)@R.T
en=lambda v:np.array(v)@R+O
def hroof(x,y):
 e,n=en([x,y])
 return 48.2425+.12274325*(e-155235)-.09054136*(n-187580)
def rows():
 data=read(D/'surface_cells.csv')
 xy=(np.array([[float(d['E']),float(d['N'])] for d in data])-O)@R.T
 return np.c_[xy,[float(d['H_NAVD88']) for d in data],[int(d['class']) for d in data]],[d['patch'] for d in data]

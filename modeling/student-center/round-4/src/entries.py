"""Single source for both geometry and the grade controls. All lengths in metres.
x runs right when facing a door. d grows outwards from the entry glazing plane.
"""
from mesh import Run,uv,R,O
import numpy as np

class Entry(Run):
 def __init__(self,wall,station,height,opening,pairs):
  self.a=wall.a+wall.u*station-wall.v*.16
  self.u=wall.u
  self.v=wall.v
  self.height=height
  self.opening=opening
  self.pairs=pairs # jamb axes, in the same frame as the glazing
 def en(self,x,d):
  return (self.a+self.u*x+self.v*d)@R+O
 def xd(self,en):
  return ((en-O)@R.T-self.a)@np.array([self.u,self.v]).T

S=Entry(Run(uv[1],[35,98.7]),23.35,36.670,(-3.55,.85),[(-2.24,-.46)])
plaza=Run(uv[22],uv[21])
P=Entry(plaza,plaza.w/2,35.260,(-2.37,2.37),[(-2.31,-.59),(-.26,1.46)])

# S stays in the Round 3 survey frame. D is the proposed street threshold.
from copy import copy
recess=1.50
D=copy(S)
D.a=S.a-S.v*recess
inside,outside,wall_end=1.10,1.80,7.97
canopy_left,canopy_end=-5.55,4.94
joint=3.18-recess
back=2.79-recess
piers=[(-9.77,-9.12),(-6.22,-5.55)]
seat_start=-19.45
landing_left=-6.30
landing_back=-recess-.30
landing_front=4.94

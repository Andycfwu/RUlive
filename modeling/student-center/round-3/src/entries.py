"""Single source for both geometry and the grade controls. All lengths in metres.
x runs right when facing a door. d grows outwards from the first glazing plane.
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
# Canopy and return axes inferred from the class 6 strips. End wall separates grades.
inside,outside,wall_end=.88,1.80,5.55
canopy_left,canopy_end=-6.30,4.94
# Landing control rows (depth, relative height). Side and front tie points use live master heights.
landing_left=-6.30
landing=[(0,0),(2,0),(canopy_end,0),(wall_end,-.004),(7,-.015),(8.5,-.030)]

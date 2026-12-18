from form import *
class Door(Run):
 def __init__(self,k,offset,center,height,w,landing):
  i=ids.index(k)
  super().__init__(q[ids[i+1]],q[k])
  self.a+=offset*self.v
  self.center=center;self.h=height;self.span=w;self.landing=landing
 def point(self,x=0,d=0):return self.a+(self.center+x)*self.u+d*self.v
doors={'Dining':Door(2,-.35,3.0,35.280,3.84,9.1),'Club':Door(32,-.31,3.09,35.30,4.84,7.8),'Carr':Door(10,-.62,6.0,35.31,1.92,3.8)}

# 1021 looks SW along the final two arcade bays, separately from the F010 opening.
class Avenue(Door):
 def __init__(self):
  Run.__init__(self,[29.12,-45.36],[26.52,-45.36])
  self.center=1.3;self.h=35.31;self.span=2.14;self.landing=8.35
doors['Avenue']=Avenue()

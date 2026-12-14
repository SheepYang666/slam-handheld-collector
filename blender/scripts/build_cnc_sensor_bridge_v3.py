import FreeCAD as App, Part, MeshPart, math, json, pathlib
V=App.Vector
out=pathlib.Path(__file__).resolve().parent
raw=out.parents[1]/'01_raw_sensors_readonly'
# Machine coordinates in mm, deck top z=0. Tilt basis u=x, v=(0,+c,-c), w=(0,+c,+c).
h=48.; t=6.; cx=50.; cy=-26.; cz=39.; roof=4.
def box(x,y,z,a,b,c,r=0):
 s=Part.makeBox(a,b,c,V(x,y,z))
 if r:s=s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>c-.01])
 return s
def cyl(x,y,z,r,d):return Part.makeCylinder(r,d,V(x,y,z))
def tilt(s):
 s.rotate(V(),V(1,0,0),-45);s.translate(V(0,0,h));return s
def measured(path,radius,sign):
 s=Part.read(str(next(raw.glob(path))))
 centers=set()
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-radius)<.00001 and abs(c.Axis.y+1)<.00001:
   x,_,z=c.Center
   if sign==1 and f.BoundBox.YMin<.3 and f.BoundBox.YMax>5: centers.add((round(-x,5),round(z,5)))
   if sign==-1 and f.BoundBox.YMin<-14 and abs(abs(x)-6)<.01: centers.add((round(x,4),round(-z,4)))
 return sorted(centers)
m2=measured('*/*.stp',.8,-1)
m3=measured('lidar*/*.STEP',1.25,1)
assert len(m3)==3 and len(m2)==4,(m3,m2)
assert b'4-M2' in next(raw.glob('*/*.dxf')).read_bytes()
pins=[(-27.75,0),(27.55,0)]
m4=[(-25,-51),(-25,10),(58,10),(25,-51)]
# through bottom tapped pilots, corner datum dowels
datum=[(-25,-32),(44,10)]
base=box(-32,-58,0,100,75,7,7)
# two webs. Edge radius on the four vertical corners and cutter runout on pocket floors
plate=tilt(cyl(0,0,-t,33,t))
webs=[]
for x in [-12,12]:
 w=box(x-2.6,-19,4,5.2,31,64,2.55)
 w=w.cut(tilt(box(-60,-90,-t+.4,120,180,90)))
 webs.append(w)
pod=box(cx-15.5,cy-27,3,31,34,cz-14.5-3,5)
s=base.multiFuse([*webs,plate,pod]).removeSplitter()
# cove the inner reentrant edges at foot and at inclined wing. Each loop picked once.
for yy,zz in [(-19,7),(-19,7),(-53,7)]:
 es=[e for e in s.Edges if abs(e.CenterOfMass.y-yy)<.001 and abs(e.CenterOfMass.z-zz)<.001 and e.BoundBox.XLength>.5]
 if es:s=s.makeFillet(2.6,[es[0]])
for xx in [-14.6,14.6]:
 es=[e for e in s.Edges if abs(e.CenterOfMass.x-xx)<.001 and e.BoundBox.ZLength>8 and e.BoundBox.YLength>8 and e.CenterOfMass.z>22]
 if es:s=s.makeFillet(2.6,[es[0]])
s=s.removeSplitter()
# 3 x 45 deg heel bevel. Keeps an axial D6.7 machining and screw feed lane past the rear lip.
heel=[V(-40,-60,2),V(-40,-60,11),V(-40,-51,11)]
cuts=[Part.Face(Part.makePolygon(heel+[heel[0]])).extrude(V(120,0,0))]
# open tail chute, axial wrench track, 2 weight reliefs, camera socket pocket
cuts += [box(-9,-64,-1,18,37,11,6), box(-6.3,-18,-1,12.6,22,10,5),box(19,-41,-1,12,43,11,4),
 box(cx-11.5,cy-23.8,-1,23,27.8,cz-14.5-roof+1,3)]
def side(pts,x,length,r=2.7):
 v=[V(x,y,z) for y,z in pts]
 q=Part.Face(Part.makePolygon(v+[v[0]])).extrude(V(length,0,0))
 return q.makeFillet(r,[e for e in q.Edges if e.BoundBox.XLength>length-.01])
# through two ribs in one setup, beneath inclined platform
cuts.append(side([(-14.6,11.2),(7.7,11.2),(7.7,25),(-14.6,47.3)],-20,40,3.4))
# pockets enter from the optical side. Outside r22 remains a datum annulus
cuts.extend([tilt(cyl(0,0,-2.95,21.5,4)),tilt(box(-5.6,-16.5,-9,11.2,33,12,5))])
# remove substrate from quiet bays and unused wings
cuts.extend([box(-28.5,-21.5,-1,10.4,24,10,3.4),box(34.5,-15.5,-1,30,18,11,4),
 box(-18.5,-63,-1,6.1,37.5,10,3),box(12.5,-63,-1,6,37.5,10,2.8)])
cuts.extend([box(-18,7.1,-1,54,6.6,5,3)])
for x,y in m2:cuts.append(cyl(cx+x,cy+y,0,1.15,30))
for x,y in m3:
 cuts.extend([tilt(cyl(x,y,-9,1.7,12)),tilt(cyl(x,y,-12,3.35,8.5))])
for x,y in pins:cuts.append(tilt(cyl(x,y,-8,1.5,10)))
for x,y in m4:cuts.append(cyl(x,y,-1,1.65,10))
for x,y in datum:cuts.append(cyl(x,y,-1,1.5,10))
for cut in cuts:s=s.cut(cut)
s=s.removeSplitter()
assert s.isValid() and len(s.Solids)==1
p=out/'cnc_lidar_camera_bridge_v3'
s.exportStep(str(p)+'.step')
st=Part.read(str(p)+'.step')
assert st.isValid() and abs(st.Volume-s.Volume)<.05
mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.12,Relative=False)
mesh.write(str(p)+'.stl')
data=dict(volume_mm3=s.Volume,centroid=list(s.Solids[0].CenterOfMass),mass_g=s.Volume*.0027,valid=s.isValid(),solids=len(s.Solids),stl_solid=mesh.isSolid(),box=str(s.optimalBoundingBox(False)),m2=[(cx+x,cy+y) for x,y in m2],m3=m3,pins=pins,m4=m4,datum=datum,cam=[cx,cy,cz],height=h,step_delta=st.Volume-s.Volume)
(out/'bridge_dimensions.json').write_text(json.dumps(data,indent=2))


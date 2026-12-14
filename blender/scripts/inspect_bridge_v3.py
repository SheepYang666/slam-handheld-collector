import Part,FreeCAD as App,math,json,pathlib
out=pathlib.Path(__file__).parent
s=Part.read(str(out/'cnc_lidar_camera_bridge_v3.step'))
b=json.loads((out/'bridge_dimensions.json').read_text())
V=App.Vector
results=[]
def gauge(group,x,y,z,r,length,angle=False):
 p=Part.makeCylinder(r,length,V(x,y,z))
 if angle:
  p.rotate(V(),V(1,0,0),-45)
  p.translate(V(0,0,48))
 dv=p.common(s).Volume
 results.append([group,x,y,z,r,length,dv])
for x,y in b['m2']:
 gauge('m2 clearance',x,y,-2,1.14,30)
 gauge('m2 head access',x,y,-2,1.99,22.49)
for x,y in b['m3']:
 gauge('m3 clearance',x,y,-7,1.69,9,True)
 gauge('m3 counterbore',x,y,-7,3.34,3.49,True)
 gauge('m3 head feed',x,y,-82,3.34,78.49,True)
for x,y in b['pins']:gauge('lidar index',x,y,-7,1.49,9,True)
for x,y in b['m4']:gauge('m4 pilot',x,y,-2,1.64,12)
for x,y in b['datum']:gauge('deck dowel',x,y,-2,1.49,12)
(out/'bridge_gauge_results.json').write_text(json.dumps(dict(brep_valid=s.isValid(),volume_mm3=s.Volume,tests=results,max_occlusion=max(p[-1] for p in results)),indent=2))


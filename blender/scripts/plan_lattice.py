import shapely as sh, math, json, pathlib
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
p=pathlib.Path(__file__).parent
shape=[(0,103),(75,103),(121,76),(159,35),(159,-35),(126,-80),(110,-105),(0,-105)]
outer=Polygon(shape+[(-x,y) for x,y in reversed(shape[1:-1])])
out=outer.buffer(-20,join_style=2).buffer(20,quad_segs=20)
edges=[];pads=[]
def link(*pts,w=3.65): edges.append(LineString(pts).buffer(w/2,quad_segs=10))
def pad(x,y,r):pads.append(Point(x,y).buffer(r,quad_segs=16))
for s in [-1,1]:
 for x,y,r in [(132,12,8),(132,-12,8),(110,-3,5),(110,-54,5),(29,16,6.6),(29,-52,6.6),(83,-82,6),(93,-82,6)]:pad(x*s,y,r)
 link((s*132,-40),(s*132,45))
 link((s*154,-6),(s*132,-12),(s*110,-54),(s*88,-82),(s*95,-104))
 link((s*158,12),(s*132,12),(s*110,-3),(s*29,16))
 link((s*88,-82),(s*29,-52),(0,-81))
 link((s*132,12),(s*65,100))
 link((s*29,-52),(s*29,16))
 link((s*83,-82),(s*93,-82))
 link((s*110,-54),(s*29,-52))
 link((s*29,16),(s*50,90))
for x,y in [(-50,29),(-50,90),(33,90),(0,29),(-50,48),(19,90)]:pad(x,y,6)
for x,y in [(-95,-65),(-3,-65),(-95,6),(-3,6),(23.5,-60.5),(78.5,-60.5),(23.5,-17.5),(78.5,-17.5)]:pad(x,y,4.7)
link((-95,6),(-95,-65),(-88,-82))
link((-110,-3),(-95,6),(-50,29),(0,29),(29,16),(132,12))
link((-50,29),(-50,90),(50,90))
link((-50,90),(0,29),(33,90))
link((-3,6),(-3,-65),(29,-52))
link((-29,16),(29,16))
link((23.5,-60.5),(29,-52),(23.5,-17.5),(29,16))
link((78.5,-60.5),(78.5,-17.5),(110,-3))
link((0,-81),(0,-104)) if False else None
link((-29,-52),(-3,-65))
link((-21,-73),(-19,-87),(-19,-105))
link((21,-73),(19,-87),(19,-105))
link((-19,-80),(19,-80))
support=unary_union(pads+edges)
void=out.buffer(-4.15).difference(support)
def polys(s):return list(s.geoms) if hasattr(s,'geoms') else [s]
paths=[]
for x in polys(void.buffer(-4.08,quad_segs=12)):
 if x.area>22:
  off=x.simplify(.075,preserve_topology=True)
  profile=off.buffer(4.08,quad_segs=20)
  if profile.interiors:print('island!',profile.bounds)
  paths.append(profile)
plate=out.difference(unary_union(paths))
print(len(paths),plate.geom_type,plate.area,plate.area*.0162,plate.area*.0064, 'pads',unary_union(pads).area)
print('loose pads',[(round(a.centroid.x),round(a.centroid.y)) for a in pads if a.distance(unary_union(edges))>0])
for f in paths:
 if f.interiors:print('ERROR')
# Recover tangent arcs on the rounded apertures
def arcs(poly):
 pts=list(poly.exterior.coords)[:-1]
 def center(a,b,c):
  x,y=a;u,v=b[0]-x,b[1]-y;w,z=c[0]-x,c[1]-y
  t=2*(u*z-w*v)
  if abs(t)<1e-10:return None
  return (x+((u*u+v*v)*z-(w*w+z*z)*v)/t,y+((w*w+z*z)*u-(u*u+v*v)*w)/t)
 i=max(range(len(pts)),key=lambda i:math.dist(pts[i],pts[i-1]))
 pts=pts[i:]+pts[:i]+[pts[i]]
 j=0;segments=[]
 while j<len(pts)-1:
  k=j+1
  if j+2<len(pts):
   c=center(*pts[j:j+3])
   if c and abs(math.dist(c,pts[j])-4.08)<.001:
    k+=1
    while k+1<len(pts) and abs(math.dist(c,pts[k+1])-4.08)<1e-5:k+=1
  segments.append([pts[j],pts[k]] if k==j+1 else [pts[j],pts[(j+k)//2],pts[k]])
  j=k
 return segments
(p/'lattice.json').write_text(json.dumps(dict(cuts=[arcs(f) for f in paths],pads=[[q.centroid.x,q.centroid.y,math.sqrt(q.area/math.pi)] for q in pads])))
from PIL import Image,ImageDraw
im=Image.new('RGB',(960,640),'#eeeeee');d=ImageDraw.Draw(im)
def draw(q,c):d.polygon([(480+x*3,320-y*3) for x,y in q.exterior.coords],fill=c)
draw(out,'#103040')
for q in paths:draw(q,'#eeeeee')
for q in pads:draw(q,'#ff9944')
im.save(p/'deck_plan.png')

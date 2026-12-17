"""Build distance-to-water grids from Natural Earth 10m vectors."""
import json, gzip, base64, numpy as np
from shapely.geometry import shape, Point, box
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.spatial import cKDTree
R=6371.0088; D='data/'
load=lambda n:[(shape(f['geometry']),f['properties']) for f in json.load(open(D+n+'.geojson'))['features']]
parts=lambda g:[g] if g.geom_type=='Polygon' else list(g.geoms)
def area(p):
    def ring(c):
        c=np.radians(np.asarray(c.coords));l,t=c[:,0],c[:,1]
        return abs(np.sum((l[1:]-l[:-1])*(2+np.sin(t[1:])+np.sin(t[:-1])))/2)*R*R
    return ring(p.exterior)-sum(ring(h) for h in p.interiors)

ocean_parts=[p for g,_ in load('ne_10m_ocean') for p in parts(g)]
caspian=[p for p in ocean_parts if p.contains(Point(51,42))]
assert len(caspian)==1 and caspian[0].bounds[2]<60, caspian[0].bounds
ocean=[p for p in ocean_parts if p is not caspian[0]]
lakes=[(p,pr.get('name') or '',area(p)) for g,pr in load('ne_10m_lakes') for p in parts(g)]
chad=[p for p,n,a in lakes if n=='Lake Chad']; assert chad
tier=lambda lo,hi:[p for p,n,a in lakes if lo<=a<hi and n!='Lake Chad']
BLACK=box(27.4,40.9,42,47.4)

def coast(polys):
    """Points every <=1 km along shorelines, skipping artificial map-edge seams."""
    out=[]
    for p in polys:
        for ring in [p.exterior,*p.interiors]:
            c=np.asarray(ring.coords); a,b=c[:-1],c[1:]
            seam=((abs(a[:,0])>179.999)&(abs(b[:,0])>179.999))|((abs(a[:,1])>89.9)&(abs(b[:,1])>89.9))
            a,b=a[~seam],b[~seam]
            km=np.hypot((b[:,0]-a[:,0])*np.cos(np.radians((a[:,1]+b[:,1])/2)),b[:,1]-a[:,1])*111.2
            n=np.maximum(np.ceil(km),1).astype(int)
            i=np.repeat(np.arange(len(n)),n); t=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n))/n[i]
            out.append(a[i]+(b[i]-a[i])*t[:,None])
    return np.concatenate(out)
def xyz(lon,lat):
    l,t=np.radians(lon),np.radians(lat)
    return np.stack([np.cos(t)*np.cos(l),np.cos(t)*np.sin(l),np.sin(t)],-1).astype(np.float64)

oc=coast(ocean)
in_black=(oc[:,0]>27.4)&(oc[:,0]<42)&(oc[:,1]>40.9)&(oc[:,1]<47.4)
layers={'ocean':oc[~in_black],'black':oc[in_black],'caspian':coast(caspian),
 'l50':coast(tier(5e4,1e12)),'l10':coast(tier(1e4,5e4)),'l25':coast(tier(2500,1e4)),
 'l1':coast(tier(1000,2500)),'chad':coast(chad)}
trees={k:cKDTree(xyz(v[:,0],v[:,1])) for k,v in layers.items()}
def km(tree,pts): 
    c,_=tree.query(pts,workers=-1); return 2*R*np.arcsin(np.clip(c/2,0,1))

land_shapes=[g for g,_ in load('ne_10m_land')]
water_in_land=[p for p,_,_ in lakes]+caspian
def grid(step):
    w,h=round(360/step),round(180/step); tf=from_origin(-180,90,step,step)
    land=rasterize(land_shapes,(h,w),transform=tf,dtype='uint8')
    land[rasterize(water_in_land,(h,w),transform=tf,dtype='uint8')==1]=0
    lon=-180+step*(np.arange(w)+.5); lat=90-step*(np.arange(h)+.5)
    return land.astype(bool),lon,lat

SETS={'ocean only':['ocean'],'ocean + Black Sea':['ocean','black'],
 'ocean + huge (>=10k km2, Black, Caspian, Chad)':['ocean','black','caspian','l50','l10','chad'],
 'same + lakes >=2500 (Great Salt Lake)':['ocean','black','caspian','l50','l10','l25','chad']}
B=xyz(np.array([-105.2705]),np.array([40.0150]))
boulder={k:float(km(trees[k],B)[0]) for k in layers}
print('Boulder km per layer',{k:round(v) for k,v in boulder.items()})

land,lon,lat=grid(0.1); LON,LAT=np.meshgrid(lon,lat)
pts=xyz(LON[land],LAT[land]); wt=np.cos(np.radians(LAT[land])); noant=LAT[land]>-60
dist={k:km(t,pts).astype(np.float32) for k,t in trees.items()}
print('land area Mkm2',wt.sum()*(R*np.radians(.1))**2/1e6)
for name,keys in SETS.items():
    d=np.min([dist[k] for k in keys],axis=0); b=min(boulder[k] for k in keys)
    f=lambda m:100*wt[m&(d>b)].sum()/wt[m].sum()
    i=np.argmax(d)
    print(f'{name}: Boulder {b:.0f} km | farther: {f(np.ones_like(noant)):.2f}% all land, {f(noant):.2f}% no Antarctica | max {d[i]:.0f} at {LAT[land][i]:.1f},{LON[land][i]:.1f}')

# web grids (0.25 degree)
land,lon,lat=grid(0.25); LON,LAT=np.meshgrid(lon,lat); allpts=xyz(LON.ravel(),LAT.ravel())
# category raster for drawing: 0 ocean, 1 land, 2.. one code per water layer, 9 small water
tf=from_origin(-180,90,.25,.25); shp=land.shape
mask=lambda g:rasterize(g,shp,transform=tf,dtype='uint8')==1
cat=np.where(mask(land_shapes),1,0).astype(np.uint8)
cat[(cat==0)&(LON>27.4)&(LON<42)&(LAT>40.9)&(LAT<47.4)]=2
cat[mask(water_in_land)]=9
for code,g in [(3,caspian),(4,tier(5e4,1e12)),(5,tier(1e4,5e4)),(6,tier(2500,1e4)),(7,tier(1000,2500)),(8,chad)]:
    cat[mask(g)]=code
blob=[cat.tobytes()]
for k,t in trees.items():
    g=np.rint(km(t,allpts)).astype(np.uint16).reshape(land.shape)
    d=np.diff(g,axis=1,prepend=np.uint16(0))       # row-wise deltas compress far better
    blob.append(d.astype('<u2').tobytes())
    dist[k]=g
w=np.cos(np.radians(LAT[land]))
for name,keys in SETS.items():
    d=np.min([dist[k][land] for k in keys],axis=0); b=round(min(boulder[k] for k in keys))
    print('web grid',name,f'{100*w[d>b].sum()/w.sum():.2f}%')
z=base64.b64encode(gzip.compress(b''.join(blob),9)).decode()
open('data.b64','w').write(z); json.dump(boulder,open('boulder.json','w')); json.dump(list(layers),open('layers.json','w')); print('payload MB',len(z)/1e6)

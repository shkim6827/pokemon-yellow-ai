import sys,time; sys.path.insert(0,'app')
import world as W
from emu import Emu
from nav import Nav
e=Emu(); e.speed=0; e.load('probe')
for _ in range(3): e.press('b',6,30)
n=Nav(e); print(n.ascii(), e.ready())
for dst in ('PALLET_TOWN','OAKS_LAB','VIRIDIAN_POKECENTER','PEWTER_GYM','CERULEAN_GYM','VERMILION_CITY','INDIGO_PLATEAU_LOBBY'):
    t=time.time(); p=n.search(lambda a,b,c:a==W.MAP_ID[dst])
    ms=[]
    for d,v,k in p or []:
        if not ms or ms[-1]!=W.MAPS[v[0]]: ms.append(W.MAPS[v[0]])
    print(dst,p and len(p),round(time.time()-t,2),ms)

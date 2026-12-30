import sys; sys.path.insert(0,'app')
import world as w
print(len(w._M), len(w.SPECIES), len(w.MOVES), len(w.ITEMS), len(w.CHART))
print('pairs', sorted(w.PAIR_LAND)[:6], len(w.PAIR_LAND), 'water', len(w.PAIR_WATER), 'ledge', sorted(w.LEDGE))
print(w.move(84), w.move(85), w.species(0x54), w.species(0x24), w.eff(0x17,[0x15,2]))
bad=0
for i,h in w.HEADERS.items():
    if h['tileset']>24 or len(h['warps'])>40 or any(d!=255 and d not in w.HEADERS for *_,d in h['warps']) : bad+=1; print('odd',i,w.MAPS[i],h)
    for d,c in h['conn'].items():
        op=dict(up='down',down='up',left='right',right='left')[d]
        if w.HEADERS[c]['conn'].get(op)!=i: print('asym',w.MAPS[i],d,w.MAPS[c])
print('maps',len(w.HEADERS),'bad',bad)
for n in ('PALLET_TOWN','VIRIDIAN_FOREST','SILPH_CO_5F','ROUTE_23'):
    h=w.HEADERS[w.MAP_ID[n]]; print(n,h['H'],h['W'],{k:w.MAPS[v] for k,v in h['conn'].items()},[(y,x,w.MAPS.get(d,d)) for y,x,_,d in h['warps']])

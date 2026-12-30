"""셀 단위 전역 길찾기. 현재 맵은 RAM, 나머지는 ROM 지형을 쓴다."""
import heapq
from functools import lru_cache
import world as W
D = dict(up=(-1, 0), down=(1, 0), left=(0, -1), right=(0, 1))

@lru_cache(None)
def ts(i): return W.tileset(i)

@lru_cache(None)
def static_grid(i):
    b = W.ROM[W.HDR_BANK + i]; o = W.off(b, W.r16(W.HDR_PTR + 2 * i)); h = W.HEADERS[i]
    blk = W.off(b, W.r16(o + 3)); t = ts(h['tileset'])['blocks']; w = h['W']
    return [[W.ROM[t + 16 * W.ROM[blk + (y // 2) * w + x // 2] + ((y % 2) * 2 + 1) * 4 + (x % 2) * 2] for x in range(w * 2)] for y in range(h['H'] * 2)]

@lru_cache(None)
def conns(i):
    b = W.ROM[W.HDR_BANK + i]; o = W.off(b, W.r16(W.HDR_PTR + 2 * i)); f = W.ROM[o + 9]; p = o + 10; out = {}
    s = lambda v: v - 256 if v > 127 else v
    for bit, d in ((8, 'up'), (4, 'down'), (2, 'left'), (1, 'right')):
        if f & bit: out[d] = (W.ROM[p], W.ROM[p + 7], W.ROM[p + 8]); p += 11
    return out

@lru_cache(None)
def outside_of(i): return [m for m, h in W.HEADERS.items() if any(d == i for *_, d in h['warps'])]

def live_grid(e):
    m = e.m; H, w = m[0xD367], m[0xD368]; t = ts(m[0xD366])['blocks']
    return [[W.ROM[t + 16 * m[0xC6E8 + (y // 2 + 3) * (w + 6) + x // 2 + 3] + ((y % 2) * 2 + 1) * 4 + (x % 2) * 2] for x in range(w * 2)] for y in range(H * 2)]

class Nav:
    def __init__(self, e): self.e = e; self.banned = set(); self.surf = False
    def search(self, goal, here_only=False, limit=400000, avoid_grass=True):
        """goal(map,y,x)->bool. 반환: [(dir, (map,y,x), kind)]"""
        e = self.e; cur = e.pos; live = live_grid(e)
        blocked = {(y, x) for _, y, x, _ in e.sprites()}
        last = e.m[0xD364]; surfing = e.m[0xD6FF] == 2
        grid = lambda i: live if i == cur[0] else static_grid(i)
        dist = {cur: 0}; prev = {}; q = [(0, cur)]; n = 0
        while q:
            c, u = heapq.heappop(q)
            if c > dist[u]: continue
            if goal(*u) and u != cur or (u == cur and goal(*u) and not prev.get(u)):
                path = []
                while u in prev: v, d, k = prev[u]; path.append((d, u, k)); u = v
                return path[::-1]
            n += 1
            if n > limit: return None
            i, y, x = u; h = W.HEADERS[i]; g = grid(i); T = ts(h['tileset']); H2, W2 = h['H'] * 2, h['W'] * 2; t = g[y][x]
            nb = []
            warp = next((w for w in h['warps'] if (w[0], w[1]) == (y, x)), None)
            if warp and not here_only:
                ds = [last] if warp[3] == 255 and i == cur[0] else outside_of(i) if warp[3] == 255 else [warp[3]]
                for dm in ds:
                    if dm in W.HEADERS and warp[2] < len(W.HEADERS[dm]['warps']) and (u, dm) not in self.banned:
                        wy, wx = W.HEADERS[dm]['warps'][warp[2]][:2]; nb.append(('warp', (dm, wy, wx), 'warp', 4))
            for d, (dy, dx) in D.items():
                ny, nx = y + dy, x + dx
                if not (0 <= ny < H2 and 0 <= nx < W2):
                    if d in conns(i) and not here_only:
                        cm, ya, xa = conns(i)[d]
                        v = (cm, ya, x + xa & 255) if dy else (cm, y + ya & 255, xa)
                        g2 = grid(cm); T2 = ts(W.HEADERS[cm]['tileset'])
                        if v[1] < len(g2) and v[2] < len(g2[0]):
                            ut = g2[v[1]][v[2]]
                            if (ut in T2['passable'] or self.surf and ut == 0x14) and (u, cm) not in self.banned: nb.append((d, v, 'edge', 2))
                    continue
                ut = g[ny][nx]; v = (i, ny, nx)
                if i == cur[0] and (ny, nx) in blocked: continue
                if (u, v) in self.banned: continue
                if ut in T['passable']:
                    pr = W.PAIR_LAND
                    if (h['tileset'], t, ut) in pr: continue
                    k = 1 + (3 if avoid_grass and ut == T['grass'] else 0) + (8 if any((w[0], w[1]) == (ny, nx) for w in h['warps']) else 0)
                    nb.append((d, v, 'walk', k))
                elif self.surf and ut in (0x14, 0x32, 0x48) and h['tileset'] in (0, 3, 5, 7, 13, 14, 17, 22, 23) and (h['tileset'], t, ut) not in W.PAIR_WATER:
                    nb.append((d, v, 'walk' if (surfing and i == cur[0]) or t in (0x14, 0x32, 0x48) else 'surf', 1))
                elif h['tileset'] == 0 and (d, t, ut) in W.LEDGE:
                    ly, lx = ny + dy, nx + dx
                    if 0 <= ly < H2 and 0 <= lx < W2 and not (i == cur[0] and (ly, lx) in blocked): nb.append((d, (i, ly, lx), 'ledge', 2))
            for d, v, k, w in nb:
                if c + w < dist.get(v, 1 << 30): dist[v] = c + w; prev[v] = (u, d, k); heapq.heappush(q, (c + w, v))
        return None
    def ascii(self):
        e = self.e; g = live_grid(e); T = ts(e.m[0xD366]); _, py, px = e.pos
        o = [['G' if t == T['grass'] else '.' if t in T['passable'] else '~' if t == 0x14 and e.m[0xD366] in (0, 3, 5, 7, 13, 14, 17, 22, 23) else 'T' if t == 0x3D and e.m[0xD366] == 0 else '#' for t in r] for r in g]
        def put(y, x, ch):
            if 0 <= y < len(o) and 0 <= x < len(o[0]): o[y][x] = ch
        for y, x in e.signs(): put(y, x, 'S')
        for i in range(min(e.m[0xD3AD], 32)): put(e.m[0xD3AE + 4 * i], e.m[0xD3AF + 4 * i], 'W')
        for _, y, x, _ in e.sprites(): put(y, x, 'N')
        put(py, px, '@')
        y0 = max(0, py - 20); x0 = max(0, px - 24)
        rows = [''.join(r[x0:x0 + 48]) for r in o[y0:y0 + 40]]
        return f'(왼쪽 위 = x{x0},y{y0})\n' + '\n'.join(f'{y0 + k:3d} {r}' for k, r in enumerate(rows))

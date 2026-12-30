"""ROM에서 정적 데이터(맵, 기술, 종족값, 상성)를 읽는다."""
from pathlib import Path
from collections import deque
ROOT = Path(__file__).resolve().parent.parent
(ROOT / 'rom').mkdir(exist_ok=True)
def _find_rom():
    for p in sorted((ROOT / 'rom').glob('*.gb')):
        if p.read_bytes()[0x134:0x142] == b'POKEMON YELAPS': return p
    raise SystemExit(f"한글판 포켓몬 옐로우 ROM을 찾지 못했습니다. 본인이 가진 .gb 파일을 {ROOT / 'rom'} 폴더에 넣어주세요.")
ROM_PATH = _find_rom(); ROM = ROM_PATH.read_bytes()
off = lambda bank, ptr: ptr if ptr < 0x4000 else bank * 0x4000 + (ptr & 0x3FFF)
r16 = lambda o: ROM[o] | ROM[o + 1] << 8

_M = """PALLET_TOWN VIRIDIAN_CITY PEWTER_CITY CERULEAN_CITY LAVENDER_TOWN VERMILION_CITY CELADON_CITY FUCHSIA_CITY CINNABAR_ISLAND INDIGO_PLATEAU SAFFRON_CITY -
ROUTE_1 ROUTE_2 ROUTE_3 ROUTE_4 ROUTE_5 ROUTE_6 ROUTE_7 ROUTE_8 ROUTE_9 ROUTE_10 ROUTE_11 ROUTE_12 ROUTE_13 ROUTE_14 ROUTE_15 ROUTE_16 ROUTE_17 ROUTE_18 ROUTE_19 ROUTE_20 ROUTE_21 ROUTE_22 ROUTE_23 ROUTE_24 ROUTE_25
REDS_HOUSE_1F REDS_HOUSE_2F BLUES_HOUSE OAKS_LAB VIRIDIAN_POKECENTER VIRIDIAN_MART VIRIDIAN_SCHOOL_HOUSE VIRIDIAN_NICKNAME_HOUSE VIRIDIAN_GYM DIGLETTS_CAVE_ROUTE_2 VIRIDIAN_FOREST_NORTH_GATE ROUTE_2_TRADE_HOUSE ROUTE_2_GATE VIRIDIAN_FOREST_SOUTH_GATE VIRIDIAN_FOREST
MUSEUM_1F MUSEUM_2F PEWTER_GYM PEWTER_NIDORAN_HOUSE PEWTER_MART PEWTER_SPEECH_HOUSE PEWTER_POKECENTER MT_MOON_1F MT_MOON_B1F MT_MOON_B2F CERULEAN_TRASHED_HOUSE CERULEAN_TRADE_HOUSE CERULEAN_POKECENTER CERULEAN_GYM BIKE_SHOP CERULEAN_MART MT_MOON_POKECENTER -
ROUTE_5_GATE UNDERGROUND_PATH_ROUTE_5 DAYCARE ROUTE_6_GATE UNDERGROUND_PATH_ROUTE_6 - ROUTE_7_GATE UNDERGROUND_PATH_ROUTE_7 - ROUTE_8_GATE UNDERGROUND_PATH_ROUTE_8 ROCK_TUNNEL_POKECENTER ROCK_TUNNEL_1F POWER_PLANT ROUTE_11_GATE_1F DIGLETTS_CAVE_ROUTE_11 ROUTE_11_GATE_2F ROUTE_12_GATE_1F BILLS_HOUSE
VERMILION_POKECENTER POKEMON_FAN_CLUB VERMILION_MART VERMILION_GYM VERMILION_PIDGEY_HOUSE VERMILION_DOCK SS_ANNE_1F SS_ANNE_2F SS_ANNE_3F SS_ANNE_B1F SS_ANNE_BOW SS_ANNE_KITCHEN SS_ANNE_CAPTAINS_ROOM SS_ANNE_1F_ROOMS SS_ANNE_2F_ROOMS SS_ANNE_B1F_ROOMS - - - VICTORY_ROAD_1F - - - - LANCES_ROOM - - - - HALL_OF_FAME
UNDERGROUND_PATH_NORTH_SOUTH CHAMPIONS_ROOM UNDERGROUND_PATH_WEST_EAST CELADON_MART_1F CELADON_MART_2F CELADON_MART_3F CELADON_MART_4F CELADON_MART_ROOF CELADON_MART_ELEVATOR CELADON_MANSION_1F CELADON_MANSION_2F CELADON_MANSION_3F CELADON_MANSION_ROOF CELADON_MANSION_ROOF_HOUSE CELADON_POKECENTER CELADON_GYM GAME_CORNER CELADON_MART_5F GAME_CORNER_PRIZE_ROOM CELADON_DINER CELADON_CHIEF_HOUSE CELADON_HOTEL
LAVENDER_POKECENTER POKEMON_TOWER_1F POKEMON_TOWER_2F POKEMON_TOWER_3F POKEMON_TOWER_4F POKEMON_TOWER_5F POKEMON_TOWER_6F POKEMON_TOWER_7F MR_FUJIS_HOUSE LAVENDER_MART LAVENDER_CUBONE_HOUSE FUCHSIA_MART FUCHSIA_BILLS_GRANDPAS_HOUSE FUCHSIA_POKECENTER WARDENS_HOUSE SAFARI_ZONE_GATE FUCHSIA_GYM FUCHSIA_MEETING_ROOM SEAFOAM_ISLANDS_B1F SEAFOAM_ISLANDS_B2F SEAFOAM_ISLANDS_B3F SEAFOAM_ISLANDS_B4F VERMILION_OLD_ROD_HOUSE FUCHSIA_GOOD_ROD_HOUSE
POKEMON_MANSION_1F CINNABAR_GYM CINNABAR_LAB CINNABAR_LAB_TRADE_ROOM CINNABAR_LAB_METRONOME_ROOM CINNABAR_LAB_FOSSIL_ROOM CINNABAR_POKECENTER CINNABAR_MART - INDIGO_PLATEAU_LOBBY COPYCATS_HOUSE_1F COPYCATS_HOUSE_2F FIGHTING_DOJO SAFFRON_GYM SAFFRON_PIDGEY_HOUSE SAFFRON_MART SILPH_CO_1F SAFFRON_POKECENTER MR_PSYCHICS_HOUSE
ROUTE_15_GATE_1F ROUTE_15_GATE_2F ROUTE_16_GATE_1F ROUTE_16_GATE_2F ROUTE_16_FLY_HOUSE ROUTE_12_SUPER_ROD_HOUSE ROUTE_18_GATE_1F ROUTE_18_GATE_2F SEAFOAM_ISLANDS_1F ROUTE_22_GATE VICTORY_ROAD_2F ROUTE_12_GATE_2F VERMILION_TRADE_HOUSE DIGLETTS_CAVE VICTORY_ROAD_3F ROCKET_HIDEOUT_B1F ROCKET_HIDEOUT_B2F ROCKET_HIDEOUT_B3F ROCKET_HIDEOUT_B4F ROCKET_HIDEOUT_ELEVATOR - - -
SILPH_CO_2F SILPH_CO_3F SILPH_CO_4F SILPH_CO_5F SILPH_CO_6F SILPH_CO_7F SILPH_CO_8F POKEMON_MANSION_2F POKEMON_MANSION_3F POKEMON_MANSION_B1F SAFARI_ZONE_EAST SAFARI_ZONE_NORTH SAFARI_ZONE_WEST SAFARI_ZONE_CENTER SAFARI_ZONE_CENTER_REST_HOUSE SAFARI_ZONE_SECRET_HOUSE SAFARI_ZONE_WEST_REST_HOUSE SAFARI_ZONE_EAST_REST_HOUSE SAFARI_ZONE_NORTH_REST_HOUSE CERULEAN_CAVE_2F CERULEAN_CAVE_B1F CERULEAN_CAVE_1F NAME_RATERS_HOUSE CERULEAN_BADGE_HOUSE - ROCK_TUNNEL_B1F SILPH_CO_9F SILPH_CO_10F SILPH_CO_11F SILPH_CO_ELEVATOR - - TRADE_CENTER COLOSSEUM - - - - LORELEIS_ROOM BRUNOS_ROOM AGATHAS_ROOM SUMMER_BEACH_HOUSE""".split()
MAPS = {i: (n if n != '-' else f'UNUSED_{i:02X}') for i, n in enumerate(_M)}
MAP_ID = {n: i for i, n in MAPS.items()}

SPECIES = """이상해씨 이상해풀 이상해꽃 파이리 리자드 리자몽 꼬부기 어니부기 거북왕 캐터피 단데기 버터플 뿔충이 딱충이 독침붕 구구 피죤 피죤투 꼬렛 레트라 깨비참 깨비드릴조 아보 아보크 피카츄 라이츄 모래두지 고지 니드런♀ 니드리나 니드퀸 니드런♂ 니드리노 니드킹 삐삐 픽시 식스테일 나인테일 푸린 푸크린 주뱃 골뱃 뚜벅쵸 냄새꼬 라플레시아 파라스 파라섹트 콘팡 도나리 디그다 닥트리오 나옹 페르시온 고라파덕 골덕 망키 성원숭 가디 윈디 발챙이 슈륙챙이 강챙이 캐이시 윤겔라 후딘 알통몬 근육몬 괴력몬 모다피 우츠동 우츠보트 왕눈해 독파리 꼬마돌 데구리 딱구리 포니타 날쌩마 야돈 야도란 코일 레어코일 파오리 두두 두트리오 쥬쥬 쥬레곤 질퍽이 질뻐기 셀러 파르셀 고오스 고우스트 팬텀 롱스톤 슬리프 슬리퍼 크랩 킹크랩 찌리리공 붐볼 아라리 나시 탕구리 텅구리 시라소몬 홍수몬 내루미 또가스 또도가스 뿔카노 코뿌리 럭키 덩쿠리 캥카 쏘드라 시드라 콘치 왕콘치 별가사리 아쿠스타 마임맨 스라크 루주라 에레브 마그마 쁘사이저 켄타로스 잉어킹 갸라도스 라프라스 메타몽 이브이 샤미드 쥬피썬더 부스터 폴리곤 암나이트 암스타 투구 투구푸스 프테라 잠만보 프리져 썬더 파이어 미뇽 신뇽 망나뇽 뮤츠 뮤""".split()
MOVES = """Pound KarateChop DoubleSlap CometPunch MegaPunch PayDay FirePunch IcePunch ThunderPunch Scratch ViceGrip Guillotine RazorWind SwordsDance Cut Gust WingAttack Whirlwind Fly Bind Slam VineWhip Stomp DoubleKick MegaKick JumpKick RollingKick SandAttack Headbutt HornAttack FuryAttack HornDrill Tackle BodySlam Wrap TakeDown Thrash DoubleEdge TailWhip PoisonSting Twineedle PinMissile Leer Bite Growl Roar Sing Supersonic SonicBoom Disable Acid Ember Flamethrower Mist WaterGun HydroPump Surf IceBeam Blizzard Psybeam BubbleBeam AuroraBeam HyperBeam Peck DrillPeck Submission LowKick Counter SeismicToss Strength Absorb MegaDrain LeechSeed Growth RazorLeaf SolarBeam PoisonPowder StunSpore SleepPowder PetalDance StringShot DragonRage FireSpin ThunderShock Thunderbolt ThunderWave Thunder RockThrow Earthquake Fissure Dig Toxic Confusion Psychic Hypnosis Meditate Agility QuickAttack Rage Teleport NightShade Mimic Screech DoubleTeam Recover Harden Minimize Smokescreen ConfuseRay Withdraw DefenseCurl Barrier LightScreen Haze Reflect FocusEnergy Bide Metronome MirrorMove SelfDestruct EggBomb Lick Smog Sludge BoneClub FireBlast Waterfall Clamp Swift SkullBash SpikeCannon Constrict Amnesia Kinesis SoftBoiled HiJumpKick Glare DreamEater PoisonGas Barrage LeechLife LovelyKiss SkyAttack Transform Bubble DizzyPunch Spore Flash Psywave Splash AcidArmor Crabhammer Explosion FurySwipes Bonemerang Rest RockSlide HyperFang Sharpen Conversion TriAttack SuperFang Slash Substitute Struggle""".split()
_I = """MASTER_BALL ULTRA_BALL GREAT_BALL POKE_BALL TOWN_MAP BICYCLE SURFBOARD SAFARI_BALL POKEDEX MOON_STONE ANTIDOTE BURN_HEAL ICE_HEAL AWAKENING PARLYZ_HEAL FULL_RESTORE MAX_POTION HYPER_POTION SUPER_POTION POTION BOULDERBADGE CASCADEBADGE THUNDERBADGE RAINBOWBADGE SOULBADGE MARSHBADGE VOLCANOBADGE EARTHBADGE ESCAPE_ROPE REPEL OLD_AMBER FIRE_STONE THUNDER_STONE WATER_STONE HP_UP PROTEIN IRON CARBOS CALCIUM RARE_CANDY DOME_FOSSIL HELIX_FOSSIL SECRET_KEY ITEM_2C BIKE_VOUCHER X_ACCURACY LEAF_STONE CARD_KEY NUGGET ITEM_32 POKE_DOLL FULL_HEAL REVIVE MAX_REVIVE GUARD_SPEC SUPER_REPEL MAX_REPEL DIRE_HIT COIN FRESH_WATER SODA_POP LEMONADE SS_TICKET GOLD_TEETH X_ATTACK X_DEFEND X_SPEED X_SPECIAL COIN_CASE OAKS_PARCEL ITEMFINDER SILPH_SCOPE POKE_FLUTE LIFT_KEY EXP_ALL OLD_ROD GOOD_ROD SUPER_ROD PP_UP ETHER MAX_ETHER ELIXER MAX_ELIXER""".split()
ITEMS = {i + 1: n for i, n in enumerate(_I)}
ITEMS.update({0xC4 + i: f'HM0{i+1}_{n}' for i, n in enumerate(['CUT', 'FLY', 'SURF', 'STRENGTH', 'FLASH'])})
ITEMS.update({0xC9 + i: f'TM{i+1:02d}' for i in range(50)})
TYPES = {0: 'Normal', 1: 'Fighting', 2: 'Flying', 3: 'Poison', 4: 'Ground', 5: 'Rock', 7: 'Bug', 8: 'Ghost',
         0x14: 'Fire', 0x15: 'Water', 0x16: 'Grass', 0x17: 'Electric', 0x18: 'Psychic', 0x19: 'Ice', 0x1A: 'Dragon'}

def _find(sig, what):
    o = ROM.find(bytes(sig))
    if o < 0: raise RuntimeError(f'ROM에서 {what} 테이블을 찾지 못함')
    return o
DEX_ORDER = _find([112, 115, 32, 35, 21, 100, 34, 80], '도감순서')
MOVE_TBL = _find([1, 0, 40, 0, 255, 35, 2, 0], '기술')
BASE_TBL = _find([1, 45, 49, 49, 45, 65, 0x16, 3], '종족값')
TYPE_TBL = _find([0x15, 0x14, 0x14, 0x14, 0x16, 0x14], '상성')
TILESET_TBL, HDR_PTR, HDR_BANK, PAIRS, LEDGES = 0xC55C, 0xFC1F2, 0xFC3E4, 0x0ADA, off(6, 0x6851)

def dex(idx): return ROM[DEX_ORDER + idx - 1] if 0 < idx <= 190 else 0
def species(idx):
    d = dex(idx); return SPECIES[d - 1] if d else f'?{idx}'
def move(i):
    o = MOVE_TBL + 6 * (i - 1); _, eff, pw, ty, acc, pp = ROM[o:o + 6]
    return dict(id=i, name=MOVES[i - 1], effect=eff, power=pw, type=ty, acc=acc / 255, pp=pp)
CHART = {}
_o = TYPE_TBL
while ROM[_o] != 0xFF: CHART[ROM[_o], ROM[_o + 1]] = ROM[_o + 2] / 10; _o += 3
def eff(ty, defs):
    k = 1.0
    for d in set(defs): k *= CHART.get((ty, d), 1)
    return k

def tileset(t):
    o = TILESET_TBL + 12 * t; b = ROM[o]
    c = off(1, r16(o + 5)); e = ROM.index(0xFF, c)
    return dict(blocks=off(b, r16(o + 1)), passable=set(ROM[c:e]), counters=set(ROM[o + 7:o + 10]) - {255}, grass=ROM[o + 10])
def _pairs(o):
    s = set()
    while ROM[o] != 0xFF: s |= {(ROM[o], ROM[o + 1], ROM[o + 2]), (ROM[o], ROM[o + 2], ROM[o + 1])}; o += 3
    return s, o + 1
PAIR_LAND, _n = _pairs(PAIRS)
PAIR_WATER, _ = _pairs(_n)
LEDGE = set()
_o = LEDGES
while ROM[_o] != 0xFF: LEDGE.add(({0: 'down', 4: 'up', 8: 'left', 12: 'right'}[ROM[_o]], ROM[_o + 1], ROM[_o + 2])); _o += 4

def header(i):
    """맵의 연결/워프/오브젝트. 실패하면 None."""
    if MAPS.get(i, 'UNUSED').startswith('UNUSED'): return None
    b = ROM[HDR_BANK + i]; o = off(b, r16(HDR_PTR + 2 * i))
    h = dict(tileset=ROM[o], H=ROM[o + 1], W=ROM[o + 2], conn={}, warps=[])
    f = ROM[o + 9]; p = o + 10
    for bit, d in ((8, 'up'), (4, 'down'), (2, 'left'), (1, 'right')):
        if f & bit: h['conn'][d] = ROM[p]; p += 11
    q = off(b, r16(p)); n = ROM[q + 1]
    for k in range(n): h['warps'].append(tuple(ROM[q + 2 + 4 * k:q + 6 + 4 * k]))  # y,x,dest warp,dest map
    return h
HEADERS = {i: h for i in MAPS if (h := header(i))}

import math, random, sys, os, time, shutil, tempfile, array, subprocess
from collections import deque
import pygame

W, H = 1280, 720          # розмір екрана
WW, WH = 3200, 2000       # розмір карти
kills_to_win = 5
pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
try:
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.SCALED)
except pygame.error:
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
pygame.display.set_caption("Rivals Duel")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
small = pygame.font.SysFont("arial", 20)
big = pygame.font.SysFont("arial", 56, bold=True)
logo_font = pygame.font.SysFont("arial", 120, bold=True)
banner_font = pygame.font.SysFont("arial", 44, bold=True)
tag_font = pygame.font.SysFont("arial", 15, bold=True)

# ---------------- Звуки (створюються кодом, окремих файлів не треба) ----------------
SOUND_OK = False
snds = {}
volume = 0.7                 # загальна гучність 0..1 (змінюється в меню паузи)
RATE, CH = 22050, 1

def _tone(dur, f0, f1=None, wave="sine", noise=0.0, vol=0.5, decay=5.0, delay=0.0):
    """Повертає список семплів: тон, що змінює частоту f0 -> f1, з шумом і затуханням."""
    f1 = f0 if f1 is None else f1
    n = int(RATE * dur)
    out = [0] * int(RATE * delay)
    ph = 0.0
    for i in range(n):
        t = i / n
        ph += 2 * math.pi * (f0 + (f1 - f0) * t) / RATE
        v = math.sin(ph) if wave == "sine" else (1.0 if math.sin(ph) > 0 else -1.0)
        v = v * (1 - noise) + random.uniform(-1, 1) * noise
        out.append(int(max(-1.0, min(1.0, v * math.exp(-decay * t) * vol)) * 32767))
    return out

def _mix(*parts):
    n = max(len(q) for q in parts)
    out = [0] * n
    for q in parts:
        for i, v in enumerate(q):
            out[i] += v
    return [max(-32767, min(32767, v)) for v in out]

def _snd(samples):
    buf = array.array("h")
    for v in samples:
        buf.append(v)
        if CH == 2:
            buf.append(v)
    return pygame.mixer.Sound(buffer=buf.tobytes())

try:
    _mi = pygame.mixer.get_init()
    if _mi and _mi[1] == -16:
        RATE, CH = _mi[0], _mi[2]
        pygame.mixer.set_num_channels(24)
        snds = {
            "shoot_auto":    _snd(_mix(_tone(.10, 420, 110, noise=.55, vol=.5, decay=6), _tone(.10, 160, 60, vol=.35, decay=7))),
            "shoot_pistol":  _snd(_mix(_tone(.12, 520, 140, noise=.5, vol=.55, decay=6), _tone(.10, 200, 70, vol=.3, decay=7))),
            "shoot_heavy":   _snd(_mix(_tone(.28, 300, 50, noise=.45, vol=.75, decay=4.5), _tone(.2, 110, 40, vol=.5, decay=5))),
            "shoot_shotgun": _snd(_mix(_tone(.35, 250, 45, noise=.75, vol=.8, decay=4), _tone(.25, 90, 35, vol=.5, decay=5))),
            "shoot_sniper":  _snd(_mix(_tone(.5, 700, 60, noise=.4, vol=.85, decay=3.5), _tone(.4, 90, 30, vol=.6, decay=4))),
            "hit":           _snd(_tone(.07, 900, 500, wave="square", vol=.22, decay=6)),
            "hurt":          _snd(_tone(.18, 220, 70, wave="square", vol=.3, decay=5)),
            "reload":        _snd(_mix(_tone(.05, 1800, 1200, noise=.7, vol=.4, decay=8),
                                       _tone(.07, 900, 600, noise=.6, vol=.4, decay=8, delay=.3))),
            "reload_done":   _snd(_mix(_tone(.06, 700, 500, noise=.5, vol=.45, decay=7), _tone(.12, 1200, 1200, vol=.2, decay=8, delay=.05))),
            "pickup":        _snd(_tone(.15, 500, 900, vol=.3, decay=3)),
            "heal":          _snd(_tone(.3, 400, 1000, vol=.35, decay=2.5)),
            "click":         _snd(_tone(.04, 1200, 900, vol=.3, decay=8)),
            "round_win":     _snd(_mix(_tone(.12, 523, 523, vol=.3, decay=3), _tone(.2, 784, 784, vol=.3, decay=3, delay=.12))),
            "round_lose":    _snd(_mix(_tone(.12, 330, 330, vol=.3, decay=3), _tone(.25, 220, 220, vol=.3, decay=3, delay=.12))),
            "win":           _snd(_mix(_tone(.14, 523, 523, vol=.3, decay=3), _tone(.14, 659, 659, vol=.3, decay=3, delay=.14),
                                       _tone(.35, 784, 784, vol=.3, decay=3, delay=.28))),
            "lose":          _snd(_mix(_tone(.16, 392, 392, vol=.3, decay=3), _tone(.16, 330, 330, vol=.3, decay=3, delay=.16),
                                       _tone(.4, 262, 262, vol=.3, decay=3, delay=.32))),
            "horde":         _snd(_mix(_tone(.8, 90, 35, vol=.8, decay=2.5), _tone(.8, 300, 60, noise=.5, vol=.5, decay=3))),
            "rocket":        _snd(_mix(_tone(.7, 200, 520, noise=.6, vol=.5, decay=1.6), _tone(.6, 90, 160, vol=.3, decay=2))),
            "boom":          _snd(_mix(_tone(.6, 160, 30, noise=.85, vol=.9, decay=3.5), _tone(.5, 70, 25, vol=.7, decay=4))),
            "parry":         _snd(_mix(_tone(.25, 1300, 2300, vol=.4, decay=4), _tone(.12, 900, 900, wave="square", vol=.15, decay=8))),
            "boss_hit":      _snd(_mix(_tone(.5, 120, 40, noise=.5, vol=.9, decay=3), _tone(.3, 700, 300, vol=.3, decay=5))),
        }
        SOUND_OK = True
except Exception:
    SOUND_OK = False

def play_sfx(name, vol=1.0):
    if not SOUND_OK or volume <= 0 or name not in snds:
        return
    ch = snds[name].play()
    if ch:
        ch.set_volume(min(1.0, vol * volume))
        if recording:                            # запам'ятовуємо звук, щоб потім додати його у відео
            rec_events.append((time.time() - rec_start, name, min(1.0, vol * volume)))

def dist_vol(d):
    """Чим далі джерело звуку від гравця, тим тихіше."""
    return max(0.1, 1 - d / 1600)

# ---------------- Зброя (значення наближені до Rivals) ----------------
WEAPONS = {
    "Assault Rifle": dict(dmg=13, cd=0.10, pellets=1, spread=2.0, speed=850, range=2000, price=0),
    "Handgun":       dict(dmg=12, cd=0.20, pellets=1, spread=1.0, speed=850, range=2000, price=0),
    "Uzi":           dict(dmg=8,  cd=0.07, pellets=1, spread=4.0, speed=850, range=1500, price=40),
    "Revolver":      dict(dmg=30, cd=0.40, pellets=1, spread=0.5, speed=900, range=2000, price=50),
    "Shorty":        dict(dmg=6,  cd=0.60, pellets=8, spread=9.0, speed=800, range=240,  price=40),
    "Burst Rifle":   dict(dmg=21, cd=0.33, pellets=1, spread=1.0, speed=900, range=2000, price=60),
    "Shotgun":       dict(dmg=9,  cd=0.90, pellets=9, spread=8.0, speed=800, range=320,  price=70),
    "Sniper":        dict(dmg=50, cd=1.50, pellets=1, spread=0.0, speed=1600, range=3000, price=100),
}
# Магазин (скільки патронів) і час перезарядки в секундах для кожної зброї
MAGS = {
    "Assault Rifle": (30, 1.6), "Handgun": (12, 1.0), "Uzi": (32, 1.5), "Revolver": (6, 1.8),
    "Shorty": (4, 1.6), "Burst Rifle": (18, 1.6), "Shotgun": (6, 2.0), "Sniper": (4, 2.0),
}
for _n, (_m, _r) in MAGS.items():
    WEAPONS[_n]["mag"] = _m
    WEAPONS[_n]["reload"] = _r
GUN_SND = {"Assault Rifle": "shoot_auto", "Handgun": "shoot_pistol", "Uzi": "shoot_auto", "Revolver": "shoot_heavy",
           "Shorty": "shoot_shotgun", "Burst Rifle": "shoot_auto", "Shotgun": "shoot_shotgun", "Sniper": "shoot_sniper"}
for _n, _s in GUN_SND.items():
    WEAPONS[_n]["snd"] = _s

# Наскільки повільніше стріляє гравець (1.0 = без змін, більше = повільніше). Бот стріляє так само.
PLAYER_SLOWDOWN = 1.8

# ---------------- Режими гри (вибираються в меню паузи) ----------------
# ai — бот ходить і стріляє; boss — режим «Six Seven»; open — карта без стін;
# speed — швидкість бота; aim_err — похибка прицілу (градуси); fight — з якої відстані стріляє;
# sense — з якої відстані бот знає, де гравець (далі — він не знає й блукає картою);
# bot_cd — множник перерви між пострілами (більше = рідше); bot_dmg — множник шкоди;
# mag / reload — магазин бота і час його перезарядки
MODES = {
    "tutorial": dict(name="Навчання", desc="мішень не стріляє", kills=3, ai=False, boss=False, open=False,
                     speed=0, aim_err=0, fight=0, sense=0, bot_cd=1.8, bot_dmg=0.0, mag=30, reload=1.6),
    "easy":     dict(name="Легкий", desc="повільний і неточний бот", kills=5, ai=True, boss=False, open=False,
                     speed=140, aim_err=12, fight=450, sense=600, bot_cd=2.6, bot_dmg=0.7, mag=15, reload=2.2),
    "medium":   dict(name="Середній", desc="звичайний бот", kills=5, ai=True, boss=False, open=False,
                     speed=190, aim_err=6, fight=550, sense=800, bot_cd=1.8, bot_dmg=1.0, mag=30, reload=1.6),
    "hard":     dict(name="Тяжкий", desc="швидкий, точний і уважний бот", kills=5, ai=True, boss=False, open=False,
                     speed=235, aim_err=3, fight=650, sense=1000, bot_cd=1.4, bot_dmg=1.1, mag=30, reload=1.2),
    "six7":     dict(name="Six Seven", desc="орда 6-7, потім мегабос; без стін", kills=0, ai=False, boss=True, open=True,
                     speed=0, aim_err=0, fight=0, sense=0, bot_cd=1.8, bot_dmg=0.0, mag=30, reload=1.6),
}
MODE_ORDER = ["tutorial", "easy", "medium", "hard", "six7"]
MINION_SPEED = 175        # швидкість маленьких 6-7
MINION_HP = 20
MINION_DMG = 6            # шкода за дотик (раз на 0.5 с від кожного)

# ---------------- Аптечки ----------------
MEDKIT_HEAL = 50          # скільки HP лікує одна аптечка
MEDKIT_MAX = 3            # скільки аптечок можна носити
MEDKIT_SPOTS = [(1600, 500), (1600, 1500), (500, 1000), (2700, 1000)]   # де лежать на карті
CLOSED_SPOTS = list(MEDKIT_SPOTS)

# ---------------- Магазин ----------------
SHOP = [
    ("damage", "Більше шкоди (+50%)", 150, "up"),
    ("rate",   "Швидша стрільба",      120, "up"),
    ("speed",  "Швидкі ноги",          80,  "up"),
    ("color",  "Золотий скін",         60,  "up"),
] + [(n, n, WEAPONS[n]["price"], "gun") for n in ("Uzi", "Revolver", "Shorty", "Burst Rifle", "Shotgun", "Sniper")]
SHOP_KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
             pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0]

# ---------------- Карта: стіни (ліва половина + дзеркальна права) ----------------
T = 40
walls = []   # заповнюється в build_map()
_left = [
    (800, 40, 40, 700), (800, 1060, 40, 900),                   # стіна кімнати зі входом посередині
    (1150, 300, 300, 40), (1150, 300, 40, 300),                 # укриття зверху
    (1150, 1400, 300, 40), (1150, 1100, 40, 340),               # укриття знизу
    (400, 500, 200, 40), (400, 1460, 200, 40),
    (400, 700, 40, 200), (400, 1100, 40, 200),
    (1500, 850, 200, 300),                                      # блок у центрі
    (1500, 200, 200, 40), (1500, 1760, 200, 40),
]

R = 18  # радіус бійця

def hits_wall(p):
    for w in walls:
        cx = max(w.left, min(p.x, w.right))
        cy = max(w.top, min(p.y, w.bottom))
        if (p.x - cx) ** 2 + (p.y - cy) ** 2 < R * R:
            return True
    return False

def move(f, delta):
    """Рух зі стінами: окремо по X та по Y, тому вздовж стіни можна ковзати."""
    for axis in (0, 1):
        old = f.pos[axis]
        f.pos[axis] += delta[axis]
        if hits_wall(f.pos):
            f.pos[axis] = old
    f.pos.x = max(R, min(WW - R, f.pos.x))
    f.pos.y = max(R, min(WH - R, f.pos.y))

def segment_hits_wall(a, b):
    p0 = (int(a.x), int(a.y)); p1 = (int(b.x), int(b.y))
    for w in walls:
        if w.clipline(p0, p1):
            return True
    return False

# ---------------- Пошук шляху для бота ----------------
CELL = 40
COLS, ROWS = WW // CELL, WH // CELL

def _build_blocked():
    grid = [[False] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            cell = pygame.Rect(c * CELL, r * CELL, CELL, CELL).inflate(48, 48)
            grid[r][c] = cell.collidelist(walls) != -1
    return grid
blocked = []
map_open = False

def build_map(open_map):
    """Звичайна карта зі стінами або дуже велика відкрита карта без стін (режим 6-7)."""
    global WW, WH, blocked, COLS, ROWS, MEDKIT_SPOTS, SPAWN_P, SPAWN_B, map_open, dist_field
    map_open = open_map
    dist_field = None
    walls.clear()
    if open_map:
        WW, WH = 9000, 6000
        cx, cy = WW / 2, WH / 2
        SPAWN_P, SPAWN_B = (cx - 350, cy), (cx + 350, cy)
        MEDKIT_SPOTS = [(cx - 900, cy), (cx + 900, cy), (cx, cy - 700), (cx, cy + 700),
                        (cx - 500, cy + 400), (cx + 500, cy - 400)]
        COLS, ROWS = WW // CELL, WH // CELL
        blocked = []
        return
    WW, WH = 3200, 2000
    walls.extend([
        pygame.Rect(0, 0, WW, T), pygame.Rect(0, WH - T, WW, T),    # верх, низ
        pygame.Rect(0, 0, T, WH), pygame.Rect(WW - T, 0, T, WH),    # ліво, право
    ])
    for x, y, w, h in _left:
        r = pygame.Rect(x, y, w, h)
        if r not in walls:
            walls.append(r)
        m = pygame.Rect(WW - (x + w), y, w, h)
        if m not in walls:
            walls.append(m)
    COLS, ROWS = WW // CELL, WH // CELL
    blocked = _build_blocked()
    SPAWN_P, SPAWN_B = (300, WH / 2), (WW - 300, WH / 2)
    MEDKIT_SPOTS = list(CLOSED_SPOTS)

build_map(False)
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))

def build_dist(target):
    tc = min(COLS - 1, max(0, int(target.x // CELL)))
    tr = min(ROWS - 1, max(0, int(target.y // CELL)))
    dist = [[-1] * COLS for _ in range(ROWS)]
    dist[tr][tc] = 0
    q = deque([(tc, tr)])
    while q:
        c, r = q.popleft()
        d = dist[r][c] + 1
        for dc, dr in DIRS:
            nc, nr = c + dc, r + dr
            if 0 <= nc < COLS and 0 <= nr < ROWS and dist[nr][nc] < 0 and not blocked[nr][nc]:
                dist[nr][nc] = d
                q.append((nc, nr))
    return dist

def path_target(pos, dist):
    """Точка за кілька клітинок попереду на шляху до гравця."""
    c = min(COLS - 1, max(0, int(pos.x // CELL)))
    r = min(ROWS - 1, max(0, int(pos.y // CELL)))
    moved = False
    for _ in range(3):
        best, bd = None, (dist[r][c] if dist[r][c] >= 0 else 10 ** 9)
        for dc, dr in DIRS:
            nc, nr = c + dc, r + dr
            if 0 <= nc < COLS and 0 <= nr < ROWS and 0 <= dist[nr][nc] < bd:
                best, bd = (nc, nr), dist[nr][nc]
        if best is None:
            break
        c, r = best
        moved = True
    return pygame.Vector2(c * CELL + CELL / 2, r * CELL + CELL / 2) if moved else None

# ---------------- «Туман війни»: зона видимості від гравця ----------------
fog = pygame.Surface((W, H), pygame.SRCALPHA)

def visibility_polygon(center, cam):
    box = pygame.Rect(int(cam.x) - 150, int(cam.y) - 150, W + 300, H + 300)
    corners_box = [(box.left, box.top), (box.right, box.top), (box.right, box.bottom), (box.left, box.top + box.height)]
    segs, corners = [], list(corners_box)
    for i in range(4):
        a, b = corners_box[i], corners_box[(i + 1) % 4]
        segs.append((a[0], a[1], b[0] - a[0], b[1] - a[1]))
    for w in walls:
        if not w.colliderect(box):
            continue
        c4 = [(w.left, w.top), (w.right, w.top), (w.right, w.bottom), (w.left, w.bottom)]
        for i in range(4):
            a, b = c4[i], c4[(i + 1) % 4]
            segs.append((a[0], a[1], b[0] - a[0], b[1] - a[1]))
            if box.collidepoint(a):
                corners.append(a)
    px, py = center.x, center.y
    angles = []
    for cx, cy in corners:
        a = math.atan2(cy - py, cx - px)
        angles += (a - 0.0002, a, a + 0.0002)
    angles.sort()
    pts = []
    for a in angles:
        dx, dy = math.cos(a), math.sin(a)
        best = 1e9
        for x1, y1, sx, sy in segs:
            den = dx * sy - dy * sx
            if den == 0:
                continue
            t = ((x1 - px) * sy - (y1 - py) * sx) / den
            if t <= 0 or t >= best:
                continue
            u = ((x1 - px) * dy - (y1 - py) * dx) / den
            if 0 <= u <= 1:
                best = t
        pts.append((px + dx * best - cam.x, py + dy * best - cam.y))
    return pts

def draw_fog(cam):
    fog.fill((4, 5, 9, 255))
    pts = visibility_polygon(player.pos, cam)
    if len(pts) >= 3:
        pygame.draw.polygon(fog, (0, 0, 0, 0), pts)
    screen.blit(fog, (0, 0))

# ---------------- Бійці та кулі ----------------
class Fighter:
    def __init__(self, x, y, color):
        self.pos = pygame.Vector2(x, y)
        self.color = color
        self.hp = 100
        self.cd = 0.0
        self.kills = 0
        self.spawn = (x, y)

    def respawn(self):
        self.pos = pygame.Vector2(self.spawn)
        self.hp = 100
        self.cd = 0.0

    def draw(self, aim, cam, label=None):
        p = self.pos - cam
        pygame.draw.circle(screen, self.color, p, R)
        if label:
            lt = tag_font.render(label, True, (255, 255, 255))
            screen.blit(lt, lt.get_rect(center=(p.x, p.y)))
        pygame.draw.line(screen, (240, 240, 240), p, p + aim * 28, 6)
        pygame.draw.rect(screen, (60, 60, 60), (p.x - 25, p.y - 32, 50, 6))
        pygame.draw.rect(screen, (60, 220, 90), (p.x - 25, p.y - 32, 50 * max(0, self.hp) / 100, 6))

class Bullet:
    def __init__(self, pos, direction, owner, dmg, speed, rng, rad=0):
        self.rad = rad        # додатковий радіус (величезні кулі мегабоса)
        self.pos = pygame.Vector2(pos)
        self.vel = direction * speed
        self.owner = owner
        self.dmg = dmg
        self.left = rng       # скільки пікселів ще може пролетіти

player = Fighter(300, WH / 2, (70, 140, 255))
bot = Fighter(WW - 300, WH / 2, (255, 80, 80))
bullets = []
winner = None
state = "menu"        # menu -> play -> shop
round_msg = None
round_timer = 0.0
win_timer = 0.0
coins = 0
owned = set()                                # куплені покращення
owned_guns = ["Assault Rifle", "Handgun"]    # доступна зброя
cur = 0                                      # індекс обраної зброї
paused = False                         # відкрите меню паузи
medkits = 1                                  # аптечки гравця (F — використати)
bot_medkits = 1
pickups = []                                 # аптечки, що лежать на карті
dist_field = None
path_timer = 0.0
bot_timer = 0.0
strafe = 1
ammo = {n: w["mag"] for n, w in WEAPONS.items()}   # патрони в магазині кожної зброї
reload_t = 0.0                                      # скільки секунд лишилось до кінця перезарядки

# ---- режими, орда 6-7
mode = "medium"
bp = MODES[mode]
boss_hit = False                # у режимі 6-7: чи вже влучили в бота
minions = []                    # маленькі 6-7
minion_kills = 0
wave_t = 8.0
hurt_t = 0.0                    # щоб звук «болю» не лунав щокадру
bot_ammo = 30
bot_reload_t = 0.0
bot_aware = False               # чи знає бот, де гравець
alert_t = 0.0                   # скільки ще секунд бот насторожі після влучання в нього
wander_goal = None              # куди бот іде, поки не знає, де гравець
wander_field = None
wander_wait = 0.0
wander_t = 0.0
bot_face = pygame.Vector2(-1, 0)   # куди дивиться бот, коли не знає, де гравець
vol_drag = False                # повзунок гучності затиснуто мишею

def set_volume(v):
    global volume
    volume = max(0.0, min(1.0, v))

def pause_layout():
    panel = pygame.Rect(0, 0, 720, 640)
    panel.center = (W // 2, H // 2)
    return dict(
        panel=panel,
        slider=pygame.Rect(panel.x + 80, panel.y + 150, panel.w - 160, 14),
        modes=[(k, pygame.Rect(panel.x + 80, panel.y + 235 + i * 54, panel.w - 160, 46)) for i, k in enumerate(MODE_ORDER)],
        resume=pygame.Rect(panel.x + 80, panel.bottom - 80, 270, 52),
        quit=pygame.Rect(panel.right - 80 - 270, panel.bottom - 80, 270, 52),
    )

def set_mode(key):
    global mode, state, paused
    mode = key
    state = "play"
    paused = False
    restart()
    play_sfx("click")

def handle_pause_event(e):
    global paused, vol_drag
    L = pause_layout()
    if e.type == pygame.KEYDOWN:
        if e.key == pygame.K_ESCAPE:
            paused = False
        elif e.key == pygame.K_LEFT:
            set_volume(volume - 0.05); play_sfx("click")
        elif e.key == pygame.K_RIGHT:
            set_volume(volume + 0.05); play_sfx("click")
    elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
        if L["slider"].inflate(0, 30).collidepoint(e.pos):
            vol_drag = True
            set_volume((e.pos[0] - L["slider"].x) / L["slider"].w)
        elif L["resume"].collidepoint(e.pos):
            paused = False
            play_sfx("click")
        elif L["quit"].collidepoint(e.pos):
            pygame.quit(); sys.exit()           # кнопка «Вийти з гри»
        else:
            for key, rect in L["modes"]:
                if rect.collidepoint(e.pos):
                    set_mode(key)
                    break
    elif e.type == pygame.MOUSEMOTION and vol_drag:
        set_volume((e.pos[0] - L["slider"].x) / L["slider"].w)
    elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and vol_drag:
        vol_drag = False
        play_sfx("click")                        # звук для прикладу нової гучності

def spawn_minions(n):
    for _ in range(n):
        ang = random.uniform(0, 2 * math.pi)
        rad = random.uniform(220, 420)
        x = max(R, min(WW - R, bot.pos.x + math.cos(ang) * rad))
        y = max(R, min(WH - R, bot.pos.y + math.sin(ang) * rad))
        m = Fighter(x, y, (170, 70, 230))
        m.hp = MINION_HP
        m.cd = random.uniform(0, 0.5)
        minions.append(m)

def end_match(player_won):
    global winner, win_timer, rec_prompt
    if winner:
        return
    winner = "ТИ ПЕРЕМІГ!" if player_won else "ТИ ПРОГРАВ!"
    win_timer = 2.5
    rec_prompt = recording                      # запис ще йде — спитаємо, чи завершити його
    play_sfx("win" if player_won else "lose")

# ---------------- Мегабос Six Seven ----------------
HORDE_FIRST = 12          # скільки маленьких 6-7 з'являється після першого влучання
HORDE_WAVE = 6            # розмір наступних хвиль
HORDE_EXTRA_WAVES = 2     # скільки ще хвиль приходить (наступна — через 8 с або одразу, коли всіх знищено)
BOSS_R = 90               # радіус мегабоса (звичайний боєць має 18)
BOSS_HEARTS = 3           # скільки сердець у мегабоса
BOSS_SPEED = 55           # він повільний
BOSS_SHOT_CD = 1.8        # перерва між його пострілами, с (з кожним втраченим серцем стає коротшою)
BOSS_BULLET_DMG = 9999     # одне влучання кулі мегабоса вбиває миттєво — її треба оминати
BOSS_BULLET_SPEED = 300   # куля величезна й трохи швидша, ніж раніше (було 240)
BOSS_BULLET_RAD = 28
ROCKET_CD = 5.0           # скільки секунд після зникнення ракети він пускає наступну
ROCKET_SPEED = 300
ROCKET_TURN = 1.7         # наскільки різко ракета повертає за гравцем (радіан/с)
ROCKET_DMG = 40           # шкода, якщо ракета влучила в гравця
ROCKET_LIFE = 8.0         # скільки секунд ракета літає, перш ніж вибухнути сама
PARRY_RANGE = 190         # з якої відстані F відбиває ракету (видно по кільцю навколо гравця)
PARRY_BACK_SPEED = 750    # швидкість відбитої ракети
BOSS_REWARD = 150         # монети за перемогу над мегабосом

boss_font = pygame.font.SysFont("arial", 72, bold=True)
boss_phase = 0            # 0 — чекає першого влучання, 1 — орда, 2 — мегабос
boss_r = R                # поточний радіус «6-7» (стає великим у фазі 2)
boss_hearts = BOSS_HEARTS
waves_left = HORDE_EXTRA_WAVES
boss_shot_t = 0.0
rocket_t = 0.0
boss_stun_t = 0.0         # після влучання ракети бос приголомшений і не стріляє
boss_strafe, boss_strafe_t = 1, 0.0
banner_t = 0.0
parry_lock_t = 0.0        # після невдалого (зарано) F кнопка заблокована на мить
parry_flash_t = 0.0
rockets = []

class Rocket:
    def __init__(self, pos, direction):
        self.pos = pygame.Vector2(pos)
        self.dir = pygame.Vector2(direction).normalize()
        self.life = ROCKET_LIFE
        self.reflected = False       # відбита ракета летить назад у боса

def start_megaboss():
    global boss_phase, boss_r, boss_hearts, boss_shot_t, rocket_t, boss_stun_t, banner_t, round_msg, pickups
    boss_phase, boss_r, boss_hearts = 2, BOSS_R, BOSS_HEARTS
    off = bot.pos - player.pos                                  # мегабос з'являється неподалік від гравця
    off = off.normalize() if off.length() > 0 else pygame.Vector2(1, 0)
    bot.pos = player.pos + off * 480
    bot.pos.x = max(BOSS_R, min(WW - BOSS_R, bot.pos.x))
    bot.pos.y = max(BOSS_R, min(WH - BOSS_R, bot.pos.y))
    boss_shot_t, rocket_t, boss_stun_t = 2.5, 4.0, 0.0
    bullets.clear(); rockets.clear()
    round_msg, banner_t = "МЕГАБОС Six Seven!", 3.0
    pickups = [pygame.Vector2(p) for p in MEDKIT_SPOTS]        # знову лежать аптечки
    play_sfx("horde")

def boss_take_rocket():
    """Відбита ракета влучила в мегабоса: він втрачає серце."""
    global boss_hearts, boss_stun_t, coins
    boss_hearts -= 1
    boss_stun_t = 1.5
    play_sfx("boss_hit")
    if boss_hearts <= 0:
        coins += BOSS_REWARD
        rockets.clear(); bullets.clear()
        end_match(True)

def try_parry():
    """F, коли поруч ракета: відбиває її, якщо вона вже в кільці; якщо зарано — схибив.
    Повертає True, якщо F «використано» на ракету (тоді аптечка не спрацьовує)."""
    global parry_lock_t, parry_flash_t
    near = [rk for rk in rockets if not rk.reflected and rk.pos.distance_to(player.pos) < 420]
    if not near:
        return False
    if parry_lock_t > 0:
        return True
    inside = [rk for rk in near if rk.pos.distance_to(player.pos) <= PARRY_RANGE]
    if inside:
        for rk in inside:
            rk.reflected = True
        parry_flash_t = 0.35
        play_sfx("parry")
    else:
        parry_lock_t = 0.6
        play_sfx("click")
    return True

def update_megaboss(dt):
    global boss_shot_t, rocket_t, boss_stun_t, boss_strafe, boss_strafe_t
    lost = BOSS_HEARTS - boss_hearts
    boss_shot_t -= dt
    boss_stun_t -= dt
    rocket_t -= dt
    to = player.pos - bot.pos
    d = to.length()
    aim = to.normalize() if d > 0 else pygame.Vector2(-1, 0)
    if d < boss_r + R:                           # тіло боса не пускає гравця всередину
        player.pos = bot.pos + aim * (boss_r + R)
    if rockets:
        rocket_t = ROCKET_CD * (1 - 0.12 * lost)
    if boss_stun_t > 0:
        return
    boss_strafe_t -= dt
    if boss_strafe_t <= 0:
        boss_strafe = random.choice((-1, 1))
        boss_strafe_t = random.uniform(2.0, 4.0)
    push = 1 if d > 520 else (-1 if d < 360 else 0)       # тримається так, щоб його було видно на екрані
    v = aim * push + pygame.Vector2(-aim.y, aim.x) * boss_strafe * 0.6
    if v.length() > 0:
        move(bot, v.normalize() * BOSS_SPEED * dt)
    if boss_shot_t <= 0:                         # величезна повільна куля
        bullets.append(Bullet(bot.pos + aim * (boss_r + 10), aim, bot, BOSS_BULLET_DMG,
                              BOSS_BULLET_SPEED, 3000, rad=BOSS_BULLET_RAD))
        boss_shot_t = BOSS_SHOT_CD * (1 - 0.15 * lost)
        play_sfx("shoot_heavy", dist_vol(d))
    if rocket_t <= 0 and not rockets:            # самонавідна ракета
        rockets.append(Rocket(bot.pos + aim * (boss_r + 12), aim))
        play_sfx("rocket", dist_vol(d))

def update_rockets(dt):
    for rk in rockets[:]:
        rk.life -= dt
        if rk.reflected:
            to = bot.pos - rk.pos
            if to.length() <= boss_r:
                rockets.remove(rk)
                boss_take_rocket()
                continue
            rk.pos += to.normalize() * PARRY_BACK_SPEED * dt
            continue
        to = player.pos - rk.pos
        desired = to.normalize() if to.length() > 0 else rk.dir
        ang = (rk.dir.angle_to(desired) + 180) % 360 - 180
        lim = math.degrees(ROCKET_TURN * dt)
        rk.dir = rk.dir.rotate(max(-lim, min(lim, ang)))
        rk.pos += rk.dir * ROCKET_SPEED * dt
        if rk.pos.distance_to(player.pos) < R + 12:
            rockets.remove(rk)
            player.hp -= ROCKET_DMG
            play_sfx("boom")
            if player.hp <= 0:
                end_match(False)
        elif rk.life <= 0:
            rockets.remove(rk)
            play_sfx("boom", 0.4)

def draw_heart(cx, cy, size, full=True):
    col = (255, 70, 90) if full else (75, 65, 78)
    pygame.draw.circle(screen, col, (int(cx - size * 0.25), int(cy - size * 0.1)), int(size * 0.28))
    pygame.draw.circle(screen, col, (int(cx + size * 0.25), int(cy - size * 0.1)), int(size * 0.28))
    pygame.draw.polygon(screen, col, [(cx - size * 0.51, cy - size * 0.02), (cx + size * 0.51, cy - size * 0.02), (cx, cy + size * 0.5)])

def draw_megaboss(cam, aim):
    p = bot.pos - cam
    blink = boss_stun_t > 0 and int(time.time() * 10) % 2 == 0
    pygame.draw.line(screen, (50, 52, 64), p, p + aim * (boss_r + 60), 26)            # пістолет
    pygame.draw.line(screen, (225, 228, 235), p, p + aim * (boss_r + 60), 10)
    pygame.draw.circle(screen, (255, 160, 170) if blink else (190, 35, 60), p, boss_r)
    pygame.draw.circle(screen, (255, 255, 255), p, boss_r, 5)
    lt = boss_font.render("6-7", True, (255, 255, 255))
    screen.blit(lt, lt.get_rect(center=(p.x, p.y)))
    for i in range(BOSS_HEARTS):
        draw_heart(p.x + (i - 1) * 46, p.y - boss_r - 34, 38, i < boss_hearts)

def draw_rockets(cam):
    near = [rk for rk in rockets if not rk.reflected and rk.pos.distance_to(player.pos) < 420]
    if near:                                                       # кільце, в якому F відбиває ракету
        inside = any(rk.pos.distance_to(player.pos) <= PARRY_RANGE for rk in near)
        col = (90, 255, 130) if inside and parry_lock_t <= 0 else (255, 200, 80)
        pygame.draw.circle(screen, col, CENTER, PARRY_RANGE, 3)
        if inside and parry_lock_t <= 0:
            ft = boss_font.render("F!", True, (90, 255, 130))
            screen.blit(ft, ft.get_rect(center=(CENTER.x, CENTER.y - 70)))
    if parry_flash_t > 0:
        r = int(PARRY_RANGE * (1 - parry_flash_t / 0.35)) + 20
        pygame.draw.circle(screen, (90, 240, 230), CENTER, r, 6)
    for rk in rockets:
        q = rk.pos - cam
        d = (bot.pos - rk.pos) if rk.reflected else rk.dir
        d = d.normalize() if d.length() > 0 else pygame.Vector2(1, 0)
        pygame.draw.line(screen, (255, 220, 120), q - d * 30, q, 9)
        pygame.draw.circle(screen, (80, 240, 220) if rk.reflected else (255, 130, 40), q, 12)
        pygame.draw.circle(screen, (255, 255, 255), q, 12, 2)

# ---- запис відео
REC_FPS = 30
REC_RECT = pygame.Rect(W - 170, 10, 160, 40)        # кнопка «Запис»
recording = False
rec_writer = None
rec_path = None
rec_start = 0.0
rec_written = 0
rec_prompt = False                                  # відкрите вікно «Завершити запис?»
rec_msg = ""
rec_msg_t = 0.0
_cv2 = _np = None
rec_events = []                                     # (час від початку запису, звук, гучність)

def start_reload():
    global reload_t
    name = owned_guns[cur]
    if reload_t <= 0 and ammo[name] < WEAPONS[name]["mag"]:
        reload_t = WEAPONS[name]["reload"]
        play_sfx("reload")

def show_rec_msg(text):
    global rec_msg, rec_msg_t
    rec_msg, rec_msg_t = text, 5.0

def start_recording():
    global recording, rec_writer, rec_path, rec_start, rec_written, _cv2, _np
    try:
        import cv2, numpy
        _cv2, _np = cv2, numpy
    except ImportError:
        show_rec_msg("Для запису: pip install opencv-python numpy")
        return
    fd, path = tempfile.mkstemp(suffix=".mp4")
    os.close(fd)
    writer = _cv2.VideoWriter(path, _cv2.VideoWriter_fourcc(*"mp4v"), REC_FPS, (W, H))
    if not writer.isOpened():
        show_rec_msg("Не вдалося почати запис")
        return
    rec_writer, rec_path = writer, path
    rec_start, rec_written = time.time(), 0
    rec_events.clear()
    recording = True

def capture_frame():
    """Записує поточний кадр екрана (кадри дублюються, щоб відео йшло в реальному часі)."""
    global rec_written
    due = int((time.time() - rec_start) * REC_FPS) + 1 - rec_written
    if due <= 0:
        return
    due = min(due, 3)
    frame = _np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
    frame = _cv2.cvtColor(frame, _cv2.COLOR_RGB2BGR)
    for _ in range(due):
        rec_writer.write(frame)
    rec_written += due

def ask_save_path():
    """Вікно «Зберегти як» (провідник). На час діалогу гра виходить з повного екрана."""
    global screen
    name = time.strftime("rivals_%Y%m%d_%H%M%S.mp4")
    dest = None
    try:
        pygame.event.pump()
        screen = pygame.display.set_mode((W, H), pygame.SCALED)
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        dest = filedialog.asksaveasfilename(parent=root, title="Зберегти запис сутички",
                                            defaultextension=".mp4", initialfile=name,
                                            filetypes=[("MP4 відео", "*.mp4")])
        root.destroy()
    except Exception:
        dest = os.path.abspath(name)          # якщо діалог недоступний — зберігаємо поруч із грою
    try:
        screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.SCALED)
    except pygame.error:
        screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
    pygame.event.clear()
    return dest

def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

def add_audio(video_path):
    """Зводить усі звуки запису в одну доріжку й додає її до відео. Повертає (шлях, примітка)."""
    exe = find_ffmpeg()
    if not exe:
        return video_path, " (без звуку: pip install imageio-ffmpeg)"
    wav_path = video_path + ".wav"
    out_path = video_path + ".sound.mp4"
    try:
        import wave
        total = max(1.0, rec_written / REC_FPS)
        n = int((total + 1) * RATE)
        mix = _np.zeros(n, dtype=_np.float32)
        cache = {}
        for t, name, vol in rec_events:
            if name not in snds:
                continue
            if name not in cache:
                a = _np.frombuffer(snds[name].get_raw(), dtype=_np.int16).astype(_np.float32)
                cache[name] = a[::2] if CH == 2 else a
            a = cache[name]
            i = int(t * RATE)
            if 0 <= i < n:
                seg = a[: n - i] * vol
                mix[i:i + len(seg)] += seg
        mix = _np.clip(mix, -32767, 32767).astype(_np.int16)
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(RATE)
            wf.writeframes(mix.tobytes())
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        r = subprocess.run([exe, "-y", "-i", video_path, "-i", wav_path, "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "128k", "-shortest", out_path],
                           capture_output=True, timeout=180, creationflags=flags)
        if r.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            os.remove(video_path)
            return out_path, ""
        if os.path.exists(out_path):
            os.remove(out_path)
        return video_path, " (без звуку: не вдалося змішати)"
    except Exception:
        return video_path, " (без звуку: помилка)"
    finally:
        try:
            os.remove(wav_path)
        except OSError:
            pass

def stop_recording_and_save():
    global recording, rec_writer, rec_path
    recording = False
    if rec_writer is not None:
        rec_writer.release()
        rec_writer = None
    path, rec_path = rec_path, None
    if not path or not os.path.exists(path):
        return
    path, audio_note = add_audio(path)           # додаємо звуки гри до відео
    dest = ask_save_path()
    if dest:
        try:
            shutil.move(path, dest)
            show_rec_msg("Запис збережено: " + os.path.basename(dest) + audio_note)
            return
        except OSError:
            show_rec_msg("Не вдалося зберегти запис")
    else:
        show_rec_msg("Запис не збережено")
    try:
        os.remove(path)
    except OSError:
        pass

def toggle_recording():
    if recording:
        stop_recording_and_save()
    else:
        start_recording()

def draw_rec_button():
    hover = REC_RECT.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(screen, (30, 34, 50) if hover else (14, 16, 24), REC_RECT, border_radius=10)
    pygame.draw.rect(screen, (255, 60, 60) if recording else (150, 150, 160), REC_RECT, 2, border_radius=10)
    cy = REC_RECT.centery
    if recording:
        secs = int(time.time() - rec_start)
        label = f"Запис {secs // 60:02d}:{secs % 60:02d}"
        if int(time.time() * 2) % 2 == 0:
            pygame.draw.circle(screen, (255, 60, 60), (REC_RECT.x + 22, cy), 8)
    else:
        label = "Запис"
        pygame.draw.circle(screen, (255, 60, 60), (REC_RECT.x + 22, cy), 8)
    t = small.render(label, True, (255, 255, 255))
    screen.blit(t, (REC_RECT.x + 40, cy - t.get_height() / 2))
    if rec_msg_t > 0:
        m = small.render(rec_msg, True, (255, 220, 120))
        screen.blit(m, (W - 10 - m.get_width(), REC_RECT.bottom + 8))

def rec_prompt_layout():
    panel = pygame.Rect(0, 0, 640, 290)
    panel.center = (W // 2, H // 2)
    yes = pygame.Rect(panel.x + 40, panel.bottom - 95, 270, 56)
    no = pygame.Rect(panel.right - 40 - 270, panel.bottom - 95, 270, 56)
    return panel, yes, no

def answer_rec_prompt(stop):
    """Так — зупинити запис і відкрити вікно збереження. Ні — запис іде далі."""
    global rec_prompt
    rec_prompt = False
    if stop:
        stop_recording_and_save()
    else:
        show_rec_msg("Запис триває далі")

def draw_rec_prompt():
    if not rec_prompt:
        return
    veil = pygame.Surface((W, H), pygame.SRCALPHA)
    veil.fill((0, 0, 0, 170))
    screen.blit(veil, (0, 0))
    panel, yes, no = rec_prompt_layout()
    pygame.draw.rect(screen, (10, 12, 20), panel, border_radius=18)
    pygame.draw.rect(screen, (255, 60, 60), panel, 4, border_radius=18)
    t = banner_font.render("Завершити запис?", True, (255, 255, 255))
    screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 55)))
    h = small.render("Якщо ні — запис триватиме далі, навіть у магазині", True, (170, 175, 190))
    screen.blit(h, h.get_rect(center=(panel.centerx, panel.y + 105)))
    mpos = pygame.mouse.get_pos()
    for rect, text, col in ((yes, "Так — завершити (Enter)", (255, 110, 110)), (no, "Ні — продовжити (Пробіл)", (130, 220, 150))):
        pygame.draw.rect(screen, (40, 46, 66) if rect.collidepoint(mpos) else (28, 32, 46), rect, border_radius=12)
        pygame.draw.rect(screen, col, rect, 3, border_radius=12)
        tt = small.render(text, True, col)
        screen.blit(tt, tt.get_rect(center=rect.center))

def pick_wander_goal():
    """Випадкова точка карти, до якої бот реально може дійти. Повертає (точка, поле відстаней)."""
    if not blocked:
        return None, None
    for _ in range(40):
        g = pygame.Vector2(random.uniform(100, WW - 100), random.uniform(100, WH - 100))
        if bot.pos.distance_to(g) < 600 or blocked[int(g.y // CELL)][int(g.x // CELL)]:
            continue
        field = build_dist(g)
        if path_target(bot.pos, field) is not None:
            return g, field
    return None, None

def has_los(a, b):
    return not segment_hits_wall(a, b)

def draw_gun_icon(name, x, y):
    """Малює силует зброї в області 150x60 з лівим верхнім кутом (x, y)."""
    c, d = (235, 238, 245), (140, 150, 172)
    def box(dx, dy, w, h, col=c):
        pygame.draw.rect(screen, col, (x + dx, y + dy, w, h), border_radius=2)
    if name == "Assault Rifle":
        box(0, 24, 24, 12); box(24, 18, 70, 16); box(94, 23, 50, 6)
        box(55, 34, 14, 20, d); box(40, 11, 30, 6, d); box(30, 34, 10, 14)
    elif name == "Handgun":
        box(35, 16, 72, 14); box(107, 19, 8, 8, d); box(42, 30, 18, 26); box(62, 32, 14, 3, d)
    elif name == "Uzi":
        box(40, 16, 56, 18); box(96, 22, 26, 6, d); box(55, 34, 12, 24, d); box(72, 34, 12, 16); box(18, 18, 22, 4, d)
    elif name == "Revolver":
        box(60, 16, 70, 8); box(30, 14, 36, 18); box(25, 30, 16, 26)
        pygame.draw.circle(screen, d, (x + 58, y + 25), 12)
    elif name == "Shorty":
        box(55, 16, 62, 6); box(55, 24, 62, 6); box(35, 14, 24, 20); box(25, 32, 14, 22)
    elif name == "Burst Rifle":
        box(0, 24, 24, 12); box(24, 18, 70, 16); box(94, 21, 48, 10)
        for k in range(3):
            box(102 + k * 12, 16, 5, 5, d)
        box(55, 34, 14, 20, d); box(30, 34, 10, 14)
    elif name == "Shotgun":
        box(0, 22, 30, 14); box(30, 18, 26, 16); box(56, 20, 90, 7); box(56, 29, 70, 5, d); box(80, 28, 24, 9, d)
    elif name == "Sniper":
        box(0, 22, 26, 12); box(26, 18, 40, 14); box(66, 24, 82, 5); box(45, 6, 44, 9, d)
        pygame.draw.circle(screen, c, (x + 89, y + 10), 6); box(46, 32, 10, 14, d)

def draw_medkit_icon(cx, cy, size):
    r = pygame.Rect(0, 0, size, size)
    r.center = (cx, cy)
    pygame.draw.rect(screen, (245, 245, 245), r, border_radius=max(3, size // 6))
    pygame.draw.rect(screen, (200, 40, 50), r, 2, border_radius=max(3, size // 6))
    t = max(4, size // 5)
    pygame.draw.rect(screen, (220, 40, 50), (cx - t // 2, cy - size // 3, t, 2 * size // 3))
    pygame.draw.rect(screen, (220, 40, 50), (cx - size // 3, cy - t // 2, 2 * size // 3, t))

def use_medkit():
    global medkits
    if medkits > 0 and player.hp < 100 and not winner and round_timer <= 0 and not paused:
        player.hp = min(100, player.hp + MEDKIT_HEAL)
        medkits -= 1
        play_sfx("heal")

def draw_pause():
    if not paused:
        return
    L = pause_layout()
    veil = pygame.Surface((W, H), pygame.SRCALPHA)
    veil.fill((0, 0, 0, 190))
    screen.blit(veil, (0, 0))
    panel = L["panel"]
    pygame.draw.rect(screen, (10, 12, 20), panel, border_radius=18)
    pygame.draw.rect(screen, (255, 70, 70), panel, 4, border_radius=18)
    t = big.render("ПАУЗА", True, (255, 255, 255))
    screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 55)))
    # гучність
    t = font.render(f"Гучність звуків: {round(volume * 100)}%" + ("" if SOUND_OK else "  (звук недоступний)"), True, (220, 220, 230))
    screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 120)))
    sl = L["slider"]
    pygame.draw.rect(screen, (60, 62, 76), sl, border_radius=7)
    pygame.draw.rect(screen, (255, 70, 70), (sl.x, sl.y, sl.w * volume, sl.h), border_radius=7)
    pygame.draw.circle(screen, (255, 255, 255), (int(sl.x + sl.w * volume), sl.centery), 13)
    # режими
    t = font.render("Режим гри", True, (220, 220, 230))
    screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 205)))
    mpos = pygame.mouse.get_pos()
    for key, rect in L["modes"]:
        active = key == mode
        pygame.draw.rect(screen, (40, 46, 66) if rect.collidepoint(mpos) else (28, 32, 46), rect, border_radius=10)
        pygame.draw.rect(screen, (90, 200, 110) if active else (255, 70, 70), rect, 3, border_radius=10)
        name = font.render(MODES[key]["name"] + ("  ✔" if active else ""), True, (240, 240, 240))
        screen.blit(name, (rect.x + 18, rect.centery - name.get_height() / 2))
        d = small.render(MODES[key]["desc"], True, (150, 155, 170))
        screen.blit(d, (rect.right - d.get_width() - 18, rect.centery - d.get_height() / 2))
    # кнопки
    for rect, text, col in ((L["resume"], "Продовжити (Esc)", (90, 200, 110)), (L["quit"], "Вийти з гри", (255, 90, 90))):
        pygame.draw.rect(screen, (40, 46, 66) if rect.collidepoint(mpos) else (28, 32, 46), rect, border_radius=12)
        pygame.draw.rect(screen, col, rect, 3, border_radius=12)
        tt = font.render(text, True, col)
        screen.blit(tt, tt.get_rect(center=rect.center))

def shoot(f, aim, gun, dmg_mult=1.0, cd_mult=1.0):
    if f.cd > 0 or paused:
        return False
    for _ in range(gun["pellets"]):
        d = aim.rotate(random.uniform(-gun["spread"], gun["spread"]))
        bullets.append(Bullet(f.pos + aim * 24, d, f, gun["dmg"] * dmg_mult, gun["speed"], gun["range"]))
    f.cd = gun["cd"] * cd_mult
    play_sfx(gun.get("snd", "shoot_auto"), 1.0 if f is player else dist_vol(f.pos.distance_to(player.pos)))
    return True

def new_round():
    global path_timer, pickups, reload_t, bot_ammo, bot_reload_t
    global bot_aware, alert_t, wander_goal, wander_wait, bot_face
    player.respawn(); bot.respawn(); bullets.clear()
    bot_aware, alert_t, wander_goal = False, 0.0, None
    wander_wait = random.uniform(0.0, 1.0)
    bot_face = pygame.Vector2(-1, 0)
    path_timer = 0.0
    reload_t = 0.0
    for n, w in WEAPONS.items():
        ammo[n] = w["mag"]
    bot_ammo, bot_reload_t = bp["mag"], 0.0
    pickups = [pygame.Vector2(p) for p in MEDKIT_SPOTS]

def restart():
    global winner, round_msg, round_timer, medkits, bot_medkits, kills_to_win, bp
    global boss_hit, wave_t, minion_kills, boss_phase, boss_r, boss_hearts, waves_left, banner_t
    global parry_lock_t, parry_flash_t, boss_stun_t
    bp = MODES[mode]
    kills_to_win = bp["kills"]
    if bp["open"] != map_open:
        build_map(bp["open"])
    player.spawn, bot.spawn = SPAWN_P, SPAWN_B
    player.kills = bot.kills = 0
    medkits = bot_medkits = 1
    boss_hit = False
    boss_phase, boss_r, boss_hearts, waves_left, banner_t = 0, R, BOSS_HEARTS, HORDE_EXTRA_WAVES, 0.0
    parry_lock_t = parry_flash_t = boss_stun_t = 0.0
    wave_t, minion_kills = 8.0, 0
    minions.clear(); rockets.clear()
    winner = None
    round_msg = None; round_timer = 0.0
    new_round()

def buy(i):
    global coins, cur
    key, _, price, kind = SHOP[i]
    if kind == "up":
        if key in owned or coins < price:
            return
        coins -= price
        owned.add(key)
        if key == "color":
            player.color = (255, 200, 60)
    else:
        if key in owned_guns:
            cur = owned_guns.index(key)      # вже куплена — просто обрати
        elif coins >= price:
            coins -= price
            owned_guns.append(key)
            cur = len(owned_guns) - 1        # купили — одразу в руки

def shop_rects():
    return [pygame.Rect(W // 2 - 280, 190 + i * 52, 560, 44) for i in range(len(SHOP))]

def draw_world(cam):
    screen.fill((30, 34, 46))
    for x in range(-int(cam.x) % 80, W, 80):
        pygame.draw.line(screen, (38, 43, 58), (x, 0), (x, H))
    for y in range(-int(cam.y) % 80, H, 80):
        pygame.draw.line(screen, (38, 43, 58), (0, y), (W, y))
    view = screen.get_rect()
    for w in walls:
        r = pygame.Rect(w.x - int(cam.x), w.y - int(cam.y), w.w, w.h)
        if r.colliderect(view):
            pygame.draw.rect(screen, (92, 102, 132), r)
            pygame.draw.rect(screen, (150, 162, 195), r, 2)
    if not walls:                               # відкрита карта: показуємо її межу
        pygame.draw.rect(screen, (255, 70, 70), (-int(cam.x), -int(cam.y), WW, WH), 4)

CENTER = pygame.Vector2(W / 2, H / 2)

while True:
    dt = min(clock.tick(60) / 1000, 0.05)
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if rec_prompt:
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    answer_rec_prompt(True)
                elif e.key == pygame.K_SPACE:
                    answer_rec_prompt(False)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                _, yes_r, no_r = rec_prompt_layout()
                if yes_r.collidepoint(e.pos):
                    answer_rec_prompt(True)
                elif no_r.collidepoint(e.pos):
                    answer_rec_prompt(False)
            continue
        if paused:
            handle_pause_event(e)
            continue
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            paused = True
            continue
        if state == "menu" and e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            state = "play"; restart()
        elif state == "shop":
            if e.type == pygame.KEYDOWN:
                if e.key in SHOP_KEYS:
                    buy(SHOP_KEYS.index(e.key))
                elif e.key in (pygame.K_RETURN, pygame.K_r):
                    state = "play"; restart()
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1 and REC_RECT.collidepoint(e.pos):
                    toggle_recording()
                for i, rect in enumerate(shop_rects()):
                    if rect.collidepoint(e.pos):
                        buy(i)
        elif state == "play" and e.type == pygame.KEYDOWN:
            if e.key == pygame.K_r:
                if winner:
                    restart()                # після програшу R — зіграти ще
                elif round_timer <= 0:
                    start_reload()           # у бою R — перезарядити
            elif e.key == pygame.K_t:
                restart()
            elif e.key == pygame.K_q:
                cur = (cur - 1) % len(owned_guns); reload_t = 0.0
            elif e.key == pygame.K_e:
                cur = (cur + 1) % len(owned_guns); reload_t = 0.0
            elif e.key == pygame.K_f:
                if not (boss_phase == 2 and try_parry()):      # поруч ракета — F відбиває її, а не лікує
                    use_medkit()
        elif state == "play" and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and REC_RECT.collidepoint(e.pos):
            toggle_recording()

    if paused or rec_prompt:
        dt = 0.0

    # ---------- Екран магазину ----------
    if state == "shop":
        screen.fill((15, 17, 26))
        t = big.render("МАГАЗИН", True, (255, 70, 70))
        screen.blit(t, t.get_rect(center=(W / 2, 35)))
        c = banner_font.render(f"Монети: {coins}", True, (255, 220, 90))
        screen.blit(c, c.get_rect(center=(W / 2, 90)))
        exit_hint = font.render("Натисни R, щоб вийти з магазину і грати далі", True, (255, 110, 110))
        screen.blit(exit_hint, exit_hint.get_rect(center=(W / 2, 135)))
        h = small.render("Клік або цифри 1-9, 0 — купити / обрати", True, (200, 200, 200))
        screen.blit(h, h.get_rect(center=(W / 2, 168)))
        for i, ((key, name, price, kind), row) in enumerate(zip(SHOP, shop_rects())):
            if kind == "up":
                have = key in owned
                status = "КУПЛЕНО" if have else f"{price} монет"
            else:
                have = key in owned_guns
                status = ("✔ В РУКАХ" if owned_guns[cur] == key else "ОБРАТИ") if have else f"{price} монет"
            edge = (90, 200, 110) if have else ((255, 70, 70) if coins >= price else (80, 80, 90))
            pygame.draw.rect(screen, (28, 32, 46), row, border_radius=10)
            pygame.draw.rect(screen, edge, row, 3, border_radius=10)
            label = font.render(f"{(i + 1) % 10}. {name}", True, (240, 240, 240))
            screen.blit(label, (row.x + 18, row.centery - label.get_height() / 2))
            right = font.render(status, True, edge)
            screen.blit(right, (row.right - right.get_width() - 18, row.centery - right.get_height() / 2))
        if rec_msg_t > 0:
            rec_msg_t -= dt
        if recording:
            capture_frame()                     # запис, що триває, захоплює й магазин
        draw_rec_button()
        draw_pause()
        pygame.display.flip()
        continue

    # ---------- Екран логотипа ----------
    if state == "menu":
        screen.fill((15, 17, 26))
        shadow = logo_font.render("RIVALS", True, (120, 20, 30))
        logo = logo_font.render("RIVALS", True, (255, 70, 70))
        screen.blit(shadow, (W / 2 - logo.get_width() / 2 + 5, 245 + 5))
        screen.blit(logo, (W / 2 - logo.get_width() / 2, 245))
        hint = font.render("Натисни будь-яку клавішу, щоб почати", True, (200, 200, 200))
        screen.blit(hint, (W / 2 - hint.get_width() / 2, 430))
        h2 = small.render("Esc — пауза: гучність, режими гри, вихід", True, (150, 155, 170))
        screen.blit(h2, (W / 2 - h2.get_width() / 2, 470))
        draw_pause()
        pygame.display.flip()
        continue

    # ---------- Логіка гри ----------
    mouse = pygame.Vector2(pygame.mouse.get_pos())
    p_aim = mouse - CENTER                      # гравець завжди посередині екрана
    p_aim = p_aim.normalize() if p_aim.length() > 0 else pygame.Vector2(1, 0)
    b_aim = player.pos - bot.pos
    b_aim = b_aim.normalize() if b_aim.length() > 0 else pygame.Vector2(-1, 0)

    if winner == "ТИ ПЕРЕМІГ!":
        win_timer -= dt
        if win_timer <= 0:
            state = "shop"       # після перемоги відкривається магазин
    if round_timer > 0:
        round_timer -= dt
        if round_timer <= 0:
            round_msg = None
            new_round()          # новий раунд через 2 секунди
    if banner_t > 0:
        banner_t -= dt
        if banner_t <= 0:
            round_msg = None

    if not winner and round_timer <= 0:
        keys = pygame.key.get_pressed()
        mv = pygame.Vector2(keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
        if mv.length() > 0:
            move(player, mv.normalize() * (320 if "speed" in owned else 260) * dt)
        gname = owned_guns[cur]
        gun = WEAPONS[gname]
        if reload_t > 0:
            reload_t -= dt
            if reload_t <= 0:
                reload_t = 0.0
                ammo[gname] = gun["mag"]
                play_sfx("reload_done")
        elif ammo[gname] <= 0:
            start_reload()                   # патрони закінчились — перезарядка автоматично
        elif pygame.mouse.get_pressed()[0] and not REC_RECT.collidepoint(pygame.mouse.get_pos()):
            if shoot(player, p_aim, gun,
                     1.5 if "damage" in owned else 1.0,
                     PLAYER_SLOWDOWN * (0.6 if "rate" in owned else 1.0)):
                ammo[gname] -= 1

        # ----- Бот (у режимах «Навчання» та «Тяжкий» він стоїть на місці й не стріляє) -----
        los = has_los(bot.pos, player.pos)
        dist = bot.pos.distance_to(player.pos)
        bot_timer -= dt
        path_timer -= dt
        hurt_t -= dt
        if bp["ai"]:
            alert_t -= dt
            # бот знає, де гравець, лише коли той близько (або щойно влучив у нього)
            if dist < bp["sense"] or alert_t > 0:
                if not bot_aware:
                    path_timer = 0.0
                bot_aware = True
            elif dist > bp["sense"] * 1.25:
                if bot_aware:
                    wander_goal = None
                bot_aware = False
            fighting = bot_aware and los and dist < bp["fight"]
            speed = bp["speed"]
            if bot_aware:
                if not bp["open"] and (dist_field is None or path_timer <= 0):
                    dist_field = build_dist(player.pos)
                    path_timer = 0.35
                if fighting:
                    if bot_timer <= 0:
                        strafe = random.choice((-1, 1))
                        bot_timer = random.uniform(0.5, 1.2)
                    push = 1 if dist > 400 else (-1 if dist < 250 else 0)
                    if bot_reload_t > 0:
                        push = -1                    # під час перезарядки відступає
                    direction = pygame.Vector2(-b_aim.y, b_aim.x) * strafe + b_aim * push
                else:
                    target = path_target(bot.pos, dist_field) if dist_field else None
                    direction = (target - bot.pos) if target else (player.pos - bot.pos)
            else:
                # гравець далеко: бот не знає, де він, і ходить по карті туди-сюди
                direction = pygame.Vector2()
                speed = bp["speed"] * 0.7
                wander_wait -= dt
                wander_t += dt
                if wander_goal is not None and (bot.pos.distance_to(wander_goal) < 70 or wander_t > 25):
                    wander_goal = None
                    wander_wait = random.uniform(0.6, 1.6)      # дійшов — трохи постоїть
                if wander_goal is None and wander_wait <= 0:
                    wander_goal, wander_field = pick_wander_goal()
                    wander_t = 0.0
                    if wander_goal is None:
                        wander_wait = 0.5
                if wander_goal is not None:
                    tgt = path_target(bot.pos, wander_field)
                    if tgt is None:
                        wander_goal = None
                    else:
                        direction = tgt - bot.pos
                if direction.length() > 0:
                    bot_face = direction.normalize()
            if direction.length() > 0:
                move(bot, direction.normalize() * speed * dt)
            if bot_reload_t > 0:                     # бот теж перезаряджається
                bot_reload_t -= dt
                if bot_reload_t <= 0:
                    bot_reload_t = 0.0
                    bot_ammo = bp["mag"]
                    play_sfx("reload_done", dist_vol(dist))
            elif bot_ammo <= 0 or (not fighting and bot_ammo < bp["mag"] * 0.6):   # порожній магазин, або тихо дозаряджається
                bot_reload_t = bp["reload"]
                play_sfx("reload", dist_vol(dist))
            elif fighting:
                if shoot(bot, b_aim.rotate(random.uniform(-bp["aim_err"], bp["aim_err"])),
                         WEAPONS["Assault Rifle"], bp["bot_dmg"], bp["bot_cd"]):
                    bot_ammo -= 1

        for f in (player, bot):
            f.cd -= dt

        for p in pickups[:]:
            if player.pos.distance_to(p) < 30 and medkits < MEDKIT_MAX:
                medkits += 1; pickups.remove(p); play_sfx("pickup")
            elif bp["ai"] and bot.pos.distance_to(p) < 30 and bot_medkits < 1:
                bot_medkits += 1; pickups.remove(p)
        if bot.hp <= 40 and bot_medkits > 0:
            bot.hp = min(100, bot.hp + MEDKIT_HEAL)
            bot_medkits -= 1

        # ----- Режим Six Seven: орда 6-7, а коли її знищено — мегабос -----
        parry_lock_t -= dt
        parry_flash_t -= dt
        if bp["boss"] and boss_phase == 1:
            wave_t -= dt
            if waves_left > 0 and (wave_t <= 0 or not minions):
                spawn_minions(HORDE_WAVE)            # наступна хвиля: за таймером або одразу, якщо всіх знищено
                waves_left -= 1
                wave_t = 8.0
            touched = False
            for m in minions:
                to = player.pos - m.pos
                v = to.normalize() * MINION_SPEED if to.length() > 0 else pygame.Vector2()
                for o in minions:                    # щоб не злипались в одну купу
                    if o is not m:
                        off = m.pos - o.pos
                        od = off.length()
                        if 0 < od < 34:
                            v += off.normalize() * (34 - od) * 6
                move(m, v * dt)
                m.cd -= dt
                if to.length() < R * 2 + 2 and m.cd <= 0:
                    player.hp -= MINION_DMG
                    m.cd = 0.5
                    touched = True
            if touched and hurt_t <= 0:
                play_sfx("hurt"); hurt_t = 0.25
            if player.hp <= 0:
                end_match(False)
            elif waves_left <= 0 and not minions:
                start_megaboss()                     # усіх знищено — з'являється мегабос
        elif bp["boss"] and boss_phase == 2:
            update_megaboss(dt)
            update_rockets(dt)

        for b in bullets[:]:
            old = b.pos.copy()
            step = b.vel * dt
            b.pos += step
            b.left -= step.length()
            if (b.left <= 0 or not (0 <= b.pos.x <= WW and 0 <= b.pos.y <= WH)
                    or segment_hits_wall(old, b.pos)):
                bullets.remove(b); continue
            if b.owner is player and minions:
                hm = next((m for m in minions if b.pos.distance_to(m.pos) < R), None)
                if hm is not None:
                    hm.hp -= b.dmg
                    bullets.remove(b)
                    play_sfx("hit")
                    if hm.hp <= 0:
                        minions.remove(hm); minion_kills += 1; coins += 1
                    continue
            target_f = bot if b.owner is player else player
            if b.pos.distance_to(target_f.pos) < (boss_r if (bp["boss"] and target_f is bot) else R) + b.rad:
                bullets.remove(b)
                if bp["boss"] and target_f is bot:   # 6-7 невразливий до куль, але перше влучання кличе орду
                    play_sfx("hit")
                    if boss_phase == 0:
                        boss_hit = True
                        boss_phase = 1
                        wave_t = 8.0
                        spawn_minions(HORDE_FIRST)
                        play_sfx("horde")
                    continue
                target_f.hp -= b.dmg
                play_sfx("hit" if target_f is bot else "hurt")
                if target_f is bot:
                    alert_t = 4.0                    # після влучання бот знає, де гравець
                if target_f.hp <= 0:
                    if bp["boss"]:
                        end_match(False)
                    else:
                        b.owner.kills += 1
                        if b.owner is player:
                            coins += 50 if b.owner.kills >= kills_to_win else 10
                        if b.owner.kills >= kills_to_win:
                            end_match(b.owner is player)
                        else:
                            round_msg = "Раунд виграно!" if b.owner is player else "Раунд програно!"
                            round_timer = 2.0
                            bullets.clear()
                            play_sfx("round_win" if b.owner is player else "round_lose")
                    break

    # ---------- Малювання ----------
    cam = player.pos - CENTER                   # камера центрується на гравцеві
    draw_world(cam)
    for p in pickups:
        q = p - cam
        draw_medkit_icon(int(q.x), int(q.y), 28)
    for b in bullets:
        if b.rad:                               # величезна куля мегабоса
            q = b.pos - cam
            pygame.draw.circle(screen, (255, 120, 40), q, b.rad)
            pygame.draw.circle(screen, (255, 225, 130), q, b.rad, 4)
        else:
            pygame.draw.circle(screen, (255, 230, 90), b.pos - cam, 4 if b.dmg > 20 else 3)
    for m in minions:
        q = m.pos - cam
        if -40 < q.x < W + 40 and -40 < q.y < H + 40:
            pygame.draw.circle(screen, m.color, q, R)
            pygame.draw.circle(screen, (255, 255, 255), q, R, 2)
            mt = tag_font.render("6-7", True, (255, 255, 255))
            screen.blit(mt, mt.get_rect(center=(q.x, q.y)))
            pygame.draw.rect(screen, (60, 60, 60), (q.x - 14, q.y - 28, 28, 4))
            pygame.draw.rect(screen, (170, 90, 240), (q.x - 14, q.y - 28, 28 * max(0, m.hp) / MINION_HP, 4))
    if bp["boss"] and boss_phase == 2:
        draw_megaboss(cam, b_aim)
    else:
        bot.draw(bot_face if (bp["ai"] and not bot_aware) else b_aim, cam, "6-7" if bp["boss"] else None)
    player.draw(p_aim, cam)
    if bp["boss"] and boss_phase == 2:
        draw_rockets(cam)
    if walls:
        draw_fog(cam)                           # усе, чого не видно за стінами, закрито темрявою (на відкритій карті туману немає)

    if bp["boss"]:
        if boss_phase == 0:
            hud = "Влуч у 6-7 один раз!"
        elif boss_phase == 1:
            hud = f"Знищ усіх 6-7: {len(minions) + waves_left * HORDE_WAVE}"
        else:
            hud = "МЕГАБОС Six Seven"
    elif mode == "tutorial":
        hud = f"Навчання: {player.kills} / {kills_to_win}"
    else:
        hud = f"Ти {player.kills} : {bot.kills} Бот  (до {kills_to_win})"
    ht = font.render(hud, True, (255, 220, 120) if bp["boss"] else (230, 230, 230))
    screen.blit(ht, ht.get_rect(midtop=(W / 2, 10)))
    if bp["boss"] and boss_phase == 2:
        for i in range(BOSS_HEARTS):
            draw_heart(W / 2 + (i - 1) * 46, 66, 36, i < boss_hearts)
        if boss_hearts == BOSS_HEARTS:
            ht2 = small.render("Ракета самонавідна: коли вона в кільці навколо тебе — натисни F, щоб відбити її в боса", True, (255, 255, 255))
            hb = ht2.get_rect(midbottom=(W / 2 + 230, H - 14)).inflate(30, 16)
            pygame.draw.rect(screen, (14, 16, 24), hb, border_radius=10)
            pygame.draw.rect(screen, (90, 200, 110), hb, 2, border_radius=10)
            screen.blit(ht2, ht2.get_rect(center=hb.center))
    screen.blit(font.render(f"Монети: {coins}", True, (255, 220, 90)), (15, 10))
    # здоров'я
    pygame.draw.rect(screen, (60, 60, 60), (15, 48, 200, 16), border_radius=6)
    pygame.draw.rect(screen, (60, 220, 90), (15, 48, 200 * max(0, player.hp) / 100, 16), border_radius=6)
    screen.blit(small.render(f"HP {max(0, round(player.hp))}", True, (255, 255, 255)), (224, 45))
    screen.blit(small.render("Режим: " + MODES[mode]["name"], True, (170, 175, 190)), (15, 72))
    # зброя: малюнок над назвою
    wp = pygame.Rect(15, H - 135, 180, 90)
    pygame.draw.rect(screen, (14, 16, 24), wp, border_radius=12)
    pygame.draw.rect(screen, (255, 70, 70), wp, 2, border_radius=12)
    draw_gun_icon(owned_guns[cur], wp.x + 15, wp.y + 15)
    screen.blit(font.render(f"Зброя: {owned_guns[cur]}  (Q/E)", True, (200, 220, 255)), (15, H - 36))
    # аптечка
    mp = pygame.Rect(205, H - 135, 90, 90)
    pygame.draw.rect(screen, (14, 16, 24), mp, border_radius=12)
    pygame.draw.rect(screen, (220, 40, 50) if medkits > 0 else (80, 80, 90), mp, 2, border_radius=12)
    draw_medkit_icon(mp.centerx, mp.y + 36, 44)
    screen.blit(small.render(f"x{medkits}   F", True, (255, 255, 255) if medkits > 0 else (130, 130, 140)),
                (mp.x + 18, mp.bottom - 28))

    # патрони
    gname = owned_guns[cur]
    ap = pygame.Rect(305, H - 135, 150, 90)
    pygame.draw.rect(screen, (14, 16, 24), ap, border_radius=12)
    pygame.draw.rect(screen, (255, 200, 60) if reload_t <= 0 else (255, 120, 60), ap, 2, border_radius=12)
    if reload_t > 0:
        t = small.render("Перезарядка...", True, (255, 160, 90))
        screen.blit(t, (ap.x + 14, ap.y + 16))
        frac = 1 - reload_t / WEAPONS[gname]["reload"]
        pygame.draw.rect(screen, (60, 60, 60), (ap.x + 14, ap.y + 52, ap.w - 28, 12), border_radius=5)
        pygame.draw.rect(screen, (255, 160, 90), (ap.x + 14, ap.y + 52, (ap.w - 28) * frac, 12), border_radius=5)
    else:
        n = ammo[gname]
        t = banner_font.render(str(n), True, (255, 255, 255) if n > 0 else (255, 80, 80))
        screen.blit(t, (ap.x + 14, ap.y + 6))
        screen.blit(small.render(f"/ {WEAPONS[gname]['mag']}", True, (180, 180, 190)), (ap.x + 14 + t.get_width() + 6, ap.y + 24))
        screen.blit(small.render("R — перезарядка", True, (150, 150, 160)), (ap.x + 14, ap.bottom - 30))

    if mode == "tutorial":
        ht = small.render("WASD — рух  |  ЛКМ — стрільба  |  R — перезарядка  |  F — аптечка  |  Q/E — зброя", True, (255, 255, 255))
        hb = ht.get_rect(midbottom=(W / 2 + 230, H - 14)).inflate(30, 16)
        pygame.draw.rect(screen, (14, 16, 24), hb, border_radius=10)
        pygame.draw.rect(screen, (90, 200, 110), hb, 2, border_radius=10)
        screen.blit(ht, ht.get_rect(center=hb.center))

    if round_msg:
        t = banner_font.render(round_msg, True, (255, 255, 255))
        box = pygame.Rect(0, 0, t.get_width() + 60, t.get_height() + 20)
        box.midtop = (W / 2, 50)
        pygame.draw.rect(screen, (0, 0, 0), box, border_radius=12)
        pygame.draw.rect(screen, (255, 70, 70), box, 3, border_radius=12)
        screen.blit(t, t.get_rect(center=box.center))
    if winner:
        panel = pygame.Rect(0, 0, 520, 280)
        panel.center = (W / 2, H / 2)
        pygame.draw.rect(screen, (10, 12, 20), panel, border_radius=18)
        pygame.draw.rect(screen, (255, 70, 70), panel, 4, border_radius=18)
        t = big.render(winner, True, (255, 255, 255))
        screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 70)))
        sc = banner_font.render(f"Знищено 6-7: {minion_kills}" if bp["boss"] else f"{player.kills} : {bot.kills}", True, (255, 220, 90))
        screen.blit(sc, sc.get_rect(center=(panel.centerx, panel.y + 150)))
        r = font.render("Зараз відкриється магазин..." if winner == "ТИ ПЕРЕМІГ!" else "Натисни R, щоб зіграти ще", True, (200, 200, 200))
        screen.blit(r, r.get_rect(center=(panel.centerx, panel.y + 225)))
    if rec_msg_t > 0:
        rec_msg_t -= dt
    if recording:
        capture_frame()                         # у відео потрапляє гра без кнопки та вікна виходу
    draw_rec_button()
    draw_pause()
    draw_rec_prompt()
    pygame.display.flip()

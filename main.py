# Rivals Duel — 2D дуель проти бота на великій карті зі стінами та «туманом війни».
# Запуск: pip install pygame opencv-python numpy ; python rivals_game.py
#         (opencv-python і numpy потрібні лише для кнопки «Запис»)
# Керування: WASD — рух, миша — приціл, ЛКМ — стріляти, Q/E — змінити зброю,
#            R — перезарядити (після програшу — зіграти ще), T — рестарт матчу, F — аптечка,
#            кнопка «Запис» угорі справа — запис сутички, Esc — вихід (з підтвердженням)
import math, random, sys, os, time, shutil, tempfile
from collections import deque
import pygame

W, H = 1280, 720          # розмір екрана
WW, WH = 3200, 2000       # розмір карти
KILLS_TO_WIN = 5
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

# Наскільки повільніше стріляє гравець (1.0 = без змін, більше = повільніше). Бот стріляє так само.
PLAYER_SLOWDOWN = 1.8
BOT_AIM_ERROR = 6.0       # похибка прицілу бота в градусах (менше = точніший)
BOT_SPEED = 190           # швидкість бота
BOT_FIGHT_DIST = 550      # з якої відстані бот починає стріляти

# ---------------- Аптечки ----------------
MEDKIT_HEAL = 50          # скільки HP лікує одна аптечка
MEDKIT_MAX = 3            # скільки аптечок можна носити
MEDKIT_SPOTS = [(1600, 500), (1600, 1500), (500, 1000), (2700, 1000)]   # де лежать на карті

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
walls = [
    pygame.Rect(0, 0, WW, T), pygame.Rect(0, WH - T, WW, T),    # верх, низ
    pygame.Rect(0, 0, T, WH), pygame.Rect(WW - T, 0, T, WH),    # ліво, право
]
_left = [
    (800, 40, 40, 700), (800, 1060, 40, 900),                   # стіна кімнати зі входом посередині
    (1150, 300, 300, 40), (1150, 300, 40, 300),                 # укриття зверху
    (1150, 1400, 300, 40), (1150, 1100, 40, 340),               # укриття знизу
    (400, 500, 200, 40), (400, 1460, 200, 40),
    (400, 700, 40, 200), (400, 1100, 40, 200),
    (1500, 850, 200, 300),                                      # блок у центрі
    (1500, 200, 200, 40), (1500, 1760, 200, 40),
]
for x, y, w, h in _left:
    r = pygame.Rect(x, y, w, h)
    if r not in walls:
        walls.append(r)
    m = pygame.Rect(WW - (x + w), y, w, h)
    if m not in walls:
        walls.append(m)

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
blocked = _build_blocked()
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

    def draw(self, aim, cam):
        p = self.pos - cam
        pygame.draw.circle(screen, self.color, p, R)
        pygame.draw.line(screen, (240, 240, 240), p, p + aim * 28, 6)
        pygame.draw.rect(screen, (60, 60, 60), (p.x - 25, p.y - 32, 50, 6))
        pygame.draw.rect(screen, (60, 220, 90), (p.x - 25, p.y - 32, 50 * max(0, self.hp) / 100, 6))

class Bullet:
    def __init__(self, pos, direction, owner, dmg, speed, rng):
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
confirm_exit = False                         # відкрите вікно «Точно закрити гру?»
medkits = 1                                  # аптечки гравця (F — використати)
bot_medkits = 1
pickups = []                                 # аптечки, що лежать на карті
dist_field = None
path_timer = 0.0
bot_timer = 0.0
strafe = 1
ammo = {n: w["mag"] for n, w in WEAPONS.items()}   # патрони в магазині кожної зброї
reload_t = 0.0                                      # скільки секунд лишилось до кінця перезарядки

# ---- запис відео
REC_FPS = 30
REC_RECT = pygame.Rect(W - 170, 10, 160, 40)        # кнопка «Запис»
recording = False
rec_writer = None
rec_path = None
rec_start = 0.0
rec_written = 0
rec_save_pending = False                            # запис треба зупинити й зберегти (хтось набрав 5 очок)
rec_msg = ""
rec_msg_t = 0.0
_cv2 = _np = None

def start_reload():
    global reload_t
    name = owned_guns[cur]
    if reload_t <= 0 and ammo[name] < WEAPONS[name]["mag"]:
        reload_t = WEAPONS[name]["reload"]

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

def stop_recording_and_save():
    global recording, rec_writer, rec_path
    recording = False
    if rec_writer is not None:
        rec_writer.release()
        rec_writer = None
    path, rec_path = rec_path, None
    if not path or not os.path.exists(path):
        return
    dest = ask_save_path()
    if dest:
        try:
            shutil.move(path, dest)
            show_rec_msg("Запис збережено: " + os.path.basename(dest))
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
    if medkits > 0 and player.hp < 100 and not winner and round_timer <= 0 and not confirm_exit:
        player.hp = min(100, player.hp + MEDKIT_HEAL)
        medkits -= 1

def draw_confirm():
    if not confirm_exit:
        return
    veil = pygame.Surface((W, H), pygame.SRCALPHA)
    veil.fill((0, 0, 0, 170))
    screen.blit(veil, (0, 0))
    panel = pygame.Rect(0, 0, 560, 260)
    panel.center = (W // 2, H // 2)
    pygame.draw.rect(screen, (10, 12, 20), panel, border_radius=18)
    pygame.draw.rect(screen, (255, 70, 70), panel, 4, border_radius=18)
    t = banner_font.render("Точно закрити гру?", True, (255, 255, 255))
    screen.blit(t, t.get_rect(center=(panel.centerx, panel.y + 70)))
    yes = font.render("Esc — так, закрити гру", True, (255, 110, 110))
    screen.blit(yes, yes.get_rect(center=(panel.centerx, panel.y + 150)))
    no = font.render("Q — ні, скасувати", True, (130, 220, 150))
    screen.blit(no, no.get_rect(center=(panel.centerx, panel.y + 195)))

def shoot(f, aim, gun, dmg_mult=1.0, cd_mult=1.0):
    if f.cd > 0 or confirm_exit:
        return False
    for _ in range(gun["pellets"]):
        d = aim.rotate(random.uniform(-gun["spread"], gun["spread"]))
        bullets.append(Bullet(f.pos + aim * 24, d, f, gun["dmg"] * dmg_mult, gun["speed"], gun["range"]))
    f.cd = gun["cd"] * cd_mult
    return True

def new_round():
    global path_timer, pickups, reload_t
    player.respawn(); bot.respawn(); bullets.clear()
    reload_t = 0.0
    for n, w in WEAPONS.items():
        ammo[n] = w["mag"]
    path_timer = 0.0
    pickups = [pygame.Vector2(p) for p in MEDKIT_SPOTS]

def restart():
    global winner, round_msg, round_timer, medkits, bot_medkits
    player.kills = bot.kills = 0
    medkits = bot_medkits = 1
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

CENTER = pygame.Vector2(W / 2, H / 2)

while True:
    dt = min(clock.tick(60) / 1000, 0.05)
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if confirm_exit:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                elif e.key == pygame.K_q:
                    confirm_exit = False
            continue
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            confirm_exit = True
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
                use_medkit()
        elif state == "play" and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and REC_RECT.collidepoint(e.pos):
            toggle_recording()

    if confirm_exit:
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
        draw_confirm()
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
        draw_confirm()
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
        elif ammo[gname] <= 0:
            start_reload()                   # патрони закінчились — перезарядка автоматично
        elif pygame.mouse.get_pressed()[0] and not REC_RECT.collidepoint(pygame.mouse.get_pos()):
            if shoot(player, p_aim, gun,
                     1.5 if "damage" in owned else 1.0,
                     PLAYER_SLOWDOWN * (0.6 if "rate" in owned else 1.0)):
                ammo[gname] -= 1

        # ----- Бот: ходить по карті за гравцем, бачить його тільки без стін між ними -----
        los = has_los(bot.pos, player.pos)
        dist = bot.pos.distance_to(player.pos)
        bot_timer -= dt
        path_timer -= dt
        if dist_field is None or path_timer <= 0:
            dist_field = build_dist(player.pos)
            path_timer = 0.35
        if los and dist < BOT_FIGHT_DIST:
            if bot_timer <= 0:
                strafe = random.choice((-1, 1))
                bot_timer = random.uniform(0.5, 1.2)
            push = 1 if dist > 400 else (-1 if dist < 250 else 0)
            direction = pygame.Vector2(-b_aim.y, b_aim.x) * strafe + b_aim * push
        else:
            target = path_target(bot.pos, dist_field)
            direction = (target - bot.pos) if target else (player.pos - bot.pos)
        if direction.length() > 0:
            move(bot, direction.normalize() * BOT_SPEED * dt)
        if los and dist < BOT_FIGHT_DIST:
            shoot(bot, b_aim.rotate(random.uniform(-BOT_AIM_ERROR, BOT_AIM_ERROR)),
                  WEAPONS["Assault Rifle"], 1.0, PLAYER_SLOWDOWN)

        for f in (player, bot):
            f.cd -= dt

        for p in pickups[:]:
            if player.pos.distance_to(p) < 30 and medkits < MEDKIT_MAX:
                medkits += 1; pickups.remove(p)
            elif bot.pos.distance_to(p) < 30 and bot_medkits < 1:
                bot_medkits += 1; pickups.remove(p)
        if bot.hp <= 40 and bot_medkits > 0:
            bot.hp = min(100, bot.hp + MEDKIT_HEAL)
            bot_medkits -= 1

        for b in bullets[:]:
            old = b.pos.copy()
            step = b.vel * dt
            b.pos += step
            b.left -= step.length()
            if (b.left <= 0 or not (0 <= b.pos.x <= WW and 0 <= b.pos.y <= WH)
                    or segment_hits_wall(old, b.pos)):
                bullets.remove(b); continue
            target_f = bot if b.owner is player else player
            if b.pos.distance_to(target_f.pos) < R:
                target_f.hp -= b.dmg
                bullets.remove(b)
                if target_f.hp <= 0:
                    b.owner.kills += 1
                    if b.owner is player:
                        coins += 50 if b.owner.kills >= KILLS_TO_WIN else 10
                    if b.owner.kills >= KILLS_TO_WIN:
                        winner = "ТИ ПЕРЕМІГ!" if b.owner is player else "ТИ ПРОГРАВ!"
                        win_timer = 2.5
                        rec_save_pending = recording
                    else:
                        round_msg = "Раунд виграно!" if b.owner is player else "Раунд програно!"
                        round_timer = 2.0
                        bullets.clear()
                    break

    # ---------- Малювання ----------
    cam = player.pos - CENTER                   # камера центрується на гравцеві
    draw_world(cam)
    for p in pickups:
        q = p - cam
        draw_medkit_icon(int(q.x), int(q.y), 28)
    for b in bullets:
        pygame.draw.circle(screen, (255, 230, 90), b.pos - cam, 4 if b.dmg > 20 else 3)
    bot.draw(b_aim, cam)
    player.draw(p_aim, cam)
    draw_fog(cam)                               # усе, чого не видно за стінами, закрито темрявою

    screen.blit(font.render(f"Ти {player.kills} : {bot.kills} Бот  (до {KILLS_TO_WIN})", True, (230, 230, 230)), (W / 2 - 120, 10))
    screen.blit(font.render(f"Монети: {coins}", True, (255, 220, 90)), (15, 10))
    # здоров'я
    pygame.draw.rect(screen, (60, 60, 60), (15, 48, 200, 16), border_radius=6)
    pygame.draw.rect(screen, (60, 220, 90), (15, 48, 200 * max(0, player.hp) / 100, 16), border_radius=6)
    screen.blit(small.render(f"HP {max(0, round(player.hp))}", True, (255, 255, 255)), (224, 45))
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
        sc = banner_font.render(f"{player.kills} : {bot.kills}", True, (255, 220, 90))
        screen.blit(sc, sc.get_rect(center=(panel.centerx, panel.y + 150)))
        r = font.render("Зараз відкриється магазин..." if winner == "ТИ ПЕРЕМІГ!" else "Натисни R, щоб зіграти ще", True, (200, 200, 200))
        screen.blit(r, r.get_rect(center=(panel.centerx, panel.y + 225)))
    if rec_msg_t > 0:
        rec_msg_t -= dt
    if recording:
        capture_frame()                         # у відео потрапляє гра без кнопки та вікна виходу
    draw_rec_button()
    draw_confirm()
    pygame.display.flip()
    if rec_save_pending:                        # хтось набрав 5 очок — зупиняємо запис і питаємо, куди зберегти
        rec_save_pending = False
        stop_recording_and_save()

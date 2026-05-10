import pygame
import serial
import sys
import math
import random
import os

pygame.init()
pygame.font.init()
pygame.mixer.init() 

try:
    ser = serial.Serial('COM9', 9600, timeout=0.01)
    hw = True
except Exception:
    hw = False

# --- AUDIO SETUP ---
def load_sound(filename):
    try:
        return pygame.mixer.Sound(os.path.join("sounds", filename))
    except:
        return None

snd_start = load_sound("xo_start.wav")
snd_move = load_sound("xo_move.wav")
snd_place_x = load_sound("xo_place_x.wav")
snd_place_o = load_sound("xo_place_o.wav")
snd_win = load_sound("xo_win.wav")
snd_draw = load_sound("xo_draw.wav")

def play_sound(sound_obj):
    if sound_obj:
        sound_obj.play()

w = 800
h = 800
win = pygame.display.set_mode((w, h))
f1 = pygame.font.SysFont('impact', 120)
f2 = pygame.font.SysFont('consolas', 40, True)

def d_glow(surf, c, pos, rad):
    s = pygame.Surface((rad*2, rad*2), pygame.SRCALPHA)
    for i in range(rad, 0, -2):
        a = int(150 * (i / rad))
        pygame.draw.circle(s, (*c, a), (rad, rad), i)
    surf.blit(s, (pos[0]-rad, pos[1]-rad), special_flags=pygame.BLEND_RGB_ADD)

def d_grid(g, cx, cy, t):
    for i in range(1, 3):
        pygame.draw.line(win, (40, 40, 60), (100, i*200+100), (700, i*200+100), 8)
        pygame.draw.line(win, (40, 40, 60), (i*200+100, 100), (i*200+100, 700), 8)

    for i in range(3):
        for j in range(3):
            px = j*200 + 200
            py = i*200 + 200
            if g[i][j] == 1:
                d_glow(win, (255, 40, 40), (px, py), 90)
                txt = f1.render("X", 1, (255, 150, 150))
                win.blit(txt, (px - txt.get_width()//2, py - txt.get_height()//2))
            elif g[i][j] == 2:
                d_glow(win, (40, 150, 255), (px, py), 90)
                txt = f1.render("O", 1, (150, 200, 255))
                win.blit(txt, (px - txt.get_width()//2, py - txt.get_height()//2))

    bx = cx*200 + 100
    by = cy*200 + 100
    pulse = abs(math.sin(t*0.005)) * 255
    pygame.draw.rect(win, (0, int(pulse), int(pulse)), (bx, by, 200, 200), 6, border_radius=15)

def chk(g):
    for i in range(3):
        if g[i][0] != 0 and g[i][0] == g[i][1] and g[i][1] == g[i][2]: return g[i][0]
        if g[0][i] != 0 and g[0][i] == g[1][i] and g[1][i] == g[2][i]: return g[0][i]
    if g[0][0] != 0 and g[0][0] == g[1][1] and g[1][1] == g[2][2]: return g[0][0]
    if g[0][2] != 0 and g[0][2] == g[1][1] and g[1][1] == g[2][0]: return g[0][2]
    c = 0
    for i in range(3):
        for j in range(3):
            if g[i][j] != 0: c += 1
    if c == 9: return 3
    return 0

def run():
    st = 0
    g = [[0,0,0],[0,0,0],[0,0,0]]
    cx = 0
    cy = 0
    tr = 1
    clk = pygame.time.Clock()
    res = 0
    tm = 0
    pts = []
    
    for i in range(60):
        pts.append([random.randint(0, w), random.randint(0, h), random.uniform(-1, 1), random.uniform(-1, 1)])

    while True:
        tm += clk.get_rawtime()
        act = None
        if hw and ser.in_waiting > 0:
            try:
                cmd = ser.readline().decode('utf-8').strip()
                if cmd == "A": act = "L"
                elif cmd == "D": act = "R"
                elif cmd == "W": act = "U"
                elif cmd == "S": act = "S"
            except: pass

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_a: act = "L"
                elif e.key == pygame.K_d: act = "R"
                elif e.key == pygame.K_w: act = "U"
                elif e.key == pygame.K_s: act = "S"
                elif e.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

        win.fill((10, 10, 15))
        for p in pts:
            p[0] += p[2]
            p[1] += p[3]
            if p[0] < 0: p[0] = w
            if p[0] > w: p[0] = 0
            if p[1] < 0: p[1] = h
            if p[1] > h: p[1] = 0
            pygame.draw.circle(win, (30, 30, 45), (int(p[0]), int(p[1])), 3)

        if st == 0:
            t1 = f1.render("NEON X-O", 1, (255, 255, 255))
            t2 = f2.render("[ PRESS S TO START ]", 1, (0, 255, 150))
            pulse = abs(math.sin(tm*0.003)) * 50
            d_glow(win, (150, 0, 255), (w//2, h//3 + 60), 150 + int(pulse))
            win.blit(t1, (w//2 - t1.get_width()//2, h//3))
            win.blit(t2, (w//2 - t2.get_width()//2, h//2 + 100))
            if act == "S":
                play_sound(snd_start)
                st = 1
                for i in range(3):
                    for j in range(3):
                        g[i][j] = 0
                cx = 0
                cy = 0
                tr = 1
        elif st == 1:
            if act == "L": 
                cx = (cx - 1) % 3
                play_sound(snd_move)
            elif act == "R": 
                cx = (cx + 1) % 3
                play_sound(snd_move)
            elif act == "U": 
                cy = (cy - 1) % 3
                play_sound(snd_move)
            elif act == "S":
                if g[cy][cx] == 0:
                    g[cy][cx] = tr
                    res = chk(g)
                    if res != 0:
                        st = 2
                        if res == 3:
                            play_sound(snd_draw)
                        else:
                            play_sound(snd_win)
                    else:
                        if tr == 1: 
                            play_sound(snd_place_x)
                            tr = 2
                        else: 
                            play_sound(snd_place_o)
                            tr = 1
            d_grid(g, cx, cy, tm)
        elif st == 2:
            if res == 3: msg = "DRAW"
            elif res == 1: msg = "X WINS"
            else: msg = "O WINS"
            
            c = (255, 50, 50) if res == 1 else (50, 150, 255)
            if res == 3: c = (200, 200, 200)
            
            d_glow(win, c, (w//2, h//3 + 60), 250)
            t1 = f1.render(msg, 1, (255, 255, 255))
            t2 = f2.render("[ PRESS S TO RETURN ]", 1, (0, 255, 150))
            win.blit(t1, (w//2 - t1.get_width()//2, h//3))
            win.blit(t2, (w//2 - t2.get_width()//2, h//2 + 100))
            if act == "S": 
                pygame.quit()
                sys.exit()

        pygame.display.update()
        clk.tick(60)

if __name__ == "__main__":
    run()
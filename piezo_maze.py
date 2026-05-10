import pygame
import serial
import sys
import math
import random
import os

pygame.init()
pygame.font.init()
pygame.mixer.init()

# --- HARDWARE SETUP ---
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

snd_start = load_sound("maze_start.wav")
snd_slide = load_sound("maze_slide.wav")
snd_hit = load_sound("maze_hit_wall.wav")
snd_clear = load_sound("maze_win_level.wav")
snd_gameover = load_sound("maze_game_over.wav")

def play_sound(sound_obj):
    if sound_obj:
        sound_obj.play()

# --- DISPLAY SETUP ---
w, h = 900, 900
win = pygame.display.set_mode((w, h))
pygame.display.set_caption("Piezo Ice Maze")
f1 = pygame.font.SysFont('impact', 100)
f2 = pygame.font.SysFont('consolas', 30, True)

# --- PROCEDURAL LEVEL GENERATOR (BFS) ---
def generate_level(width, height, difficulty):
    attempts = 0
    while True:
        attempts += 1
        # Prevent infinite loops if map is too small for the requested difficulty
        if attempts > 500:
            difficulty = max(1, difficulty - 1)
            attempts = 0
            
        # 1. Create empty grid with solid borders
        grid = [[0 for _ in range(width)] for _ in range(height)]
        for x in range(width):
            grid[0][x] = 1
            grid[height-1][x] = 1
        for y in range(height):
            grid[y][0] = 1
            grid[y][width-1] = 1
            
        # 2. Randomly scatter rocks (15% density)
        num_rocks = int((width-2) * (height-2) * 0.15)
        rocks_placed = 0
        while rocks_placed < num_rocks:
            rx = random.randint(1, width-2)
            ry = random.randint(1, height-2)
            if grid[ry][rx] == 0 and (rx != 1 or ry != 1):
                grid[ry][rx] = 1
                rocks_placed += 1
                
        start_x, start_y = 1, 1
        
        # 3. BFS AI to find the longest possible sliding path
        visited = set()
        visited.add((start_x, start_y))
        queue = [((start_x, start_y), 0)] 
        farthest_node = (start_x, start_y)
        max_dist = 0
        
        while queue:
            (cx, cy), dist = queue.pop(0)
            if dist > max_dist:
                max_dist = dist
                farthest_node = (cx, cy)
                
            for dx, dy in [(0,1), (1,0), (0,-1), (-1,0)]:
                nx, ny = cx, cy
                # Slide until hitting a rock
                while grid[ny + dy][nx + dx] != 1:
                    nx += dx
                    ny += dy
                # Log new positions
                if (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append(((nx, ny), dist + 1))
                    
        # 4. If the puzzle requires enough slides to be challenging, accept it!
        if max_dist >= difficulty:
            grid[farthest_node[1]][farthest_node[0]] = 2 # Place Goal
            return grid, [start_x, start_y]

def d_glow(surf, c, pos, rad):
    s = pygame.Surface((rad*2, rad*2), pygame.SRCALPHA)
    for i in range(rad, 0, -3):
        a = int(100 * (i / rad))
        pygame.draw.circle(s, (*c, a), (rad, rad), i)
    surf.blit(s, (pos[0]-rad, pos[1]-rad), special_flags=pygame.BLEND_RGB_ADD)

class Particle:
    def __init__(self, x, y, dx, dy, color):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.life = 255
        self.color = color

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.life -= 15

    def draw(self, surface):
        if self.life > 0:
            c = (*self.color, max(0, self.life))
            s = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(s, c, (3, 3), 3)
            surface.blit(s, (int(self.x)-3, int(self.y)-3))

def run():
    clk = pygame.time.Clock()
    st = 0 # 0: Title, 1: Playing, 2: Trans, 3: End
    lvl_idx = 1
    
    # Empty placeholders to be filled when Start is pressed
    grid, p_pos = [], [1, 1]
    t_pos = p_pos.copy() 
    c_pos = [float(p_pos[0]), float(p_pos[1])] 
    
    sliding_dir = None
    slide_speed = 0.40
    
    shake = 0
    tm = 0
    particles = []
    bg_pts = [[random.randint(0, w), random.randint(0, h), random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5)] for _ in range(80)]

    while True:
        tm += clk.get_rawtime()
        act = None
        
        # --- INPUT HANDLING ---
        if hw and ser.in_waiting > 0:
            try:
                cmd = ser.readline().decode('utf-8').strip()
                if cmd == "A": act = "L"
                elif cmd == "D": act = "R"
                elif cmd == "W": act = "U"
                elif cmd == "S": act = "D"
            except: pass

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_a: act = "L"
                elif e.key == pygame.K_d: act = "R"
                elif e.key == pygame.K_w: act = "U"
                elif e.key == pygame.K_s: act = "D"
                elif e.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

        # --- LOGIC ---
        if st == 0: 
            if act in ["L", "R", "U", "D"]:
                play_sound(snd_start)
                st = 1
                lvl_idx = 1
                # Generate Stage 1 (10x10, requires 4 slides)
                grid, p_pos = generate_level(10, 10, 4)
                c_pos = [float(p_pos[0]), float(p_pos[1])]
                t_pos = p_pos.copy()
                sliding_dir = None
                
        elif st == 1: 
            if sliding_dir is None:
                if act == "L": sliding_dir = (-1, 0)
                elif act == "R": sliding_dir = (1, 0)
                elif act == "U": sliding_dir = (0, -1)
                elif act == "D": sliding_dir = (0, 1)
                
                if sliding_dir:
                    nx, ny = p_pos[0] + sliding_dir[0], p_pos[1] + sliding_dir[1]
                    if grid[ny][nx] == 1:
                        sliding_dir = None 
                        shake = 10
                        play_sound(snd_hit) 
                    else:
                        t_pos = [nx, ny]
                        play_sound(snd_slide) 
            else:
                dx = t_pos[0] - c_pos[0]
                dy = t_pos[1] - c_pos[1]
                dist = math.hypot(dx, dy)
                
                if dist < slide_speed:
                    c_pos = [float(t_pos[0]), float(t_pos[1])]
                    p_pos = t_pos.copy()
                    
                    # --- THE BUG FIX ---
                    # First, check if the tile we JUST landed on is the Goal!
                    if grid[p_pos[1]][p_pos[0]] == 2:
                        st = 2
                        tm = 0
                        play_sound(snd_clear)
                        sliding_dir = None
                    else:
                        # Otherwise, check the NEXT tile to continue sliding or crash
                        nx, ny = p_pos[0] + sliding_dir[0], p_pos[1] + sliding_dir[1]
                        
                        if grid[ny][nx] == 1: 
                            sliding_dir = None
                            shake = 20 
                            play_sound(snd_hit) 
                            for _ in range(15):
                                particles.append(Particle(c_pos[0]*ts+ox+ts//2, c_pos[1]*ts+oy+ts//2, random.uniform(-3, 3), random.uniform(-3, 3), (200, 255, 255)))
                        else: 
                            t_pos = [nx, ny]
                            particles.append(Particle(c_pos[0]*ts+ox+ts//2, c_pos[1]*ts+oy+ts//2, -sliding_dir[0]*random.uniform(1, 3), -sliding_dir[1]*random.uniform(1, 3), (100, 200, 255)))
                else:
                    c_pos[0] += (dx / dist) * slide_speed
                    c_pos[1] += (dy / dist) * slide_speed

        elif st == 2: 
            if tm > 2000: 
                if lvl_idx >= 5: # 5 Stage Gauntlet
                    st = 3 
                    play_sound(snd_gameover) 
                else:
                    lvl_idx += 1
                    # Procedurally increase map size and difficulty slides
                    size = 10 + (lvl_idx-1)*2
                    diff = 4 + (lvl_idx-1)*2
                    grid, p_pos = generate_level(size, size, diff)
                    
                    c_pos = [float(p_pos[0]), float(p_pos[1])]
                    t_pos = p_pos.copy()
                    sliding_dir = None
                    st = 1
                    
        elif st == 3: 
            if act in ["L", "R", "U", "D"]:
                pygame.quit()
                sys.exit()

        # --- DRAWING ---
        win.fill((5, 10, 15))
        
        for p in bg_pts:
            p[0] += p[2]
            p[1] += p[3]
            if p[0] < 0: p[0] = w
            if p[0] > w: p[0] = 0
            if p[1] < 0: p[1] = h
            if p[1] > h: p[1] = 0
            pygame.draw.circle(win, (20, 30, 40), (int(p[0]), int(p[1])), 2)

        if st in [1, 2]:
            sx, sy = 0, 0
            if shake > 0:
                sx = random.randint(-int(shake), int(shake))
                sy = random.randint(-int(shake), int(shake))
                shake *= 0.9 
                if shake < 1: shake = 0
                
            grid_w, grid_h = len(grid[0]), len(grid)
            ts = min(700 // grid_w, 700 // grid_h) # Auto-scales the graphics as map grows
            ox, oy = (w - grid_w * ts) // 2 + sx, (h - grid_h * ts) // 2 + sy 

            for y in range(grid_h):
                for x in range(grid_w):
                    px, py = ox + x * ts, oy + y * ts
                    if grid[y][x] == 1:
                        pygame.draw.rect(win, (20, 40, 60), (px, py, ts, ts), border_radius=5)
                        pygame.draw.rect(win, (40, 80, 120), (px, py, ts, ts), 2, border_radius=5)
                    elif grid[y][x] == 2:
                        pulse = abs(math.sin(tm*0.005)) * 100
                        d_glow(win, (50, 255, 100), (px+ts//2, py+ts//2), 60 + int(pulse))
                        pygame.draw.rect(win, (50, 255, 100), (px+ts//4, py+ts//4, ts//2, ts//2), border_radius=10)
                    else:
                        if (x+y)%2 == 0:
                            pygame.draw.rect(win, (10, 15, 25), (px, py, ts, ts))
                        else:
                            pygame.draw.rect(win, (12, 18, 30), (px, py, ts, ts))

            for p in reversed(particles):
                p.update()
                p.draw(win)
                if p.life <= 0: particles.remove(p)

            px, py = int(ox + c_pos[0] * ts), int(oy + c_pos[1] * ts)
            d_glow(win, (0, 150, 255), (px+ts//2, py+ts//2), int(ts*1.5))
            pygame.draw.circle(win, (150, 220, 255), (px+ts//2, py+ts//2), ts//3)

            lvl_txt = f2.render(f"STAGE {lvl_idx}/5", 1, (100, 200, 255))
            win.blit(lvl_txt, (20, 20))

            if st == 2:
                t1 = f1.render("LEVEL CLEARED!", 1, (255, 255, 255))
                d_glow(win, (50, 255, 100), (w//2, h//2), 300)
                win.blit(t1, (w//2 - t1.get_width()//2, h//2 - t1.get_height()//2))

        if st == 0:
            t1 = f1.render("ICE GYM MAZE", 1, (255, 255, 255))
            t2 = f2.render("[ STEP ON ANY TILE TO START ]", 1, (0, 255, 200))
            pulse = abs(math.sin(tm*0.003)) * 60
            d_glow(win, (0, 150, 255), (w//2, h//3 + 40), 200 + int(pulse))
            win.blit(t1, (w//2 - t1.get_width()//2, h//3))
            win.blit(t2, (w//2 - t2.get_width()//2, h//2 + 100))
            
        elif st == 3:
            t1 = f1.render("GAUNTLET BEATEN!", 1, (255, 255, 255))
            t2 = f2.render("[ STEP TO RETURN TO MENU ]", 1, (0, 255, 200))
            pulse = abs(math.sin(tm*0.003)) * 60
            d_glow(win, (255, 200, 50), (w//2, h//3 + 40), 200 + int(pulse))
            win.blit(t1, (w//2 - t1.get_width()//2, h//3))
            win.blit(t2, (w//2 - t2.get_width()//2, h//2 + 100))

        pygame.display.update()
        clk.tick(60)

if __name__ == "__main__":
    run()
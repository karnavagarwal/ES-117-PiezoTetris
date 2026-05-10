import pygame
import random
import serial
import sys
import os

pygame.init()
pygame.font.init()
pygame.mixer.init() 

# --- 1. HARDWARE CONNECTION ---
SERIAL_PORT = 'COM9' 
try:
    arduino = serial.Serial(SERIAL_PORT, 9600, timeout=0.01)
    SERIAL_CONNECTED = True
    print(f"Hardware Linked! Listening to Arduino on {SERIAL_PORT}")
except Exception as e: 
    SERIAL_CONNECTED = False
    print("Arduino NOT connected. Falling back to Keyboard controls.")

# --- 2. AUDIO SETUP ---
def load_sound(filename):
    try:
        return pygame.mixer.Sound(os.path.join("sounds", filename))
    except:
        return None

snd_move = load_sound("move.wav")
snd_drop = load_sound("drop.wav")
snd_clear = load_sound("clear.wav")
snd_tetris = load_sound("tetris.wav")
snd_gameover = load_sound("gameover.wav")

def play_sound(sound_obj):
    if sound_obj:
        sound_obj.play()

# --- 3. GLOBALS & CONFIG ---
S_WIDTH, S_HEIGHT = 800, 800  

# ENLARGED & EXPANDED GRID
COLS = 12 # Expanded from 10 to 12
ROWS = 20
BLOCK_SIZE = 35
PLAY_WIDTH = COLS * BLOCK_SIZE    # Now 420px wide
PLAY_HEIGHT = ROWS * BLOCK_SIZE   # 700px tall

TOP_LEFT_X = 50 
TOP_LEFT_Y = 15 

JOULES_PER_STEP = 1.5 

# SHAPE FORMATS
S = [['.....', '.....', '..00.', '.00..', '.....'],
     ['.....', '..0..', '..00.', '...0.', '.....']]
Z = [['.....', '.....', '.00..', '..00.', '.....'],
     ['.....', '..0..', '.00..', '.0...', '.....']]
I = [['..0..', '..0..', '..0..', '..0..', '.....'],
     ['.....', '0000.', '.....', '.....', '.....']]
O = [['.....', '.....', '.00..', '.00..', '.....']]
J = [['.....', '.0...', '.000.', '.....', '.....'],
     ['.....', '..00.', '..0..', '..0..', '.....'],
     ['.....', '.....', '.000.', '...0.', '.....'],
     ['.....', '..0..', '..0..', '.00..', '.....']]
L = [['.....', '...0.', '.000.', '.....', '.....'],
     ['.....', '..0..', '..0..', '..00.', '.....'],
     ['.....', '.....', '.000.', '.0...', '.....'],
     ['.....', '.00..', '..0..', '..0..', '.....']]
T = [['.....', '..0..', '.000.', '.....', '.....'],
     ['.....', '..0..', '..00.', '..0..', '.....'],
     ['.....', '.....', '.000.', '..0..', '.....'],
     ['.....', '..0..', '.00..', '..0..', '.....']]

SHAPES = [S, Z, I, O, J, L, T]
SHAPE_COLORS = [(0, 200, 0), (200, 0, 0), (0, 200, 200), (200, 200, 0), (220, 140, 0), (0, 0, 200), (128, 0, 128)]

class Piece:
    def __init__(self, x, y, shape):
        self.x = x
        self.y = y
        self.shape = shape
        self.color = SHAPE_COLORS[SHAPES.index(shape)]
        self.rotation = 0

# --- LEADERBOARD LOGIC ---
def load_highscores():
    if not os.path.exists("highscores.txt"):
        return []
    scores = []
    with open("highscores.txt", "r") as f:
        for line in f.readlines():
            parts = line.strip().split(',')
            if len(parts) == 3:
                scores.append((parts[0], int(parts[1]), float(parts[2])))
    return sorted(scores, key=lambda x: x[1], reverse=True)

def save_highscore(initials, score, energy):
    scores = load_highscores()
    scores.append((initials, score, energy))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)[:5]
    with open("highscores.txt", "w") as f:
        for s in scores:
            f.write(f"{s[0]},{s[1]},{s[2]}\n")

# --- TETRIS ENGINE ---
def create_grid(locked_pos={}):
    # Updated to generate 12 columns
    grid = [[(0,0,0) for _ in range(COLS)] for _ in range(ROWS)]
    for i in range(len(grid)):
        for j in range(len(grid[i])):
            if (j, i) in locked_pos:
                grid[i][j] = locked_pos[(j,i)]
    return grid

def convert_shape_format(shape):
    positions = []
    format = shape.shape[shape.rotation % len(shape.shape)]
    for i, line in enumerate(format):
        row = list(line)
        for j, column in enumerate(row):
            if column == '0':
                positions.append((shape.x + j, shape.y + i))
    for i, pos in enumerate(positions):
        positions[i] = (pos[0] - 2, pos[1] - 4)
    return positions

def valid_space(shape, grid):
    # Updated to check 12 columns
    accepted_pos = [[(j, i) for j in range(COLS) if grid[i][j] == (0,0,0)] for i in range(ROWS)]
    accepted_pos = [j for sub in accepted_pos for j in sub]
    formatted = convert_shape_format(shape)
    for pos in formatted:
        if pos not in accepted_pos:
            if pos[1] > -1:
                return False
    return True

def check_lost(positions):
    for pos in positions:
        x, y = pos
        if y < 1:
            return True
    return False

def get_shape():
    # Spawn piece at x=6 to center it in the new 12-column grid
    return Piece(6, 0, random.choice(SHAPES))

def draw_grid(surface, grid):
    for i in range(len(grid)):
        pygame.draw.line(surface, (40, 40, 50), (TOP_LEFT_X, TOP_LEFT_Y + i*BLOCK_SIZE), (TOP_LEFT_X + PLAY_WIDTH, TOP_LEFT_Y + i*BLOCK_SIZE))
        for j in range(len(grid[i])):
            pygame.draw.line(surface, (40, 40, 50), (TOP_LEFT_X + j*BLOCK_SIZE, TOP_LEFT_Y), (TOP_LEFT_X + j*BLOCK_SIZE, TOP_LEFT_Y + PLAY_HEIGHT))

def clear_rows(grid, locked):
    inc = 0
    for i in range(len(grid)-1, -1, -1):
        row = grid[i]
        if (0,0,0) not in row:
            inc += 1
            for j in range(len(row)):
                try:
                    del locked[(j,i)]
                except KeyError:
                    continue
        elif inc > 0:
            for j in range(len(row)):
                if (j, i) in locked:
                    locked[(j, i + inc)] = locked.pop((j, i))
    return inc

def draw_3d_block(surface, color, x, y, size):
    r, g, b = color
    lighter = (min(r + 70, 255), min(g + 70, 255), min(b + 70, 255))
    darker = (max(r - 70, 0), max(g - 70, 0), max(b - 70, 0))
    bevel = 4 
    pygame.draw.rect(surface, color, (x, y, size, size))
    pygame.draw.polygon(surface, lighter, [(x, y), (x + size, y), (x + size - bevel, y + bevel), (x + bevel, y + bevel)])
    pygame.draw.polygon(surface, lighter, [(x, y), (x + bevel, y + bevel), (x + bevel, y + size - bevel), (x, y + size)])
    pygame.draw.polygon(surface, darker, [(x, y + size), (x + size, y + size), (x + size - bevel, y + size - bevel), (x + bevel, y + size - bevel)])
    pygame.draw.polygon(surface, darker, [(x + size, y), (x + size, y + size), (x + size - bevel, y + size - bevel), (x + size - bevel, y + bevel)])

def draw_next_shapes(shapes, surface):
    # Dropped the font size just slightly to fit the gap perfectly
    font = pygame.font.SysFont('comicsans', 35, bold=True)
    
    # Split the long phrase into two stacked lines
    line1 = font.render('BLOCKS', 1, (255,255,255))
    line2 = font.render('UP AHEAD', 1, (255,255,255))
    
    # Positioned nicely in the lower right
    sx = TOP_LEFT_X + PLAY_WIDTH + 50
    sy = TOP_LEFT_Y + 280
    
    # Draw both lines
    surface.blit(line1, (sx, sy))
    surface.blit(line2, (sx, sy + 35)) 
    
    preview_size = 30
    for k, shape in enumerate(shapes):
        format = shape.shape[shape.rotation % len(shape.shape)]
        for i, line in enumerate(format):
            row = list(line)
            for j, column in enumerate(row):
                if column == '0':
                    # Shifted the blocks down to 'sy + 90' to make room for the two lines of text
                    draw_3d_block(surface, shape.color, sx + 20 + j*preview_size, sy + 90 + (k*5 + i)*preview_size, preview_size)
def get_ghost_piece(current_piece, grid):
    ghost = Piece(current_piece.x, current_piece.y, current_piece.shape)
    ghost.rotation = current_piece.rotation
    ghost.color = current_piece.color
    while valid_space(ghost, grid):
        ghost.y += 1
    ghost.y -= 1 
    return ghost

def draw_window(surface, grid, score, energy, current_speed):
    base_speed = 0.35
    speed_diff = max(0, base_speed - current_speed)
    red_intensity = min(120, int(speed_diff * 400))
    bg_color = (15 + red_intensity, 15, 20)
    
    surface.fill(bg_color) 
    
    font_title = pygame.font.SysFont('comicsans', 50, bold=True)
    font_score = pygame.font.SysFont('comicsans', 60, bold=True)
    
    score_label = font_title.render('SCORE', 1, (255, 255, 255))
    score_val = font_score.render(str(score), 1, (255, 215, 0))
    
    # Score positioned in the upper right
    sx = TOP_LEFT_X + PLAY_WIDTH + 60
    sy = TOP_LEFT_Y + 80
    surface.blit(score_label, (sx, sy))
    surface.blit(score_val, (sx, sy + 50))

    for i in range(len(grid)):
        for j in range(len(grid[i])):
            if grid[i][j] != (0, 0, 0): 
                draw_3d_block(surface, grid[i][j], TOP_LEFT_X + j*BLOCK_SIZE, TOP_LEFT_Y + i*BLOCK_SIZE, BLOCK_SIZE)

    pygame.draw.rect(surface, (100, 100, 150), (TOP_LEFT_X, TOP_LEFT_Y, PLAY_WIDTH, PLAY_HEIGHT), 3)
    draw_grid(surface, grid)

# --- MASTER EVENT LOOP ---
def main():
    clock = pygame.time.Clock()
    win = pygame.display.set_mode((S_WIDTH, S_HEIGHT), pygame.NOFRAME)
    pygame.display.set_caption('Piezo Footstep Tetris')
    pygame.key.set_repeat(200, 50) 
    
    state = "ATTRACT" 
    run = True
    
    locked_positions = {}
    grid = create_grid(locked_positions)
    change_piece = False
    current_piece = get_shape()
    next_pieces = [get_shape(), get_shape(), get_shape()] 
    fall_time = 0
    fall_speed = 0.35 
    score = 0
    energy = 0.0 
    
    floating_texts = [] 
    countdown_timer = 0
    countdown_val = 3
    pygame.event.clear()

    while run:
        action = None 
        
        # Hardware Input
        if SERIAL_CONNECTED and arduino.in_waiting > 0:
            try:
                command = arduino.readline().decode('utf-8').strip()
                if state == "ATTRACT": action = "START"
                elif command == "A": action = "LEFT"
                elif command == "D": action = "RIGHT"
                elif command == "W": action = "ROTATE"
                elif command == "S": action = "DROP"
            except UnicodeDecodeError: pass

        # Keyboard Input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.display.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if state == "ATTRACT": action = "START"
                elif event.key == pygame.K_a: action = "LEFT"
                elif event.key == pygame.K_d: action = "RIGHT"
                elif event.key == pygame.K_w: action = "ROTATE"
                elif event.key == pygame.K_s: action = "DROP"

        if state == "ATTRACT":
            win.fill((15, 15, 20))
            font_title = pygame.font.SysFont('comicsans', 80, bold=True)
            title = font_title.render('PIEZO TETRIS', 1, (255, 255, 255))
            win.blit(title, (S_WIDTH/2 - title.get_width()/2, 150))
            
            font_flash = pygame.font.SysFont('comicsans', 40)
            if pygame.time.get_ticks() % 1000 < 500:
                prompt = font_flash.render('STEP ON ANY TILE TO START', 1, (0, 255, 0))
                win.blit(prompt, (S_WIDTH/2 - prompt.get_width()/2, 400))
            
            scores = load_highscores()
            if scores:
                top_text = font_flash.render(f'TOP SCORE: {scores[0][0]} - {scores[0][1]}', 1, (255, 215, 0))
                win.blit(top_text, (S_WIDTH/2 - top_text.get_width()/2, 600))
                
            pygame.display.update()
            
            if action: 
                locked_positions = {}
                grid = create_grid(locked_positions)
                current_piece = get_shape()
                next_pieces = [get_shape(), get_shape(), get_shape()] 
                score = 0
                energy = 0.0
                fall_speed = 0.35
                floating_texts.clear()
                state = "COUNTDOWN"
                countdown_timer = pygame.time.get_ticks()
                countdown_val = 3
                play_sound(snd_move)

        elif state == "COUNTDOWN":
            win.fill((15, 15, 20))
            draw_window(win, grid, score, energy, fall_speed) 
            
            font_count = pygame.font.SysFont('comicsans', 120, bold=True)
            text = str(countdown_val) if countdown_val > 0 else "GO!"
            color = (255, 0, 0) if countdown_val > 0 else (0, 255, 0)
            
            count_render = font_count.render(text, 1, color)
            # Centered against the expanded play width
            win.blit(count_render, (TOP_LEFT_X + PLAY_WIDTH/2 - count_render.get_width()/2, S_HEIGHT/2 - 100))
            pygame.display.update()
            
            if pygame.time.get_ticks() - countdown_timer > 1000:
                countdown_timer = pygame.time.get_ticks()
                countdown_val -= 1
                if countdown_val < 0:
                    state = "PLAYING"
                    
        elif state == "PLAYING":
            grid = create_grid(locked_positions)
            fall_time += clock.get_rawtime()

            if fall_time / 1000 >= fall_speed:
                fall_time = 0
                current_piece.y += 1
                if not (valid_space(current_piece, grid)) and current_piece.y > 0:
                    current_piece.y -= 1
                    change_piece = True

            if action:
                energy += JOULES_PER_STEP 

            if action == "LEFT":
                current_piece.x -= 1
                if not(valid_space(current_piece, grid)): current_piece.x += 1
                play_sound(snd_move)
            elif action == "RIGHT":
                current_piece.x += 1
                if not(valid_space(current_piece, grid)): current_piece.x -= 1
                play_sound(snd_move)
            elif action == "ROTATE":
                current_piece.rotation += 1
                if not(valid_space(current_piece, grid)): current_piece.rotation -= 1
                play_sound(snd_move)
            elif action == "DROP":
                current_piece.y += 1
                if not(valid_space(current_piece, grid)): current_piece.y -= 1
                play_sound(snd_drop)

            ghost_piece = get_ghost_piece(current_piece, grid)

            shape_pos = convert_shape_format(current_piece)
            for i in range(len(shape_pos)):
                x, y = shape_pos[i]
                if y > -1:
                    grid[y][x] = current_piece.color

            if change_piece:
                for pos in shape_pos:
                    p = (pos[0], pos[1])
                    locked_positions[p] = current_piece.color
                
                current_piece = next_pieces.pop(0)
                next_pieces.append(get_shape())
                change_piece = False
                
                cleared = clear_rows(grid, locked_positions)
                if cleared > 0:
                    score += cleared * 10 
                    if cleared == 1:
                        play_sound(snd_clear)
                    elif cleared == 2:
                        play_sound(snd_clear)
                        floating_texts.append({"text": "DOUBLE!", "y": TOP_LEFT_Y + 200, "alpha": 255})
                    elif cleared == 3:
                        play_sound(snd_clear)
                        floating_texts.append({"text": "TRIPLE!!", "y": TOP_LEFT_Y + 200, "alpha": 255})
                    elif cleared >= 4:
                        play_sound(snd_tetris)
                        floating_texts.append({"text": "TETRIS!!!", "y": TOP_LEFT_Y + 200, "alpha": 255})
                    
                    if fall_speed > 0.15:
                        fall_speed -= 0.02 

            draw_window(win, grid, score, energy, fall_speed)

            ghost_pos = convert_shape_format(ghost_piece)
            for i in range(len(ghost_pos)):
                x, y = ghost_pos[i]
                if y > -1:
                    if (x, y) not in shape_pos:
                        pygame.draw.rect(win, ghost_piece.color, (TOP_LEFT_X + x*BLOCK_SIZE, TOP_LEFT_Y + y*BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE), 2)

            font_float = pygame.font.SysFont('comicsans', 50, bold=True)
            for ft in floating_texts[:]: 
                text_surface = font_float.render(ft["text"], 1, (255, 255, 0))
                text_surface.set_alpha(ft["alpha"])
                win.blit(text_surface, (TOP_LEFT_X + PLAY_WIDTH/2 - text_surface.get_width()/2, ft["y"]))
                ft["y"] -= 2 
                ft["alpha"] -= 5 
                if ft["alpha"] <= 0:
                    floating_texts.remove(ft)

            draw_next_shapes(next_pieces, win)
            pygame.display.update()

            if check_lost(locked_positions):
                state = "GAMEOVER"
                gameover_timer = pygame.time.get_ticks()
                play_sound(snd_gameover)

        elif state == "GAMEOVER":
            win.fill((0,0,0))
            font = pygame.font.SysFont('comicsans', 80, bold=True)
            label = font.render('GAME OVER', 1, (255,0,0))
            win.blit(label, (S_WIDTH/2 - label.get_width()/2, S_HEIGHT/2 - label.get_height()/2))
            pygame.display.update()
            
            if pygame.time.get_ticks() - gameover_timer > 2000:
                scores = load_highscores()
                if len(scores) < 5 or score > scores[-1][1]:
                    state = "LEADERBOARD"
                    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    char_idx = 0
                    initials = ""
                else:
                    state = "ATTRACT" 

        elif state == "LEADERBOARD":
            win.fill((20, 20, 30))
            font_big = pygame.font.SysFont('comicsans', 50, bold=True)
            font_med = pygame.font.SysFont('comicsans', 40)
            font_small = pygame.font.SysFont('comicsans', 25)

            title = font_big.render("NEW HIGH SCORE!", 1, (255, 215, 0))
            win.blit(title, (S_WIDTH/2 - title.get_width()/2, 100))

            stat_text = font_med.render(f"Score: {score}", 1, (255, 255, 255))
            win.blit(stat_text, (S_WIDTH/2 - stat_text.get_width()/2, 200))

            inst_text = font_small.render("Step LEFT/RIGHT to cycle, ROTATE to select", 1, (150, 150, 150))
            win.blit(inst_text, (S_WIDTH/2 - inst_text.get_width()/2, 500))

            display_str = initials + alphabet[char_idx]
            while len(display_str) < 3:
                display_str += "_"

            for i, char in enumerate(display_str):
                color = (255, 255, 255) if i < len(initials) else (0, 255, 0)
                char_render = font_big.render(char, 1, color)
                win.blit(char_render, (S_WIDTH/2 - 60 + (i * 50), 350))

            pygame.display.update()

            if action == "LEFT":
                char_idx = (char_idx - 1) % 26
                play_sound(snd_move)
            elif action == "RIGHT":
                char_idx = (char_idx + 1) % 26
                play_sound(snd_move)
            elif action == "DROP" or action == "ROTATE": 
                initials += alphabet[char_idx]
                char_idx = 0
                play_sound(snd_drop)
                if len(initials) == 3:
                    save_highscore(initials, score, energy)
                    run = False
            
            clock.tick(15) 
            continue 
            
        clock.tick(60) 

if __name__ == "__main__":
    main()

if SERIAL_CONNECTED:
    arduino.close()
pygame.quit()
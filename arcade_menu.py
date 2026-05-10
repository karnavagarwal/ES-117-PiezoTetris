import pygame
import serial
import sys
import os
import subprocess

pygame.init()
pygame.font.init()

# --- 1. HARDWARE CONNECTION ---
SERIAL_PORT = 'COM9' 
try:
    arduino = serial.Serial(SERIAL_PORT, 9600, timeout=0.01)
    SERIAL_CONNECTED = True
    print(f"Arcade Hub Linked! Listening to Arduino on {SERIAL_PORT}")
except Exception as e: 
    SERIAL_CONNECTED = False
    print("Arduino NOT connected. Menu using Keyboard controls (A, D, S).")

# --- 2. GLOBALS & CONFIG ---
S_WIDTH, S_HEIGHT = 800, 800  
win = pygame.display.set_mode((S_WIDTH, S_HEIGHT), pygame.NOFRAME)
pygame.display.set_caption('Arcade Master Menu')

# Define the Games available in the OS
# Define the Games available in the OS
# Define the Games available in the OS
# Define the Games available in the OS
GAMES = [
    {
        "name": "PIEZO TETRIS",
        "desc": "Classic drop puzzle.",
        "file": "tetris_game.py", 
        "color": (200, 50, 50) 
    },
    {
        "name": "NEON X-O",
        "desc": "Tic-Tac-Toe showdown.",
        "file": "piezo_X_O.py",
        "color": (150, 50, 255) 
    },
    {
        "name": "ICE GYM MAZE",
        "desc": "Slide to the goal.",
        "file": "piezo_maze.py",
        "color": (0, 150, 255) 
    }
]
def draw_menu(surface, selected_idx):
    surface.fill((15, 15, 20))
    
    font_title = pygame.font.SysFont('comicsans', 70, bold=True)
    title = font_title.render('ARCADE SELECTION', 1, (255, 255, 255))
    surface.blit(title, (S_WIDTH//2 - title.get_width()//2, 80))

    font_inst = pygame.font.SysFont('comicsans', 30)
    inst = font_inst.render('Step LEFT / RIGHT to browse. UP to play.', 1, (150, 150, 150))
    surface.blit(inst, (S_WIDTH//2 - inst.get_width()//2, 160))

    card_width = 220
    card_height = 300
    spacing = 40
    total_width = (card_width * len(GAMES)) + (spacing * (len(GAMES) - 1))
    start_x = (S_WIDTH - total_width) // 2
    y_pos = 300

    for i, game in enumerate(GAMES):
        x_pos = start_x + i * (card_width + spacing)
        
        if i == selected_idx:
            pygame.draw.rect(surface, (255, 215, 0), (x_pos-5, y_pos-5, card_width+10, card_height+10), 0, 15)
            pygame.draw.rect(surface, game["color"], (x_pos, y_pos, card_width, card_height), 0, 10)
        else:
            dim_color = (max(0, game["color"][0]-100), max(0, game["color"][1]-100), max(0, game["color"][2]-100))
            pygame.draw.rect(surface, dim_color, (x_pos, y_pos, card_width, card_height), 0, 10)

        font_card = pygame.font.SysFont('comicsans', 35, bold=True)
        name_text = font_card.render(game["name"], 1, (255, 255, 255))
        
        words = game["name"].split(" ")
        if len(words) > 1:
            line1 = font_card.render(words[0], 1, (255,255,255))
            line2 = font_card.render(" ".join(words[1:]), 1, (255,255,255))
            surface.blit(line1, (x_pos + card_width//2 - line1.get_width()//2, y_pos + 40))
            surface.blit(line2, (x_pos + card_width//2 - line2.get_width()//2, y_pos + 80))
        else:
            surface.blit(name_text, (x_pos + card_width//2 - name_text.get_width()//2, y_pos + 60))

        font_desc = pygame.font.SysFont('comicsans', 20)
        desc_text = font_desc.render(game["desc"], 1, (200, 200, 200))
        surface.blit(desc_text, (x_pos + card_width//2 - desc_text.get_width()//2, y_pos + card_height - 50))

    pygame.display.update()

def launch_game(game_file):
    global arduino, SERIAL_CONNECTED
    
    if game_file and os.path.exists(game_file):
        # 1. Release the Arduino port
        if SERIAL_CONNECTED:
            arduino.close()
            
        # 2. Write the selected game to the handoff file for the .bat script
        with open("next_game.txt", "w") as f:
            f.write(game_file)
            
        # 3. Shut down graphics and audio
        pygame.quit()
        
        # 4. Cleanly kill the menu script so the .bat file can take over
        sys.exit()
    else:
        print(f"Cannot find game file: {game_file}")
        
def main():
    clock = pygame.time.Clock()
    selected_idx = 0
    run = True

    button_cooldowns = {"A": 0, "D": 0, "W": 0, "S": 0}
    last_action_time = 0
    DEBOUNCE_COOLDOWN = 300  
    CROSSTALK_COOLDOWN = 150 

    while run:
        action = None
        current_time = pygame.time.get_ticks()

        # Hardware Input
        # Hardware Input
        if SERIAL_CONNECTED and arduino.in_waiting > 0:
            raw_lines = arduino.readlines() 
            for raw_line in raw_lines:
                try:
                    command = raw_line.decode('utf-8').strip()
                    if command in ["A", "D", "W", "S"]:
                        if current_time - button_cooldowns[command] > DEBOUNCE_COOLDOWN and current_time - last_action_time > CROSSTALK_COOLDOWN:
                            if command == "A": action = "LEFT"
                            elif command == "D": action = "RIGHT"
                            elif command == "W": action = "SELECT" # <-- Isolated to W
                            
                            button_cooldowns[command] = current_time
                            last_action_time = current_time
                            break 
                except UnicodeDecodeError: 
                    pass

        # Keyboard Input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_a: action = "LEFT"
                elif event.key == pygame.K_d: action = "RIGHT"
                elif event.key == pygame.K_w: action = "SELECT" # <-- Isolated to W
                elif event.key == pygame.K_ESCAPE: run = False

        # Keyboard Input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_a: action = "LEFT"
                elif event.key == pygame.K_d: action = "RIGHT"
                elif event.key == pygame.K_s or event.key == pygame.K_w: action = "SELECT"
                elif event.key == pygame.K_ESCAPE: run = False

        # Apply Menu Logic
        if action == "LEFT":
            selected_idx = (selected_idx - 1) % len(GAMES)
        elif action == "RIGHT":
            selected_idx = (selected_idx + 1) % len(GAMES)
        elif action == "SELECT":
            launch_game(GAMES[selected_idx]["file"])
            # Reset hardware timers upon returning to menu to prevent double-clicking
            last_action_time = pygame.time.get_ticks() 

        draw_menu(win, selected_idx)
        clock.tick(30) 

    if SERIAL_CONNECTED:
        arduino.close()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
import subprocess
import sys
import os

# Lock onto the folder this script is inside
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# THE FIX: Create a text file to catch all the 'print()' statements so the ghost script doesn't panic
log_file = open("arcade_log.txt", "w")

while True:
    if os.path.exists("next_game.txt"):
        os.remove("next_game.txt")

    # Run the menu, and route all prints and errors into the log file
    subprocess.run([sys.executable, "arcade_menu.py"], stdout=log_file, stderr=log_file)

    if not os.path.exists("next_game.txt"):
        break

    with open("next_game.txt", "r") as f:
        game_script = f.read().strip()

    # Run the game, routing its prints to the log file too
    subprocess.run([sys.executable, game_script], stdout=log_file, stderr=log_file)
    
log_file.close()
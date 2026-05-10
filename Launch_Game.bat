@echo off
:: Change directory to where the game is located so it can find the sounds folder
cd /d "D:\PiezoTetris"

:: Launch the game using pythonw (which runs without a console window)
start "" pythonw tetris_game.py
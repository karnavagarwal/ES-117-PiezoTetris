@echo off
cd /d "D:\PiezoTetris"

:ARCADE_LOOP
if exist next_game.txt del next_game.txt

:: Start menu and log any menu errors
python arcade_menu.py >> arcade_log.txt 2>&1

if not exist next_game.txt exit

set /p GAME_SCRIPT=<next_game.txt

:: Give Windows 1 second to fully release the graphics, audio, and COM port drivers
timeout /t 1 /nobreak >nul

:: Log exactly what script the batch file is trying to open
echo [SYSTEM] Attempting to launch: "%GAME_SCRIPT%" >> arcade_log.txt

:: Run Tetris and trap ANY crash errors into the log file
python %GAME_SCRIPT% >> arcade_log.txt 2>&1

:: Log that the game finished or crashed
echo [SYSTEM] Game closed or crashed. Returning to menu... >> arcade_log.txt

goto ARCADE_LOOP
@echo off
chcp 65001 >nul
title 脏话达咩🙅‍♀️ - 一键构建脚本

echo =======================================================
echo          脏话达咩🙅‍♀️ - 一键打包与资源拷贝工具
echo =======================================================
echo.

echo [1/4] 检查依赖...
python -m pip install pyinstaller sherpa-onnx numpy sounddevice PyQt6 pygame-ce keyboard Pillow huggingface_hub

echo.
echo [1.5/4] 生成图标文件 (PNG -> ICO)...
python -c "from PIL import Image; img=Image.open('icon.png').convert('RGBA'); img.save('app_icon.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])"

echo.
echo [2/4] 清理旧目录...
taskkill /F /IM DesktopPunisher.exe /T 2>nul
if exist "dist\DesktopPunisher" rd /s /q "dist\DesktopPunisher"
if exist "build" rd /s /q "build"

echo.
echo [3/4] 开始 PyInstaller 打包...
pyinstaller --name DesktopPunisher --noconfirm --clean --collect-all sherpa_onnx --noconsole --icon=app_icon.ico main.py

echo.
echo [4/4] 拷贝静态资源目录 (model, memes, sounds, words.txt)...
xcopy "model" "dist\DesktopPunisher\model\" /E /I /Y /Q
xcopy "memes" "dist\DesktopPunisher\memes\" /E /I /Y /Q
xcopy "sounds" "dist\DesktopPunisher\sounds\" /E /I /Y /Q
copy /Y "words.txt" "dist\DesktopPunisher\"
copy /Y "icon.png" "dist\DesktopPunisher\"
copy /Y "config.json" "dist\DesktopPunisher\"

echo.
echo =======================================================
echo ✅ 所有构建任务已完成！ 
echo.
echo 最终产物位置: %CD%\dist\DesktopPunisher
echo 您现在可以将该整个文件夹打包发给您的朋友。
echo =======================================================
pause

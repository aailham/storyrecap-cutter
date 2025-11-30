#!/bin/bash

# Activate venv
source ./venv/bin/activate

# Get path to customtkinter
CTK_PATH=$(python3 -c "import customtkinter; print(customtkinter.__path__[0])")
TKDND_PATH=$(python3 -c "import tkinterdnd2; print(tkinterdnd2.__path__[0])")

echo "CustomTkinter path: $CTK_PATH"
echo "TkinterDnD path: $TKDND_PATH"

# Build the app
# --noconfirm: overwrite existing build
# --onedir: create a directory (faster startup than onefile for GUI apps on macOS)
# --windowed: no terminal window
# --name: App name
# --add-data: Include CustomTkinter theme/json files
# --add-data: Include TkinterDnD library files
# --hidden-import: Ensure PIL.Image is available (used by CTk)

pyinstaller --noconfirm --onedir --windowed \
    --name "StoryRecap Cutter" \
    --add-data "$CTK_PATH:customtkinter/" \
    --add-data "$TKDND_PATH:tkinterdnd2/" \
    --hidden-import "PIL._tkinter_finder" \
    --hidden-import "tkinterdnd2" \
    --icon "app_icon.icns" \
    --copy-metadata "imageio" \
    --copy-metadata "moviepy" \
    --copy-metadata "google-generativeai" \
    --copy-metadata "google-api-core" \
    main.py

echo "Build complete! App is in dist/StoryRecap Cutter.app"

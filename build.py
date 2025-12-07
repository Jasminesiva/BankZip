import PyInstaller.__main__
import os
import shutil

# Clean previous builds
if os.path.exists("build"):
    shutil.rmtree("build")
if os.path.exists("dist"):
    shutil.rmtree("dist")

# Define build options
options = [
    'main.py',                      # Entry point
    '--name=BankZip',               # Name of the executable
    '--onefile',                    # Create a single executable
    '--windowed',                   # No console window (GUI mode)
    '--clean',                      # Clean cache
    '--add-data=backend;backend',   # Include backend package
    '--add-data=gui;gui',           # Include gui package
    '--add-data=utils;utils',       # Include utils package
    # '--icon=icon.ico',            # Icon file (if available)
    '--collect-all=customtkinter',  # Collect customtkinter resources
    '--collect-all=pdfplumber',     # Collect pdfplumber resources
    # Exclude unnecessary modules to save size (optional)
    # '--exclude-module=tkinter',   # (Do not exclude tkinter if using it via customtkinter)
]

print("Starting Build Process...")
PyInstaller.__main__.run(options)
print("Build Complete. Check 'dist' folder.")

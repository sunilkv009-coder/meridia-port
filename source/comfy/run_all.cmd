@echo off
set PYTHONIOENCODING=utf-8
py "%~dp0comfy_images.py" > "%~dp0images.log" 2>&1
py "%~dp0comfy_models.py" queue > "%~dp0models.log" 2>&1

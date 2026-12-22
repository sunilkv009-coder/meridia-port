@echo off
set PYTHONIOENCODING=utf-8
py -u "%~dp0comfy_images4.py" > "%~dp0images4.log" 2>&1
py -u "%~dp0comfy_models4.py" queue > "%~dp0models4.log" 2>&1

@echo off
set PYTHONIOENCODING=utf-8
py -u "%~dp0comfy_images3.py" > "%~dp0images3.log" 2>&1
py -u "%~dp0comfy_models3.py" queue > "%~dp0models3.log" 2>&1

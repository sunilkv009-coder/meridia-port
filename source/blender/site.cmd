@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
set H=E:\port_demo\source\blender
%B% -b --factory-startup -t 10 --python-exit-code 1 --python %H%\site_kit.py -- E:\port_demo\art > E:\port_demo\art\site.log 2>&1
if errorlevel 1 (echo SITE_FAIL>>E:\port_demo\art\site.log & exit /b)
%B% -b E:\port_demo\art\site_kit.blend -t 10 --python %H%\site_preview.py -- %* > E:\port_demo\art\site_prev.log 2>&1
echo ALLDONE>>E:\port_demo\art\site_prev.log

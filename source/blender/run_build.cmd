@echo off
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -t 10 --python-exit-code 1 --python E:\port_demo\source\blender\build_port.py -- E:\port_demo\art > E:\port_demo\art\build.log 2> E:\port_demo\art\build.err

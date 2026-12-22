@echo off
set PYTHONIOENCODING=utf-8
cd /d E:\port_demo\source\unreal
for %%s in (%*) do (py -u mcp.py py %%s.py > %%s.log 2>&1 & echo DONE >> %%s.log)

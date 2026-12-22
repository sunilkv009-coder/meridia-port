@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File E:\port_demo\source\ue56\noadmin.ps1
set X=E:\port_demo\MeridiaPort\Windows\PortBuild.exe
start "" /wait "%X%" -RenderOffscreen -ResX=7680 -ResY=4320 -ForceRes -unattended -nosound -NoVSync -PortAuto -PortShotDir=E:\port_demo\art\noadmin\slow
start "" /wait "%X%" -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosound -NoVSync -noraytracing -PortShots -PortShotDir=E:\port_demo\art\noadmin\low
echo DONE > E:\port_demo\art\noadmin\all.txt

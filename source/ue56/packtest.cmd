@echo off
rd /s /q E:\port_demo\art\packtest 2>nul
start "" /wait "E:\port_demo\MeridiaPort\Windows\PortBuild.exe" -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosound -NoVSync -PortShots -PortShotDir=E:\port_demo\art\packtest
start "" /wait "E:\port_demo\MeridiaPort\Windows\PortBuild.exe" -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosound -PortKeys -PortShotDir=E:\port_demo\art\packtest
echo DONE > E:\port_demo\art\packtest\done.txt

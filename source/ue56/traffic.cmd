@echo off
call E:\port_demo\source\ue56\run.cmd "k_traffic" RenderOffscreen
rd /s /q E:\port_demo\art\keytest 2>nul
start "" /wait "E:\epic games\UE_5.6\Engine\Binaries\Win64\UnrealEditor.exe" E:\port_demo\PortBuild56\PortBuild.uproject /Game/Port/Maps/L_Port -game -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosplash -nosound -PortTraffic -PortShotDir=E:\port_demo\art\keytest
call E:\port_demo\source\ue56\keys.cmd
echo DONE > E:\port_demo\art\keytest\done.txt

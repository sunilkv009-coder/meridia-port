@echo off
start "" /belownormal /wait "E:\epic games\UE_5.6\Engine\Binaries\Win64\UnrealEditor.exe" "E:\port_demo\PortBuild56\PortBuild.uproject" /Game/Port/Maps/L_Port -game -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosplash -nosound -NoVSync -PortShots %1 -abslog=E:\port_demo\PortBuild56\Saved\Logs\shots.log

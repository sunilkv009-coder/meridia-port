@echo off
set S=E:\port_demo\PortBuild56\Saved
call E:\port_demo\source\ue56\pass.cmd "%~1"
copy /y %S%\Logs\shots.log %S%\Logs\shots36.log
call E:\port_demo\source\ue56\shots.cmd -PortClose
start "" /belownormal /wait "E:\epic games\UE_5.6\Engine\Binaries\Win64\UnrealEditor.exe" "E:\port_demo\PortBuild56\PortBuild.uproject" /Game/Port/Maps/L_Port -game -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosplash -nosound -PortKeys -abslog=%S%\Logs\keys.log
echo FULLDONE >> E:\port_demo\source\ue56\all.log

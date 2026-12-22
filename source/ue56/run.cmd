@echo off
set PORT_STAGES=%~1
if exist E:\port_demo\source\ue56\run.log del E:\port_demo\source\ue56\run.log
start "" /belownormal /wait "E:\epic games\UE_5.6\Engine\Binaries\Win64\UnrealEditor.exe" "E:\port_demo\PortBuild56\PortBuild.uproject" -ExecutePythonScript=E:\port_demo\source\ue56\run.py -%2 -unattended -nosplash -nosound -abslog=E:\port_demo\PortBuild56\Saved\Logs\build.log

@echo off
rem usage: start_editor.cmd nullrhi ^| RenderOffscreen
start "" /belownormal "E:\epic games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "E:\port_demo\PortBuild\PortBuild.uproject" -%1 -ResX=1600 -ResY=900 -unattended -nosplash -nosound -ModelContextProtocolStartServer -ModelContextProtocolPort=8000 -abslog=E:\port_demo\PortBuild\Saved\Logs\%1.log

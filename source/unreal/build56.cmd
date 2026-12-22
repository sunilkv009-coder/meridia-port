@echo off
call "E:\epic games\UE_5.6\Engine\Build\BatchFiles\Build.bat" PortBuildEditor Win64 Development -Project=E:\port_demo\PortBuild56\PortBuild.uproject -WaitMutex -NoHotReload > E:\port_demo\source\unreal\build56.log 2>&1
echo EXIT %ERRORLEVEL% >> E:\port_demo\source\unreal\build56.log

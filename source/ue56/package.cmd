@echo off
call "E:\epic games\UE_5.6\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project=E:\port_demo\PortBuild56\PortBuild.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -nodebuginfo -archive -archivedirectory=E:\port_demo\MeridiaPort -applocaldirectory="E:/epic games/UE_5.6/Engine/Binaries/ThirdParty/AppLocalDependencies" -utf8output -unattended > E:\port_demo\source\ue56\package.log 2>&1
echo PACKAGE EXIT %ERRORLEVEL% >> E:\port_demo\source\ue56\package.log

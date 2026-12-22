@echo off
rem Leaves out engine plugins the app does not use, only while packaging, so the exe stays under GitHub's 100 MB limit
copy /y E:\port_demo\PortBuild56\PortBuild.uproject E:\port_demo\PortBuild56\PortBuild.uproject.keep >nul
powershell -NoProfile -Command "$j=Get-Content 'E:\port_demo\PortBuild56\PortBuild.uproject' -Raw | ConvertFrom-Json; $j | Add-Member -Force DisableEnginePluginsByDefault $true; [IO.File]::WriteAllText('E:\port_demo\PortBuild56\PortBuild.uproject',($j | ConvertTo-Json -Depth 6))"
call "E:\epic games\UE_5.6\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project=E:\port_demo\PortBuild56\PortBuild.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -nodebuginfo -archive -archivedirectory=E:\port_demo\MeridiaPort -applocaldirectory="E:/epic games/UE_5.6/Engine/Binaries/ThirdParty/AppLocalDependencies" -utf8output -unattended > E:\port_demo\source\ue56\package.log 2>&1
set RC=%ERRORLEVEL%
move /y E:\port_demo\PortBuild56\PortBuild.uproject.keep E:\port_demo\PortBuild56\PortBuild.uproject >nul
echo PACKAGE EXIT %RC% >> E:\port_demo\source\ue56\package.log

@echo off
set R=E:\port_demo\source\ue56
del %R%\all.log 2>nul
for %%s in (%~1) do (
 call %R%\run.cmd "%%s" RenderOffscreen
 type %R%\run.log >> %R%\all.log
)
rd /s /q E:\port_demo\PortBuild56\Saved\PortShots 2>nul
call %R%\shots.cmd %2
echo ALLDONE >> %R%\all.log

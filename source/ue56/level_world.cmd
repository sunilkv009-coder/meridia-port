@echo off
call E:\port_demo\source\ue56\run.cmd "d_level" RenderOffscreen
copy /y E:\port_demo\source\ue56\run.log E:\port_demo\source\ue56\run_level.log
call E:\port_demo\source\ue56\run.cmd "e_world" RenderOffscreen

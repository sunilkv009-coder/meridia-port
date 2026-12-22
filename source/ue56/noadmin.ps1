# Runs the packaged app with a basic-user (non-admin) token from a plain user folder and records what it touches
$src="$env:LOCALAPPDATA\Temp\meridia_parts\MeridiaPort"; $t="$env:LOCALAPPDATA\Temp\meridia_noadmin"; $o='E:\port_demo\art\noadmin'
Remove-Item $t,$o -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $o | Out-Null; Copy-Item $src $t -Recurse
$exe="$t\PortBuild.exe"
foreach($e in $exe,"$t\PortBuild\Binaries\Win64\PortBuild-Win64-Shipping.exe"){ $b=[Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($e)); $m=[regex]::Match($b,'requestedExecutionLevel[^>]*'); "manifest $(Split-Path $e -Leaf): $($m.Value)" | Add-Content "$o\result.txt" }
$before=Get-Date
runas /trustlevel:0x20000 "$exe -RenderOffscreen -ResX=1920 -ResY=1080 -ForceRes -unattended -nosound -PortKeys -PortShotDir=$t\out" | Out-Null
$p=$null; for($i=0;$i -lt 40 -and -not $p;$i++){ Start-Sleep 1; $p=Get-Process PortBuild-Win64-Shipping -ErrorAction SilentlyContinue | Select -First 1 }
if(-not $p){ "app did not start" | Add-Content "$o\result.txt"; exit }
Start-Sleep 8
Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;public class Tok{[DllImport("advapi32")]static extern bool OpenProcessToken(IntPtr p,uint a,out IntPtr t);[DllImport("advapi32")]static extern bool DuplicateToken(IntPtr t,int l,out IntPtr d);[DllImport("advapi32")]static extern bool CheckTokenMembership(IntPtr t,byte[] s,out bool m);public static string Admin(IntPtr p){IntPtr t,d;if(!OpenProcessToken(p,10,out t))return "unknown";DuplicateToken(t,1,out d);var s=new System.Security.Principal.SecurityIdentifier("S-1-5-32-544");var b=new byte[s.BinaryLength];s.GetBinaryForm(b,0);bool m;return CheckTokenMembership(d,b,out m)?m.ToString():"unknown";}}'
"running with admin rights: $([Tok]::Admin($p.Handle))" | Add-Content "$o\result.txt"
"runtime loaded from:" | Add-Content "$o\result.txt"; $p.Modules | ? { $_.ModuleName -match '^(vcruntime|msvcp|concrt|ucrtbase)' } | % { "  $($_.FileName -replace [regex]::Escape($t),'<app>')" } | Add-Content "$o\result.txt"
"listening TCP: $(@(Get-NetTCPConnection -OwningProcess $p.Id -State Listen -ErrorAction SilentlyContinue).Count), UDP: $(@(Get-NetUDPEndpoint -OwningProcess $p.Id -ErrorAction SilentlyContinue).Count), outgoing: $(@(Get-NetTCPConnection -OwningProcess $p.Id -ErrorAction SilentlyContinue | ? State -ne 'Listen').Count)" | Add-Content "$o\result.txt"
$t0=Get-Date; $p.WaitForExit(90000) | Out-Null; "closed after $([int]((Get-Date)-$t0).TotalSeconds) s" | Add-Content "$o\result.txt"
"exited: $($p.HasExited)" | Add-Content "$o\result.txt"; Copy-Item "$t\out\*" $o -ErrorAction SilentlyContinue
"files written outside the app folder:" | Add-Content "$o\result.txt"; Get-ChildItem "$env:LOCALAPPDATA\PortBuild" -Recurse -File -ErrorAction SilentlyContinue | ? { $_.LastWriteTime -gt $before } | % { "  $($_.FullName -replace [regex]::Escape($env:LOCALAPPDATA),'%LOCALAPPDATA%')" } | Add-Content "$o\result.txt"
"DONE" | Add-Content "$o\result.txt"

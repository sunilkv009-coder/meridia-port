# Splits the packaged app into ordinary zips under 95 MB. Extract all of them into the same folder to get the app.
Add-Type -AssemblyName System.IO.Compression,System.IO.Compression.FileSystem
$src='E:\port_demo\MeridiaPort\Windows'; $o='E:\port_demo\github\parts'; Remove-Item $o -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $o | Out-Null
$files=Get-ChildItem $src -Recurse -File | Sort Length -Desc; $k=0; $zip=$null; $path=$null
function Open-Part { $script:k++; $script:path="$o\MeridiaPort-part$($script:k).zip"; $script:zip=[IO.Compression.ZipFile]::Open($script:path,'Create') }
$big=@($files | ? Length -gt 40MB); $small=@($files | ? Length -le 40MB)
foreach($f in $big){ Open-Part; [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$f.FullName,('MeridiaPort/'+$f.FullName.Substring($src.Length+1).Replace('\','/')),'Optimal'); $zip.Dispose() }
Open-Part; foreach($f in $small){ [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$f.FullName,('MeridiaPort/'+$f.FullName.Substring($src.Length+1).Replace('\','/')),'Optimal') }; $zip.Dispose()
Get-ChildItem $o | % { "$($_.Name) $([math]::Round($_.Length/1MB,1)) MB" }
# rebuild it from the parts, exactly as a user would, and compare every file
$t="$env:LOCALAPPDATA\Temp\meridia_parts"; Remove-Item $t -Recurse -Force -ErrorAction SilentlyContinue; Get-ChildItem $o -Filter *.zip | % { Expand-Archive $_.FullName $t -Force }
$bad=0; foreach($f in $files){ $g="$t\MeridiaPort"+$f.FullName.Substring($src.Length); if(-not (Test-Path -LiteralPath $g) -or (Get-FileHash -LiteralPath $g).Hash -ne (Get-FileHash -LiteralPath $f.FullName).Hash){ $bad++ } }; "files $($files.Count), different after extracting: $bad"

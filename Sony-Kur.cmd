@echo off
setlocal
title Local Sony LBT-XB60 Kumanda
set "XB60_DIR=%LOCALAPPDATA%\XB60-Setup\%RANDOM%-%RANDOM%"
echo GitHub uzerinden son surum kontrol ediliyor...
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $repo='emreceleke/Local-Sony-LBT-XB60-Kumanda'; $meta=Invoke-RestMethod -Uri ('https://api.github.com/repos/'+$repo+'/releases/latest') -Headers @{'User-Agent'='Sony-XB60-Setup'}; $asset=$meta.assets.Where({$_.name -eq 'Sony-Lenovo.zip'})[0]; if($asset.digest -notmatch '^sha256:[a-fA-F0-9]{64}$'){throw 'SHA256 eksik'}; $dir=$env:XB60_DIR; [void][IO.Directory]::CreateDirectory($dir); $zip=Join-Path $dir 'Sony-Lenovo.zip'; Write-Host ('Surum '+$meta.tag_name+' indiriliyor...'); Invoke-WebRequest -UseBasicParsing -Uri $asset.browser_download_url -OutFile $zip; $sha=[Security.Cryptography.SHA256]::Create(); $hex=[BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($zip))).Replace('-',''); $sha.Dispose(); if(('sha256:'+$hex) -ne $asset.digest){throw 'Dosya dogrulanamadi'}; Add-Type -AssemblyName System.IO.Compression.FileSystem; [IO.Compression.ZipFile]::ExtractToDirectory($zip,(Join-Path $dir 'paket')); Write-Host 'Paket dogrulandi.'"
if errorlevel 1 goto hata
if /i "%~1"=="--check" exit /b 0
call "%XB60_DIR%\paket\KUR.cmd"
if errorlevel 1 goto hata
exit /b 0
:hata
echo Kurulum tamamlanamadi. Internet baglantisini ve yukaridaki mesaji kontrol et.
if /i not "%~1"=="--check" pause
exit /b 1

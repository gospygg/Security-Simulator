# Creates a "Security Simulator" shortcut on your Desktop that opens the app in its own window.
$app = Split-Path $PSScriptRoot -Parent
$pyw = (Get-Command pyw.exe -ErrorAction SilentlyContinue).Source
$args = "-3 `"$app\app.py`" --window"
if (-not $pyw) {
    $pyw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
    $args = "`"$app\app.py`" --window"
}
if (-not $pyw) { Write-Host "Could not find pyw.exe or pythonw.exe (Python's no-console launcher)." -ForegroundColor Red; exit 1 }
$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Security Simulator.lnk'
$sh = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$sh.TargetPath = $pyw
$sh.Arguments = $args
$sh.WorkingDirectory = $app
$sh.IconLocation = "$app\static\ss.ico,0"
$sh.Description = "Security Simulator - SOC, scripting, AppSec, Help Desk and Vuln Management practice"
$sh.Save()
Write-Host "Created: $lnk" -ForegroundColor Green
Write-Host "Launcher: $pyw $args"

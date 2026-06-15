$appDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$runVbs = Join-Path $appDir "run.vbs"
$startupDir = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startupDir "WLED Button.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "wscript.exe"
$shortcut.Arguments = "`"$runVbs`""
$shortcut.WorkingDirectory = $appDir
$shortcut.WindowStyle = 7
$shortcut.Description = "WLED virtual button tray app"
$shortcut.Save()

Write-Host "Startup shortcut created:"
Write-Host $shortcutPath

$VaultPath = "C:\Users\user\Documents\Default Project\Second-Brain"
$PythonPath = "C:\Users\user\AppData\Local\Python\bin\python.exe"
$BotScript = Join-Path $VaultPath "bot.py"
$LogFile = Join-Path $VaultPath "bot.log"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$timestamp - $Message" | Out-File -FilePath $LogFile -Append -Encoding UTF8
}

Write-Log "Starting Second Brain Bot..."

while ($true) {
    try {
        $process = Start-Process -FilePath $PythonPath -ArgumentList $BotScript -NoNewWindow -PassThru -WorkingDirectory $VaultPath
        Write-Log "Bot started (PID: $($process.Id))"
        $process.WaitForExit()
        $exitCode = $process.ExitCode
        Write-Log "Bot stopped with exit code: $exitCode"
    }
    catch {
        Write-Log "Error starting bot: $_"
    }

    Write-Log "Restarting in 5 seconds..."
    Start-Sleep -Seconds 5
}

# Cài APL Auto Backup: chạy ngầm khi đăng nhập Windows, 5 phút/lần. Chạy lại nhiều lần an toàn.
# Dùng:  powershell -ExecutionPolicy Bypass -File install_windows.ps1
$ErrorActionPreference = "Stop"
$Home2 = if ($env:APL_BACKUP_HOME) { $env:APL_BACKUP_HOME } else { Join-Path $HOME "APL_Backup" }
$App = Join-Path $Home2 "app"; $Venv = Join-Path $Home2 "venv"
New-Item -ItemType Directory -Force -Path $App | Out-Null

function Find-Python {
  foreach ($c in @("$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe")) { if (Test-Path $c) { return $c } }
  $p = Get-Command python.exe -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike "*WindowsApps*" } | Select-Object -First 1
  if ($p) { return $p.Source }; return $null
}
$Py = Find-Python
if (-not $Py) {
  Write-Host "Cài Python 3.12 (winget, chỉ cho user này)..."
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
  $Py = Find-Python; if (-not $Py) { throw "Không cài được Python" }
}
if (-not (Test-Path "$Venv\Scripts\pythonw.exe")) { & $Py -m venv $Venv }
& "$Venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check httpx google-api-python-client google-auth | Out-Host

Copy-Item -Force (Join-Path $PSScriptRoot "apl_backup.py") $App

$Sec = Join-Path $Home2 "secrets.toml"
if (-not (Test-Path $Sec)) {
  @"
# DÁN NGUYÊN NỘI DUNG Secrets của app Streamlit (bản chạy thật/main) vào đây, rồi Lưu.
# Cần có [supabase] url, key (service_role) và [google_oauth] client_id, client_secret, refresh_token.
# Tuỳ chọn:
# [backup]
# keep_days = 30            # giữ lịch sử 30 ngày
# backup_dir = "D:/APL_Backup_Data"
"@ | Set-Content -Encoding UTF8 $Sec
}

# Startup: tự chạy khi đăng nhập
$Lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "APL Auto Backup.lnk"
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($Lnk)
$s.TargetPath = "$Venv\Scripts\pythonw.exe"; $s.Arguments = "`"$App\apl_backup.py`" --loop"
$s.WorkingDirectory = $App; $s.Description = "APL Auto Backup (Supabase + Google Drive, 5 phút)"; $s.Save()

# Chạy ngay (bản thứ 2 tự thoát nếu đã có bản đang chạy)
Start-Process -WindowStyle Hidden -FilePath "$Venv\Scripts\pythonw.exe" -ArgumentList "`"$App\apl_backup.py`" --loop" -WorkingDirectory $App
Write-Host "Xong. Log: $Home2\backup.log | Trạng thái: $Home2\status.json | Dữ liệu: $Home2\data"

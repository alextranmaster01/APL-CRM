# Chạy N tiến trình Streamlit (cổng WorkerBase..WorkerBase+N-1) + bộ chia tải dính phiên ở cổng Listen.
# Ví dụ máy chủ thật (sau khi duyệt):  .\start_multi.ps1 -App "E:\LOCAL SERVER\app" -Python "E:\LOCAL SERVER\venv\Scripts\python.exe" -N 4 -Listen 8501 -WorkerBase 8601
param(
  [string]$App = "E:\Projects\UTILIZE ERP SPEED-UI\CLAUDE\concurrency\app",
  [string]$Python = "E:\LOCAL SERVER\venv\Scripts\python.exe",
  [int]$N = 3,
  [int]$Listen = 18600,
  [int]$WorkerBase = 18601,
  [string]$Bind = "127.0.0.1",
  [string]$LogDir = "E:\Projects\UTILIZE ERP SPEED-UI\CLAUDE\concurrency\env"
)
$ports = @()
for ($i = 0; $i -lt $N; $i++) {
  $p = $WorkerBase + $i; $ports += $p
  $busy = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
  if ($busy) { Write-Host "worker $p đã chạy"; continue }
  Start-Process -FilePath $Python -WorkingDirectory $App -WindowStyle Hidden `
    -ArgumentList "-m streamlit run streamlit_app.py --server.port $p --server.address 127.0.0.1 --server.headless true --server.fileWatcherType none" `
    -RedirectStandardOutput "$LogDir\st_$p.log" -RedirectStandardError "$LogDir\st_$p.err" | Out-Null
  Write-Host "start worker $p"
}
$proxy = Join-Path $PSScriptRoot "proxy.py"
Start-Process -FilePath $Python -WindowStyle Hidden -ArgumentList "`"$proxy`" --listen $Listen --bind $Bind --workers $($ports -join ',')" `
  -RedirectStandardOutput "$LogDir\proxy.log" -RedirectStandardError "$LogDir\proxy.err" | Out-Null
Write-Host "proxy :$Listen -> $($ports -join ',')"

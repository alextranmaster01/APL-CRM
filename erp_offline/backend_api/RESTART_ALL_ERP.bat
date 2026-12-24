@echo off
rem 12/12: khoi dong lai Backend + Frontend 8501 + 3 worker W1-W3 (8601..) de nap code main moi. Tu xin quyen Admin.
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
for %%s in (ERP_Backend ERP_Frontend ERP_Frontend_W1 ERP_Frontend_W2 ERP_Frontend_W3) do (
  echo Khoi dong lai %%s ...
  "E:\LOCAL SERVER\tools\nssm.exe" restart %%s
)
echo Xong. Mo http://127.0.0.1:8501 de kiem tra.
pause

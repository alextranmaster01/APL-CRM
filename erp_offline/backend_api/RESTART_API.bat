@echo off
title Khoi dong lai ERP_Backend (8000) + ERP_Frontend (8501)
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo Khoi dong lai ERP_Backend (Web Grid / API cong 8000)...
"E:\LOCAL SERVER\tools\nssm.exe" restart ERP_Backend
echo Khoi dong lai ERP_Frontend (Streamlit cong 8501) de nap tab Bao gia / Quan ly PO moi...
"E:\LOCAL SERVER\tools\nssm.exe" restart ERP_Frontend
timeout /t 15 >nul
sc query ERP_Backend | findstr STATE
sc query ERP_Frontend | findstr STATE
echo Xong - mo lai http://localhost:8501 va bam F5.
pause

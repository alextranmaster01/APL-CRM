@echo off
title CAI DAT 5 DICH VU ERP CHAY NGAM 24/7 + BACKUP 10 PHUT
rem ===== Ban cu (chi ERP_Backend) sao luu tai backups\20261130_install_service\ =====
rem Cai/sua 5 dich vu Windows tu chay khi bat may (khong can dang nhap), tu khoi dong lai neu sap:
rem   postgresql-16 (5432) -> ERP_API = PostgREST (3000) -> ERP_Gateway (3001) -> ERP_Backend = FastAPI + Web Grid (8000)
rem                                                                         \-> ERP_Frontend = Streamlit APL-CRM (8501)
rem + tac vu APL_ERP_Backup_1_Chieu moi 10 phut (chay bang tai khoan SYSTEM, khong can dang nhap).
rem Chay lai file nay bao nhieu lan cung duoc (cai de len, khong mat du lieu).

rem ===== Tu xin quyen Administrator =====
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Dang xin quyen Administrator - bam YES tren hop thoai Windows...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
set "BASE=E:\LOCAL SERVER"
set "NSSM=%BASE%\tools\nssm.exe"
set "PY=%BASE%\venv\Scripts\python.exe"
set "PGBIN=%BASE%\PostgreSQL\bin"
set "PGDATA=%BASE%\pgdata"
set "LOGDIR=%BASE%\backend_api\logs"
set "LOG=%LOGDIR%\install.log"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
echo [%date% %time%] Bat dau cai dat 5 dich vu - quyen admin OK > "%LOG%"

echo === 1. Dung dich vu cu va giai phong cong 5432/3000/3001/8000/8501...
for %%s in (ERP_Frontend ERP_Backend ERP_Gateway ERP_API) do "%NSSM%" stop %%s >> "%LOG%" 2>&1
net stop postgresql-16 >> "%LOG%" 2>&1
for %%p in (8501 8000 3001 3000 5432) do (
  for /f "tokens=5" %%i in ('netstat -ano ^| findstr /R /C:":%%p .*LISTENING"') do taskkill /PID %%i /F >> "%LOG%" 2>&1
)
timeout /t 3 >nul
rem postmaster.pid con sot lai khi tat may dot ngot -> xoa neu khong con postgres nao chay
tasklist /FI "IMAGENAME eq postgres.exe" | find /I "postgres.exe" >nul || del /f /q "%PGDATA%\postmaster.pid" >> "%LOG%" 2>&1

rem 01/12: may thieu Visual C++ Runtime -> pg_ctl/postgres/postgrest loi 0xC0000135 (thieu DLL). Chep ban di kem vao canh exe.
for %%d in ("%PGBIN%" "%BASE%\tools" "%BASE%\pg17_tools") do (
  for %%f in (vcruntime140.dll vcruntime140_1.dll) do if not exist "%%~d\%%f" copy /y "%BASE%\PostgreSQL\pgAdmin 4\python\%%f" "%%~d\" >> "%LOG%" 2>&1
)

echo === 2. PostgreSQL 16 (cong 5432) - dich vu postgresql-16...
rem 30/11: "pg_ctl register" lan 1 khong tao duoc dich vu (khong bao loi) -> tao thang bang sc create,
rem dung chinh lenh ma pg_ctl register tao ra (pg_ctl runservice), chay bang NetworkService nhu bo cai PostgreSQL chuan.
icacls "%PGDATA%" /grant "*S-1-5-18:(OI)(CI)F" "*S-1-5-20:(OI)(CI)F" /T /Q >> "%LOG%" 2>&1
sc query postgresql-16 >nul 2>&1
if %errorlevel% neq 0 (
  sc create postgresql-16 binPath= "\"%PGBIN%\pg_ctl.exe\" runservice -N \"postgresql-16\" -D \"%PGDATA%\" -w" start= auto obj= "NT AUTHORITY\NetworkService" DisplayName= "APL ERP PostgreSQL 16 (5432)" >> "%LOG%" 2>&1
)
sc query postgresql-16 >nul 2>&1
if %errorlevel% neq 0 (
  echo    [LOI] Chua tao duoc dich vu postgresql-16 - xem %LOG%
  echo [LOI] sc create postgresql-16 that bai >> "%LOG%"
)
sc config postgresql-16 start= auto >> "%LOG%" 2>&1
sc failure postgresql-16 reset= 86400 actions= restart/5000/restart/5000/restart/30000 >> "%LOG%" 2>&1
net start postgresql-16 >> "%LOG%" 2>&1
rem Doi cong 5432 mo (toi da ~60 giay) truoc khi chay PostgREST
for /l %%n in (1,1,30) do (
  netstat -ano | findstr /R /C:":5432 .*LISTENING" >nul && goto :pg_ok
  timeout /t 2 >nul
)
echo    [CANH BAO] PostgreSQL chua mo cong 5432 - xem %LOG%
:pg_ok

echo === 3. PostgREST (cong 3000) - dich vu ERP_API...
call :svc ERP_API "%BASE%\tools\postgrest.exe" "postgrest.conf" "%BASE%\tools" "APL ERP PostgREST (3000)" postgresql-16 erp_api

echo === 4. Gateway (cong 3001) - dich vu ERP_Gateway...
call :svc ERP_Gateway "%PY%" "supabase_gateway.py" "%BASE%\tools" "APL ERP Gateway (3001)" ERP_API erp_gateway

echo === 5. FastAPI + Web Grid (cong 8000) - dich vu ERP_Backend...
call :svc ERP_Backend "%PY%" "-m uvicorn main:app --host 0.0.0.0 --port 8000" "%BASE%\backend_api" "APL ERP Backend API + Web Grid (8000)" ERP_API service

echo === 6. Giao dien APL-CRM Streamlit (cong 8501) - dich vu ERP_Frontend...
call :svc ERP_Frontend "%BASE%\venv\Scripts\streamlit.exe" "run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true" "%BASE%\frontend" "APL ERP Frontend Streamlit (8501)" ERP_Gateway erp_frontend

echo === 7. Tuong lua LAN cong 8000 + 8501...
netsh advfirewall firewall delete rule name="ERP_Backend_LAN" >nul 2>&1
netsh advfirewall firewall add rule name="ERP_Backend_LAN" dir=in action=allow protocol=TCP localport=8000 profile=private,domain >> "%LOG%" 2>&1
netsh advfirewall firewall delete rule name="ERP_Streamlit_LAN" >nul 2>&1
netsh advfirewall firewall add rule name="ERP_Streamlit_LAN" dir=in action=allow protocol=TCP localport=8501 profile=private,domain >> "%LOG%" 2>&1

echo === 8. Khoi dong theo thu tu...
for %%s in (ERP_API ERP_Gateway ERP_Backend ERP_Frontend) do (
  "%NSSM%" start %%s >> "%LOG%" 2>&1
  timeout /t 3 >nul
)

echo === 9. Tac vu backup 1 chieu moi 10 phut (tai khoan SYSTEM, khong can dang nhap)...
schtasks /create /tn "APL_ERP_Backup_1_Chieu" /sc minute /mo 10 /ru SYSTEM /rl HIGHEST /tr "\"%PY%\" \"%BASE%\sync\backup_one_way.py\"" /f >> "%LOG%" 2>&1

echo === 10. Tailscale cong 8443 (chi may trong tailnet) - Web Grid...
where tailscale >nul 2>&1 && tailscale serve --bg --https=8443 http://127.0.0.1:8000 >> "%LOG%" 2>&1

echo === 11. Kiem tra (doi 20 giay cho cac dich vu len)...
timeout /t 20 >nul
for %%s in (postgresql-16 ERP_API ERP_Gateway ERP_Backend ERP_Frontend) do (
  for /f "tokens=4" %%t in ('sc query %%s ^| findstr STATE') do echo    %%s : %%t
)
for %%s in (postgresql-16 ERP_API ERP_Gateway ERP_Backend ERP_Frontend) do sc query %%s >> "%LOG%" 2>&1
schtasks /query /tn "APL_ERP_Backup_1_Chieu" | findstr APL_ERP

echo.
echo ======================================================
echo  XONG. Moi dich vu phai la RUNNING. Tu nay bat may la tu chay.
echo  Mo web: http://localhost:8501   (Web Grid rieng: http://127.0.0.1:8000/grid/)
echo  Nhat ky cai dat: %LOG%
echo ======================================================
echo [%date% %time%] Xong >> "%LOG%"
pause
exit /b

rem ===== :svc TEN  CHUONG_TRINH  THAM_SO  THU_MUC  TEN_HIEN_THI  PHU_THUOC  TEN_FILE_LOG =====
:svc
"%NSSM%" install %~1 "%~2" >> "%LOG%" 2>&1
"%NSSM%" set %~1 Application "%~2" >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppParameters "%~3" >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppDirectory "%~4" >> "%LOG%" 2>&1
"%NSSM%" set %~1 DisplayName "%~5" >> "%LOG%" 2>&1
"%NSSM%" set %~1 DependOnService %~6 >> "%LOG%" 2>&1
"%NSSM%" set %~1 Start SERVICE_AUTO_START >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppEnvironmentExtra PYTHONIOENCODING=utf-8 PYTHONUTF8=1 >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppExit Default Restart >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppRestartDelay 5000 >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppStdout "%LOGDIR%\%~7.log" >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppStderr "%LOGDIR%\%~7.log" >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppRotateFiles 1 >> "%LOG%" 2>&1
"%NSSM%" set %~1 AppRotateBytes 10485760 >> "%LOG%" 2>&1
sc failure %~1 reset= 86400 actions= restart/5000/restart/5000/restart/30000 >> "%LOG%" 2>&1
exit /b

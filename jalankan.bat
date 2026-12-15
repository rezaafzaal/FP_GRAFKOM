@echo off
rem Viewer Kampung Kaki Seribu (6 rumah, 6 interior, UI transformasi).
rem File .glb harus dibuka lewat server lokal, tidak bisa dengan klik dua kali index.html.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
start "Server Kampung Kaki Seribu (tutup jendela ini untuk berhenti)" cmd /k %PY% -m http.server 8020
timeout /t 2 >nul
start "" http://localhost:8020/index.html

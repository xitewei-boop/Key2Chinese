@echo off
rem Key2Chinese GUI launcher (Windows). Resolves the project root from this
rem script's location, so the shortcut keeps working after moving the folder.
chcp 65001 >nul
cd /d "%~dp0.."
rem Open the browser shortly after the server starts; headless mode skips the
rem first-run email prompt and keeps everything local.
start "" http://localhost:8501
python -m streamlit run "src\key2chinese\app.py" --server.headless true
pause

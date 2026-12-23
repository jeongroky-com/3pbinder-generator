@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo [1/3] Python 가상환경 확인 및 라이브러리 설치 중...
if not exist ".venv" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt

echo [2/3] Windows 단독 실행 파일(.exe) 패키징 중...
pyinstaller --clean --noconfirm 3p_generator.spec

echo.
echo ==================================================================
echo  [완료] Windows 실행 파일 생성 완료:
echo  %CD%\dist\3P바인더_PDF생성기.exe
echo ==================================================================
pause

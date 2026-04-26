@echo off
echo Reorganizando estrutura do edi-toolkit...

cd /d "C:\Users\newto\Documents\edi-toolkit"

:: Cria subpastas
mkdir x12 2>nul
mkdir edifact 2>nul
mkdir utils 2>nul
mkdir examples 2>nul

:: Move arquivos para as pastas certas
move /Y parser.py x12\parser.py
move /Y validator.py x12\validator.py
move /Y converter.py utils\converter.py
move /Y envelope.py utils\envelope.py
move /Y sample_810.edi examples\sample_810.edi
move /Y sample_850.edi examples\sample_850.edi

:: Remove a pasta mnt indesejada
rmdir /S /Q mnt

echo.
echo Estrutura reorganizada. Rodando git...

git rm -r --cached .
git add .
git commit -m "fix: reorganize into proper folder structure (x12, edifact, utils, examples)"
git push

echo.
echo Pronto!
pause

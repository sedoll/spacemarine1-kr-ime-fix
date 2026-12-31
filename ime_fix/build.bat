@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars32.bat"
cl /O2 /MT /LD /W4 version_proxy.cpp version.def /Fe:..\release\version.dll /link /OPT:REF /OPT:ICF
del /q version_proxy.obj ..\release\version.lib ..\release\version.exp 2>nul
echo Build complete: ..\release\version.dll

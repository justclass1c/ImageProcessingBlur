@echo off
rem =====================================================================
rem One build script for the whole project (replaces build_cuda.bat and
rem build_mpi.bat).
rem
rem   build.bat          build both: main.exe (CUDA, x64) + main_mpi.exe (MPI, x86)
rem   build.bat cuda     build only main.exe       (MSVC x64 + nvcc)
rem   build.bat mpi      build only main_mpi.exe   (MSVC x86 + MS-MPI)
rem
rem Usage: run "build.bat" from a normal command prompt.
rem
rem Why the two builds need separate toolchains:
rem   * CUDA: on Windows nvcc produces MSVC objects, and MinGW's gcc cannot
rem     link those (unresolved __security_cookie / __GSHandlerCheck /
rem     _Init_thread_*), so the CUDA build uses MSVC (cl.exe) + nvcc, x64.
rem   * MPI: MS-MPI's redistributable ships 32-bit binaries only (that is
rem     what msmpisetup.exe contains), so the import library and the app have
rem     to be 32-bit: MSVC x86 plus the MS-MPI x86 import library.
rem   main.exe stays the 64-bit CUDA build, main_mpi.exe is the 32-bit MPI
rem   build, so the two live side by side as separate binaries.
rem
rem main.c always calls cuda_blur(), like openmp_blur(); -DUSE_MPI only
rem enables the code that is already in main.c and src\mpi_blur.c.
rem The 32-bit MPI build links src\cuda_stub.c instead of the CUDA kernel,
rem because MS-MPI is x86 only and CUDA has no 32-bit Windows support.
rem
rem After building:  main.exe        (menu option 4 = CUDA)
rem                  run_mpi.bat 8  (MPI)
rem =====================================================================
setlocal EnableExtensions

set "TARGET=%~1"
if not defined TARGET set "TARGET=all"

rem Internal entry points, used by the nested calls below. Handled before the
rem pushd so a nested run never leaves an entry behind on the directory stack.
if /i "%TARGET%"=="__cuda" goto :cuda_build
if /i "%TARGET%"=="__mpi"  goto :mpi_build

rem States are only for the summary printed at the very end.
set "CUDA_STATE=not requested"
set "MPI_STATE=not requested"
set "FAILED="

pushd "%~dp0"

if /i "%TARGET%"=="cuda"   goto :do_cuda
if /i "%TARGET%"=="mpi"    goto :do_mpi
if /i "%TARGET%"=="all"    goto :do_all

echo ERROR: unknown target "%TARGET%".
echo Usage: build.bat [cuda^|mpi]      (no argument = build both)
popd
exit /b 2

:do_all
rem Each build is run through a nested call of this same script, so it gets a
rem completely fresh toolchain environment. Calling vcvars64 and then
rem vcvarsall x86 in one session would leave x64 paths in PATH/INCLUDE/LIB and
rem CUDA_PATH behind, and the two builds would contaminate each other.
call "%~f0" __cuda
if errorlevel 1 (
    set "FAILED=1"
    set "CUDA_STATE=FAILED"
) else (
    set "CUDA_STATE=ok"
)
call "%~f0" __mpi
if errorlevel 1 (
    set "FAILED=1"
    set "MPI_STATE=FAILED"
) else (
    set "MPI_STATE=ok"
)
goto :done

:do_cuda
call "%~f0" __cuda
if errorlevel 1 (
    set "FAILED=1"
    set "CUDA_STATE=FAILED"
) else (
    set "CUDA_STATE=ok"
)
goto :done

:do_mpi
call "%~f0" __mpi
if errorlevel 1 (
    set "FAILED=1"
    set "MPI_STATE=FAILED"
) else (
    set "MPI_STATE=ok"
)
goto :done

:done
popd
echo.
echo Summary
echo   main.exe      (CUDA, x64): %CUDA_STATE%
echo   main_mpi.exe  (MPI,  x86): %MPI_STATE%
if defined FAILED (
    echo.
    echo Build failed.
    exit /b 1
)
echo.
echo Build finished.
exit /b 0


rem ======================= CUDA build (MSVC x64 + nvcc) =======================
:cuda_build
setlocal EnableExtensions
rem %~dp0 keeps the build independent of the caller's working directory; the
rem implicit endlocal on exit /b restores it.
cd /d "%~dp0"

rem nvcc on Windows needs cl.exe from Visual Studio.
set "VS_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
if not exist "%VS_VCVARS%" (
    echo ERROR: vcvars64.bat not found.
    echo Install the "Desktop development with C++" workload in Visual Studio.
    exit /b 1
)
call "%VS_VCVARS%" >nul
if errorlevel 1 exit /b 1

rem Pick the newest installed CUDA toolkit (v13.5, v12.9, ...).
set "CUDA_ROOT="
for /f "delims=" %%D in ('dir /b /ad /o-n "%ProgramFiles%\NVIDIA GPU Computing Toolkit\CUDA\v*" 2^>nul') do (
    if not defined CUDA_ROOT set "CUDA_ROOT=%ProgramFiles%\NVIDIA GPU Computing Toolkit\CUDA\%%D"
)
if not defined CUDA_ROOT (
    echo ERROR: CUDA toolkit not found in "%ProgramFiles%\NVIDIA GPU Computing Toolkit\CUDA".
    exit /b 1
)
set "CUDA_PATH=%CUDA_ROOT%"
set "PATH=%CUDA_PATH%\bin;%PATH%"

if exist obj rmdir /s /q obj
mkdir obj

rem /openmp builds the OpenMP implementation with MSVC's runtime (vcomp)
set "CFLAGS=/nologo /std:c11 /utf-8 /O2 /W3 /openmp /D_CRT_SECURE_NO_WARNINGS /I. /Iheaders"

echo [CUDA] [1/3] Compiling C sources with MSVC...
cl %CFLAGS% /c main.c /Foobj\main.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\image.c /Foobj\image.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\sequential_blur.c /Foobj\sequential_blur.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\blur.c /Foobj\blur.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\tui.c /Foobj\tui.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\openmp_blur.c /Foobj\openmp_blur.obj
if errorlevel 1 goto :cuda_fail
cl %CFLAGS% /c src\metrics.c /Foobj\metrics.obj
if errorlevel 1 goto :cuda_fail

echo [CUDA] [2/3] Compiling CUDA kernel with nvcc...
nvcc -O2 -arch=native -Xcompiler "/wd4819" -I. -Iheaders -x cu -c src\cuda_blur.c -o obj\cuda_blur.obj
if errorlevel 1 goto :cuda_fail

echo [CUDA] [3/3] Linking...

call :cuda_link
if errorlevel 1 (
    echo Link failed, retrying in 2 seconds...
    rem "timeout" refuses to run when stdin is redirected, so use ping as a sleep
    ping -n 3 127.0.0.1 >nul 2>&1
    call :cuda_link
)
if errorlevel 1 goto :cuda_fail

rem The linker writes main_new.exe, never main.exe. Replacing a running exe is
rem impossible on Windows, and antivirus / Explorer preview can hold a freshly
rem written exe for a second or two, so retry the swap instead of failing with
rem LNK1104 "cannot open file main.exe".
set "TRIES=0"

:cuda_swap
set /a TRIES+=1
if not exist main_new.exe (
    echo ERROR: the linker produced no main_new.exe ^(antivirus removed it?^).
    goto :cuda_fail
)
attrib -r main.exe >nul 2>&1
move /y main_new.exe main.exe >nul 2>&1
if not errorlevel 1 goto :cuda_installed

if %TRIES% GEQ 10 goto :cuda_locked
tasklist /FI "IMAGENAME eq main.exe" 2>nul | find /I "main.exe" >nul
if not errorlevel 1 (
    echo main.exe is running and blocks the build; stopping it...
    taskkill /F /IM main.exe >nul 2>&1
)
ping -n 2 127.0.0.1 >nul 2>&1
goto :cuda_swap

:cuda_locked
echo.
echo ERROR: main.exe is locked and could not be replaced.
echo The new build is ready as main_new.exe.
echo Close the running program ^(or stop the debugger^) and run:
echo     move /y main_new.exe main.exe
goto :cuda_fail

:cuda_installed
echo.
echo Build finished: main.exe  (choose implementation 4 = CUDA)
exit /b 0

:cuda_link
rem -cudart=static embeds the CUDA runtime, so the exe runs without extra DLLs.
rem Output goes to a temporary name; see the swap loop above.
if exist main_new.exe (
    del /f /q main_new.exe >nul 2>&1
    if exist main_new.exe (
        echo ERROR: main_new.exe is locked as well. Close it and try again.
        exit /b 1
    )
)
nvcc -O2 -cudart=static obj\main.obj obj\image.obj obj\sequential_blur.obj obj\blur.obj obj\tui.obj obj\openmp_blur.obj obj\metrics.obj obj\cuda_blur.obj vcomp.lib -o main_new.exe
exit /b %errorlevel%

:cuda_fail
echo.
echo CUDA build failed.
exit /b 1


rem ===================== MPI build (MSVC x86 + MS-MPI) =====================
:mpi_build
setlocal EnableExtensions
rem Same as the CUDA section: %~dp0, and endlocal on exit /b restores the cwd.
cd /d "%~dp0"

rem Visual Studio, x86 (32-bit) toolchain.
set "VS_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvarsall.bat"
if not exist "%VS_VCVARS%" (
    echo ERROR: vcvarsall.bat not found.
    echo Install the "Desktop development with C++" workload in Visual Studio.
    exit /b 1
)
call "%VS_VCVARS%" x86 >nul
if errorlevel 1 exit /b 1

rem Prefer an installed MS-MPI SDK, otherwise the copy bundled in this repo.
set "MPI_SDK="
if exist "%ProgramFiles(x86)%\Microsoft SDKs\MPI\Include\mpi.h" set "MPI_SDK=%ProgramFiles(x86)%\Microsoft SDKs\MPI"
if not defined MPI_SDK if exist "third_party\msmpi\Include\mpi.h" set "MPI_SDK=third_party\msmpi"
if not defined MPI_SDK (
    echo ERROR: mpi.h not found.
    echo Install the MS-MPI SDK, or keep third_party\msmpi\ in this folder.
    goto :mpi_fail
)

if exist obj_mpi rmdir /s /q obj_mpi
mkdir obj_mpi

rem /openmp: the OpenMP implementation is still selectable in an MPI build,
rem because rank 0 runs the menu and the CPU code.
rem cuda_stub.c provides the cuda_blur() symbol main.c always calls; the real
rem kernel cannot be used here because this build is 32-bit.
set "CFLAGS=/nologo /std:c11 /utf-8 /O2 /W3 /openmp /D_CRT_SECURE_NO_WARNINGS /DUSE_MPI /I. /Iheaders"

echo [MPI] [1/2] Compiling C sources with MSVC x86...
for %%S in (main.c src\image.c src\sequential_blur.c src\blur.c src\tui.c src\openmp_blur.c src\metrics.c src\mpi_blur.c src\cuda_stub.c) do (
    echo   %%~S
    cl %CFLAGS% /I"%MPI_SDK%\Include" /c "%%S" /Foobj_mpi\
    if errorlevel 1 goto :mpi_fail
)

echo [MPI] [2/2] Linking main_mpi.exe...
rem Windows cannot replace a running exe, so fail early with a clear message
if exist main_mpi.exe (
    del /f /q main_mpi.exe >nul 2>&1
    if exist main_mpi.exe (
        echo ERROR: main_mpi.exe is still running. Close it and build again.
        goto :mpi_fail
    )
)

cl /nologo obj_mpi\*.obj /link /LIBPATH:"%MPI_SDK%\Lib\x86" msmpi.lib vcomp.lib /OUT:main_mpi.exe
if errorlevel 1 goto :mpi_fail

rem Windows has no rpath: keep msmpi.dll next to the exe so main_mpi.exe also
rem starts when it is launched directly (one process) instead of via run_mpi.bat.
if exist "mpi_runtime\msmpi.dll" copy /y "mpi_runtime\msmpi.dll" "msmpi.dll" >nul

echo.
echo Build finished: main_mpi.exe  (run it with: run_mpi.bat, 8 processes by default)
exit /b 0

:mpi_fail
echo.
echo MPI build failed.
exit /b 1

@echo off
rem Runs the MPI build:  run_mpi.bat [number of processes]
rem
rem Examples:
rem   run_mpi.bat        (8 processes)
rem   run_mpi.bat 4
rem   run_mpi.bat 16
rem
rem Why the default is 8 and not 4: measured on a 10-core / 16-thread laptop
rem (1080x1080 image, strength 2), the row-strip decomposition scales almost
rem linearly, and 4 ranks left most of the machine idle:
rem   1 rank 32.9 s (1.00x)   2 ranks 16.7 s (1.97x)   4 ranks 8.5 s (3.85x)
rem   6 ranks  5.9 s (5.57x)  8 ranks  4.7 s (7.01x)  16 ranks 3.0 s (10.98x)
rem
rem The bundled mpi_runtime folder holds the 32-bit MS-MPI runtime, so no
rem system-wide MS-MPI installation is needed. If MS-MPI is installed, its
rem mpiexec is used instead.
setlocal EnableExtensions

set "N=%~1"
if "%N%"=="" set "N=8"

pushd "%~dp0"

if not exist main_mpi.exe (
    echo main_mpi.exe not found. Run build.bat mpi first.
    popd
    exit /b 1
)

rem The app loads msmpi.dll at startup: keep the bundled runtime on PATH.
set "PATH=%~dp0mpi_runtime;%PATH%"

set "MPIEXEC="
if exist "%~dp0mpi_runtime\mpiexec.exe" set "MPIEXEC=%~dp0mpi_runtime\mpiexec.exe"
if not defined MPIEXEC if exist "%ProgramFiles%\Microsoft MPI\Bin\mpiexec.exe" set "MPIEXEC=%ProgramFiles%\Microsoft MPI\Bin\mpiexec.exe"
if not defined MPIEXEC (
    echo ERROR: mpiexec.exe not found.
    echo Keep the mpi_runtime folder next to this script, or install MS-MPI.
    popd
    exit /b 1
)

echo Starting main_mpi.exe on %N% processes...
"%MPIEXEC%" -n %N% main_mpi.exe
set "RC=%errorlevel%"

popd
exit /b %RC%

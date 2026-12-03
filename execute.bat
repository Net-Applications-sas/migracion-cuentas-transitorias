@echo off
REM ============================================================
REM Script: Ejecutar_Cuentas_Transitorias.bat
REM Ruta: Ejecutar_Cuentas_Transitorias.bat (raiz del proyecto)
REM Autor: Andrés Felipe Silva at NetApplications
REM Descripcion: Lanzador del bot de Cuentas Transitorias para la
REM   tarea programada de Windows. Se ubica en la carpeta del
REM   proyecto (la del .bat), usa el python del venv del proyecto
REM   y deja la salida de consola en
REM   Audit\consola_CuentasTransitorias.log.
REM   El log real del bot queda en la carpeta configurada en .env
REM   (LOGS__CARPETA_RAIZ\logs_auditoria) con nombre
REM   LOG_<EQUIPO>_<USUARIO>_<AAAAMMDD>.log; las capturas de error
REM   quedan en LOGS__CARPETA_RAIZ\capturas_pantalla. El archivo de
REM   Audit solo captura errores previos al logger, por ejemplo venv
REM   o .env mal configurados.
REM   Si ya hay una corrida en curso (archivo candado
REM   Temp\CuentasTransitorias_en_ejecucion.lock), NO inicia otra.
REM   La tarea programada debe crearse con "Ejecutar solo cuando el
REM   usuario haya iniciado sesion" y SIN "privilegios mas altos"
REM   (SAP GUI y las capturas de pantalla necesitan el escritorio
REM   del usuario). Mantener la sesion desbloqueada durante la
REM   ejecucion.
REM   Configurar "Si la tarea ya se esta ejecutando" = "No iniciar
REM   una nueva instancia" y ampliar o desactivar el limite de
REM   duracion: el bot puede esperar jobs de SAP.
REM Ultima modificacion: 02/12/2026
REM ============================================================

@echo off
REM Lanzador minimo - Cuentas Transitorias (tarea programada)
setlocal
cd /d "%~dp0"

set "PY=.venv\Scripts\python.exe"
set "LOG=consola-cuenta-transitoria.log"
set "LOCK=cuenta-transitoria.lock"

if not exist "%PY%" exit /b 1

if exist "%LOCK%" (
    echo %date% %time% AVISO: hay una ejecucion en curso >> "%LOG%"
    exit /b 2
)
echo %date% %time% > "%LOCK%"
if not exist "%LOCK%" (
    echo %date% %time% ERROR: no se pudo crear el candado >> "%LOG%"
    exit /b 3
)

echo ===== %date% %time% INICIO ===== >> "%LOG%"
"%PY%" -m app.main >> "%LOG%" 2>&1
set "CODIGO=%ERRORLEVEL%"
echo ===== %date% %time% FIN (codigo %CODIGO%) ===== >> "%LOG%"

del "%LOCK%" 2>nul
endlocal & exit /b %CODIGO%
@echo off

echo Stopping driver...
sc stop {{ DRIVER_NAME }}

echo Deleting driver...
sc delete {{ DRIVER_NAME }}

timeout /t 1 /nobreak >nul

echo Creating driver...
sc create {{ DRIVER_NAME }} type= kernel binPath= {{ DRIVER_PATH }}

echo Starting driver...
sc start {{ DRIVER_NAME }}
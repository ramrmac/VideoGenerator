$ErrorActionPreference = "Stop"

python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias Python." }

python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar Chromium para Playwright." }

Write-Host "Instalación completada. imageio-ffmpeg incluye FFmpeg; también puedes instalar FFmpeg en PATH."

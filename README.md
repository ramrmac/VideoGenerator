# HTML to Video

Herramienta local para renderizar HTML animado como MP4 en Windows 11. Chromium
ejecuta el documento mediante Playwright; una secuencia de capturas PNG se
codifica con FFmpeg (H.264, `yuv420p`, MP4 con `faststart`). No requiere OBS ni
servicios externos.

## Requisitos e instalación

- Windows 11 y Python 3.11 o superior.
- FFmpeg. `imageio-ffmpeg` instala una distribución utilizable por la aplicación;
  para disponer de `ffmpeg` y `ffprobe` en el terminal, instala una distribución
  completa y agrega su carpeta `bin` a `PATH`.
- Chromium, instalado por Playwright.

En PowerShell, desde la raíz del proyecto:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\install.ps1
```

También se puede instalar sin script:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Render individual

```powershell
python main.py --input "input/animations/prueba.html" --output "output/videos/prueba.mp4"
```

El proyecto incluye `input/animations/prueba.html` como ejemplo listo para
ejecutar con el comando de aceptación.

Los parámetros omitidos toman los valores de `config/settings.json`. Ejemplos:

```powershell
python main.py --input "canal/intro-canal.html" --resolution horizontal --fps 30 --duration 10
python main.py --input "prueba.html" --output "videos/prueba.mp4" --resolution square --fps 60 --crf 20 --overwrite
python main.py --input "prueba.html" --start-time 3 --duration 5
python main.py --input "prueba.html" --audio "audio/musica.mp3" --open-output
```

## Procesamiento por lotes

Coloca los HTML directamente en `input/animations` y ejecuta:

```powershell
python main.py --batch
```

O especifica las carpetas:

```powershell
python main.py --batch --input-dir "animations" --output-dir "videos"
```

El lote procesa recursivamente los `.html` y `.htm` de la carpeta de forma secuencial. Un
archivo que falla no detiene los siguientes; los existentes se omiten, salvo
que se indique `--overwrite`. El resumen informa cuántos videos se generaron,
omitieron o fallaron.

## Configuración

Edita `config/settings.json` para cambiar resolución, escala de dispositivo, FPS (30 o 60), tiempo de inicio, duración,
CRF, códec, bitrate, pixel format, directorios, límites de espera, audio y
sobrescritura. Las rutas relativas se resuelven desde la raíz del proyecto.
Los perfiles iniciales son vertical (1080x1920), horizontal (1920x1080) y
cuadrado (1080x1080). Las dimensiones deben ser pares para `yuv420p`.

## Captura y temporización

No se usa la grabación de video integrada de Playwright: esa grabación está
orientada a grabar sesiones de navegador y no garantiza que las capturas
exportadas tengan una cadencia constante ni permite controlar con precisión
cada fotograma. En su lugar:

1. Playwright carga el HTML local en Chromium headless, esperando el evento
   `load`, las fuentes web y las imágenes.
2. Se instala el reloj virtual de Playwright antes de cargar el documento.
   Entre capturas el reloj avanza exactamente `1000 / FPS` milisegundos, lo que
   permite progresar `requestAnimationFrame`, temporizadores, transiciones CSS
   y animaciones basadas en `performance.now()` sin depender de pausas reales.
3. Cada fotograma se guarda como PNG en un directorio temporal y FFmpeg los
   codifica a una tasa constante.

La cadencia del MP4 es constante aunque el render tarde más que el tiempo real.
Código externo que consulta el reloj monotónico nativo, animaciones vinculadas a
hardware, contenido WebGL/DRM y animaciones controladas por servicios externos
pueden no ser deterministas. Recursos de red fallidos y errores JavaScript se
registran en `logs/html_to_video.log`; el HTML original nunca se modifica.

## Pruebas y diagnóstico

```powershell
python -m pytest -v
```

Las pruebas incluyen casos HTML de CSS, JavaScript, SVG, Canvas, transiciones,
texto, vertical y duración variable. Las pruebas de integración generan un MP4,
decodifican un fotograma para detectar salida negra y comprueban las dimensiones
verticales. El render valida duración/FPS/resolución mediante `ffprobe` si está
disponible; en su ausencia usa la información de FFmpeg y siempre intenta
decodificar el MP4 completo.

Problemas frecuentes:

- **Chromium no instalado:** `python -m playwright install chromium`.
- **No se encuentra FFmpeg:** reinstala dependencias con `python -m pip install -r requirements.txt`; alternativamente agrega FFmpeg completo a `PATH`.
- **Recursos locales relativos:** se resuelven respecto a la ubicación del HTML. Conserva las carpetas y rutas relativas del documento.
- **El video no se sobrescribe:** usa `--overwrite` explícitamente.
- **HTML o recursos con error:** revisa `logs/html_to_video.log`.
- **Poco espacio temporal:** libera espacio en el volumen donde está `output/temp`; los PNG se eliminan al terminar cada render.
- **Video en negro/incompleto:** comprueba que la animación no requiere interacción o permisos y que no depende de una fuente de reloj no controlable.

## Checklist de aceptación

Verificado localmente en Windows con Python 3.11, Chromium Playwright y FFmpeg:

- [x] Render individual MP4 H.264 reproducible con 300 fotogramas.
- [x] Resolución vertical 1080x1920, 30 FPS y duración de 10 s validadas.
- [x] Fotogramas decodificables; pruebas visuales detectan contenido no negro.
- [x] Lote continúa ante fallos, procesa subcarpetas y no sobrescribe por defecto.
- [x] `python -m pytest -v`: 12 pruebas aprobadas, incluidas las integraciones reales.

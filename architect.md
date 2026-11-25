# Arquitectura del Proyecto: HTML a Video Render

## Visión General

Este proyecto es un sistema de renderizado de animaciones HTML a videos MP4. El flujo de trabajo completo convierte archivos HTML que contienen animaciones en videos MP4 listos para usar.

## Componentes Principales

### 1. `main.py` - Punto de Entrada
- Interfaz de línea de comandos (CLI) con `argparse`
- Argumentos soportados: `--config`, `--input`, `--output`, `--batch`, resoluciones, FPS, duración, códigocs, etc.
- Carga y valida la configuración desde `config/settings.json`
- Coordina el procesamiento por lotes o renderizado individual

### 2. `core/` - Núcleo del Sistema

#### `config.py`
- Define `RenderConfig` como dataclass con todas las configuraciones de renderizado
- `load_config()`: Carga y valida configuración JSON
- `validate_config()`: Validaciones de FPS (30/60), duración, dimensiones, CRF, etc.

#### `renderer.py`
- **Clase `Renderer`**: Orchestrator principal del renderizado
- Flujo:
  1. Validar archivo HTML
  2. Crear directorios de salida
  3. Capturar frames usando Chromium (Playwright)
  4. Codificar frames a MP4 con FFmpeg
  5. Validar video final

#### `browser.py`
- **Clase `BrowserSession`**: Context manager para sesiones de Chromium
- Lanzamiento headless de Chromium via Playwright
- Configuración de viewport, device_scale_factor
- Manejo de errores JS, console.error, request/response logging

#### `batch_processor.py`
- **Clase `BatchProcessor`**: Procesa múltiples archivos HTML
- **Clase `BatchResult`**: Resultado con counts de succeeded/skipped/failed
- Itera sobre archivos HTML, llama a Renderer para cada uno
- Manejo de errores continuados (sigue procesando incluso si falla uno)

#### `validator.py`
- `validate_html()`: Valida que los archivos HTML no estén vacíos y sean válidos

#### `capture.py`
- Captura de frames desde páginas web

#### `encoder.py`
- `encode_video()`: Ejecuta FFmpeg para codificar frames a MP4
- `validate_video()`: Valida el video resultante (dimensiones, FPS, duración, decodificación)
- `find_ffmpeg()`: Encuentra la instalación de FFmpeg

#### `validator.py` (adicional)
- Validación de HTML y configuración

### 3. `services/` - Servicios Auxiliares

#### `html_service.py`
- `find_html_files()`: Encuentra todos los archivos .html/htm en un directorio

#### `logging_service.py`
- Configuración del sistema de logging

#### `video_service.py`
- `encode_and_validate_video()`: Encode y valida en un solo paso

### 4. `services/` - Servicios (continuación)

### 5. `input/animations/` - Archivos de Prueba
- Diversos archivos HTML de animación (canvas, svg, css, javascript, transition, text)

### 6. `config/` - Configuración
- `settings.json`: Configuración principal con resoluciones, FPS, codecs, etc.

### 7. `output/` - Salida
- `videos/`: Videos MP4 generados
- `temp/`: Directorio temporal para frames

## Flujo de Trabajo

```
1. Entrada: Archivo HTML o carpeta de HTMLs
2. Cargar configuración desde settings.json
3. Para cada HTML:
   a. Validar HTML
   b. Lanzar navegador Chromium headless
   c. Cargar HTML y esperar a que cargue
   d. Capturar frames (screenshot_sequence)
   e. Cerrar navegador
   f. Ejecutar FFmpeg para codificar frames a MP4
   g. Validar video resultante (dimensiones, FPS, duración)
   h. Limpiar frames temporales
4. Salida: Archivo MP4 en la ubicación especificada
```

## Configuración (`settings.json`)

Configuración típica incluye:
- `resolutions`: Diccionario de resoluciones predefinidas (vertical, horizontal, square)
- `resolution`: Key para seleccionar resolución
- `fps`: 30 o 60
- `duration`: Duración en segundos
- `codec`: libx264 por defecto
- `crf`: 18 (calidad, menor es mejor)
- `preset`: medium
- `pixel_format`: yuv420p
- `faststart`: true
- `capture_mode`: screenshot_sequence
- Rutas: input_dir, output_dir, temp_dir, log_dir

## Validaciones

El sistema realiza múltiples validaciones:
- FPS debe ser 30 o 60
- Duración debe ser >= 1/fps y <= 3600 segundos
- Ancho y alto deben ser pares positivos
- CRF debe estar entre 0 y 51
- Formato de salida debe ser MP4
- Modo de captura debe ser screenshot_sequence

## Pruebas

Las pruebas en `tests/` cubren:
- Validación de configuración
- Validación de HTML
- Renderizado de varios tipos de animación
- Procesamiento por lotes
- Manejo de errores y casos edge
- Validación de dimensiones de video output

## Requisitos del Sistema

- Python 3.+
- FFmpeg (para codificación de video)
- Chromium (via Playwright, se instala automáticamente)
- imageio-ffmpeg (para localizar FFmpeg)
</arg_value>
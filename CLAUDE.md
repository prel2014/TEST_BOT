# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python WebSocket chat application integrating with Ollama's local LLM engine (gemma3:4b vision model). Provides a real-time streaming chat interface with image input support, Markdown rendering, and automatic Excel export for tabular responses. The bot responds exclusively in Spanish and self-identifies as "BOT_UPAO".

## Running the Application

```bash
# Start the web server (Flask + SocketIO on port 7000, debug mode)
python server.py
```

Requires Ollama running locally (default localhost:11434) with the `gemma3:4b` model pulled.

## Dependencies

No requirements.txt exists. Key packages:

```bash
pip install flask flask-socketio ollama pandas pillow
```

## Architecture

The codebase follows a modular structure with command pattern for extensibility:

```
server.py          — Entry point. Flask+SocketIO app, WebSocket event routing
config.py          — Centralized configuration constants
prompts.py         — System prompt definitions keyed by command name

comandos/          — Command handlers (strategy pattern)
  base.py          — Abstract base class (ComandoBase)
  default.py       — General chat handler
  extraer.py       — Table extraction from images → Excel
  transcribir.py   — Image text transcription
  placas.py        — Vehicle plate detection
  analizar.py      — Data file analysis with Chart.js output

servicios/         — Core services
  llm_service.py   — Ollama wrapper (chat_stream generator + chat_once)
  sesion_service.py — Per-session memory and file data cache

utilidades/        — Utility functions by concern
  imagenes.py      — Base64 decode, JPEG conversion at 80% quality
  texto.py         — Command detection, plate regex, LLM response parsing
  datos.py         — CSV/Excel parsing, Chart.js config, fuzzy column matching
  excel.py         — Markdown table extraction and Excel export

templates/index.html — Single-page frontend (Tailwind, Socket.io, Marked.js, Chart.js)
static/css/styles.css — Custom styling
static/js/app.js     — Frontend logic
static/excels/       — Generated Excel files (UUID-based filenames)
```

### Command Pattern

All commands inherit from `ComandoBase` in `comandos/base.py`. The `COMANDOS` dictionary in `server.py` maps command strings to handler classes. To add a new command: create a handler in `comandos/`, add its system prompt to `prompts.py`, and register it in the `COMANDOS` dict.

### Service Layer

- **LLMService**: Two modes — `chat_stream()` yields chunks for real-time streaming; `chat_once()` returns complete response for structured decisions (used by `/analizar`).
- **SesionService**: Manages per-session conversation history (sliding window of 10 messages) and caches parsed file metadata/DataFrames for multi-request analysis.

### Data Analysis Pipeline (/analizar)

1. Client uploads CSV/Excel → `parsear_archivo_datos()` extracts metadata, dtypes, stats, sample rows
2. `generar_resumen_compacto()` creates a token-efficient summary for the LLM
3. LLM responds with structured format (`FUNCION/HOJA/TIPO/EJE_X/EJE_Y/TITULO`)
4. `parsear_instruccion_llm()` parses the response; `buscar_columnas_similares()` fuzzy-matches columns
5. `generar_config_grafica_desde_df()` builds Chart.js config; server emits `renderizar_widget`
6. Fallback: if parsing fails, auto-selects first column as X and numeric columns as Y

### WebSocket Event Flow

1. Client connects → server emits `session_assigned` with UUID
2. Client emits `enviar_mensaje` with `{mensaje, imagenes[], session_id, comando, archivo_base64, archivo_nombre}`
3. Server routes to command handler, streams Ollama response via `respuesta_chunk` events
4. Server emits `respuesta_finalizada` (optional `excel_url`) and optionally `renderizar_widget` for charts, transcriptions, plates, or data summaries

## Configuration

All constants live in `config.py`:
- Model: `gemma3:4b`
- Port: `7000`
- Max concurrent LLM calls: `3` (Semaphore)
- Message history: `10` per session (sliding window)
- Image compression: JPEG at 80% quality
- Max upload: 10 MB
- CORS: `*`

## Conventions

- All Python uses snake_case naming
- All user-facing text, prompts, and bot responses are in Spanish
- Sessions are in-memory only (lost on server restart)
- No automated tests, linting, or formatting tools are configured
- Multiple images are processed sequentially with numbered headers ("Imagen X de Y")
- `EJE_Y: CONTEO` is a special keyword triggering `value_counts()` frequency distribution in charts

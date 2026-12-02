"""Rutas y límites centralizados de MyTube."""

# ============================================================================
# BLOQUE 1 — CONFIGURACIÓN DEL PROYECTO
# Determina ubicaciones estables independientemente de la carpeta desde la
# cual el usuario ejecute Streamlit. Los videos no se sirven como archivos
# estáticos; solo sus miniaturas se publican en /app/static/.
# ============================================================================
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
VIDEO_DIR = DATA_DIR / "videos"
TRASH_DIR = DATA_DIR / ".trash"
THUMB_DIR = ROOT_DIR / "static" / "thumbs"
DATABASE_PATH = DATA_DIR / "mytube.sqlite3"

# ============================================================================
# BLOQUE 2 — LÍMITES DE SEGURIDAD Y FORMATO
# Impide cargar archivos excesivamente grandes y aplica longitudes máximas
# a los únicos datos editoriales: título y descripción.
# ============================================================================
MAX_VIDEO_MB = 1024
MAX_VIDEO_BYTES = MAX_VIDEO_MB * 1024 * 1024
MAX_TITLE_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 3000
CHUNK_SIZE = 1024 * 1024

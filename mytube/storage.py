"""Repositorio SQLite y operaciones de alta, consulta y eliminación."""

# ============================================================================
# BLOQUE 1 — IMPORTACIONES Y MODELO DE VIDEO
# La base de datos almacena únicamente los datos editoriales solicitados
# (título y descripción), un ID técnico y la fecha interna de ordenación.
# ============================================================================
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from mytube.config import (
    CHUNK_SIZE,
    DATABASE_PATH,
    DATA_DIR,
    MAX_DESCRIPTION_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_VIDEO_BYTES,
    THUMB_DIR,
    TRASH_DIR,
    VIDEO_DIR,
)
from mytube.media import create_thumbnail, has_mp4_signature

VALID_ID = re.compile(r"^[0-9a-f]{32}$")


@dataclass(frozen=True)
class Video:
    id: str
    title: str
    description: str
    created_at: str


# ============================================================================
# BLOQUE 2 — CONEXIONES SQLITE CON CIERRE GARANTIZADO
# SQLite no cierra automáticamente una conexión al salir de "with conn".
# Este gestor confirma o revierte cambios y libera siempre su descriptor.
# ============================================================================
@contextmanager
def database_connection():
    """Abre SQLite, confirma o revierte y cierra incluso ante excepciones."""
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ============================================================================
# BLOQUE 3 — INICIALIZACIÓN DE CARPETAS Y BASE DE DATOS
# Crea los directorios y la tabla en el primer arranque. SQLite usa WAL para
# facilitar lecturas concurrentes mientras se publican o eliminan videos.
# ============================================================================
def initialize_repository() -> None:
    """Prepara el repositorio y su esquema sin borrar registros existentes."""
    for folder in (DATA_DIR, VIDEO_DIR, TRASH_DIR, THUMB_DIR):
        folder.mkdir(parents=True, exist_ok=True)

    with database_connection() as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_videos_created_at ON videos(created_at)"
        )


# ============================================================================
# BLOQUE 4 — RUTAS SEGURAS PARA CADA VIDEO
# Los nombres de archivo se calculan a partir de IDs UUID internos, nunca a
# partir de un nombre suministrado por el navegador ni de parámetros libres.
# ============================================================================
def valid_video_id(video_id: str) -> bool:
    """Solo permite identificadores de 32 dígitos hexadecimales."""
    return isinstance(video_id, str) and VALID_ID.fullmatch(video_id) is not None


def video_file(video_id: str) -> Path:
    """Calcula la ruta del MP4 sin aceptar secuencias como ../."""
    if not valid_video_id(video_id):
        raise ValueError("Identificador de video inválido.")
    return VIDEO_DIR / f"{video_id}.mp4"


def thumbnail_file(video_id: str) -> Path:
    """Calcula la ruta de la miniatura JPEG de forma segura."""
    if not valid_video_id(video_id):
        raise ValueError("Identificador de video inválido.")
    return THUMB_DIR / f"{video_id}.jpg"


# ============================================================================
# BLOQUE 5 — TRANSFORMACIÓN DE FILAS DE SQLITE
# Convierte los resultados de una consulta a objetos Video inmutables.
# ============================================================================
def _to_video(row: tuple | None) -> Video | None:
    """Construye un objeto Video a partir de una fila o devuelve None."""
    if row is None:
        return None
    return Video(id=row[0], title=row[1], description=row[2], created_at=row[3])


# ============================================================================
# BLOQUE 6 — LECTURA Y BÚSQUEDA DE VIDEOS
# Usa parámetros SQL (nunca concatenación de entradas del usuario), filtra
# por título o descripción y permite ordenar por fecha o alfabéticamente.
# ============================================================================
def get_video(video_id: str) -> Video | None:
    """Busca un video concreto o devuelve None si no existe."""
    if not valid_video_id(video_id):
        return None
    with database_connection() as connection:
        row = connection.execute(
            "SELECT id, title, description, created_at FROM videos WHERE id = ?",
            (video_id,),
        ).fetchone()
    return _to_video(row)


def list_videos(search: str = "", sort: str = "newest", limit: int = 1000) -> list[Video]:
    """Devuelve videos ordenados y opcionalmente filtrados por texto."""
    order = "title COLLATE NOCASE ASC, id DESC" if sort == "title" else "created_at DESC, id DESC"
    search = search.strip()[:150]
    search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{search}%"
    sql = (
        "SELECT id, title, description, created_at FROM videos "
        "WHERE title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\' "
        f"ORDER BY {order} LIMIT ?"
    )
    with database_connection() as connection:
        rows = connection.execute(sql, (pattern, pattern, max(limit, 1))).fetchall()
    return [_to_video(row) for row in rows]


# ============================================================================
# BLOQUE 6A — TOTAL DE RESULTADOS DE UNA BÚSQUEDA
# Cuenta los registros coincidentes sin traer miles de títulos al navegador.
# Permite que la galería cargue más tarjetas de forma incremental.
# ============================================================================
def count_videos(search: str = "") -> int:
    """Cuenta todos los videos que coinciden con el término de búsqueda."""
    search = search.strip()[:150]
    search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{search}%"
    with database_connection() as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM videos WHERE title LIKE ? ESCAPE '\\' "
            "OR description LIKE ? ESCAPE '\\'",
            (pattern, pattern),
        ).fetchone()
    return int(row[0])


# ============================================================================
# BLOQUE 7 — VALIDACIÓN DE LOS CAMPOS EDITORIALES
# Asegura que el título tenga texto útil y limita el tamaño de descripción.
# ============================================================================
def validate_metadata(title: str, description: str) -> tuple[str, str]:
    """Normaliza y comprueba los únicos dos campos de publicación."""
    title = title.strip()
    description = description.strip()
    if not title:
        raise ValueError("Escribe un título para el video.")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValueError(f"El título no puede superar {MAX_TITLE_LENGTH} caracteres.")
    if len(description) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(f"La descripción no puede superar {MAX_DESCRIPTION_LENGTH} caracteres.")
    return title, description


# ============================================================================
# BLOQUE 8 — CARGA TRANSACCIONAL DE VIDEOS MP4
# Guarda por fragmentos, comprueba la cabecera, crea automáticamente el JPEG
# e inserta el registro SQLite solo después de tener ambos archivos correctos.
# Si falla alguna fase, elimina los archivos parcialmente creados.
# ============================================================================
def update_video(video_id: str, title: str, description: str, created_at: datetime) -> bool:
    """Actualiza metadatos sin cambiar el MP4 ni la miniatura; guarda fecha UTC."""
    if not valid_video_id(video_id):
        raise ValueError("Identificador de video inválido.")
    title, description = validate_metadata(title, description)
    if not isinstance(created_at, datetime) or created_at.utcoffset() is None:
        raise ValueError("La fecha debe incluir una zona horaria.")
    timestamp = created_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
    with database_connection() as connection:
        result = connection.execute(
            "UPDATE videos SET title = ?, description = ?, created_at = ? WHERE id = ?",
            (title, description, timestamp, video_id),
        )
    return result.rowcount == 1


def add_video(uploaded_file: BinaryIO, filename: str, title: str, description: str) -> Video:
    """Publica un MP4 y devuelve su registro, o revierte en caso de error."""
    title, description = validate_metadata(title, description)
    if Path(filename).suffix.lower() != ".mp4":
        raise ValueError("Solo se permiten archivos con extensión .mp4.")

    video_id = uuid4().hex
    target_video = video_file(video_id)
    target_thumb = thumbnail_file(video_id)
    written = 0

    try:
        uploaded_file.seek(0)
        if not has_mp4_signature(uploaded_file.read(64)):
            raise ValueError("El archivo no tiene una cabecera MP4 válida.")
        uploaded_file.seek(0)

        with target_video.open("xb") as output:
            while True:
                chunk = uploaded_file.read(CHUNK_SIZE)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_VIDEO_BYTES:
                    raise ValueError("El video supera el límite de tamaño permitido.")
                output.write(chunk)

        if written == 0:
            raise ValueError("El archivo está vacío.")

        create_thumbnail(target_video, target_thumb)
        created_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")

        with database_connection() as connection:
            connection.execute(
                "INSERT INTO videos (id, title, description, created_at) VALUES (?, ?, ?, ?)",
                (video_id, title, description, created_at),
            )

        return Video(video_id, title, description, created_at)
    except Exception:
        target_video.unlink(missing_ok=True)
        target_thumb.unlink(missing_ok=True)
        raise


# ============================================================================
# BLOQUE 9 — ELIMINACIÓN DE VIDEO Y METADATOS
# Primero mueve el MP4 y JPEG a un área temporal (pueden restaurarse), luego
# borra la fila SQL. Si falla SQL, los archivos vuelven a su lugar original.
# Después de confirmar SQLite, elimina definitivamente los temporales.
# ============================================================================
def delete_video(video_id: str) -> bool:
    """Elimina registro, MP4 y JPEG; devuelve False si el ID no existe."""
    if not valid_video_id(video_id):
        return False
    if get_video(video_id) is None:
        return False

    staging: list[tuple[Path, Path]] = []
    try:
        for source in (video_file(video_id), thumbnail_file(video_id)):
            if source.exists():
                staged = TRASH_DIR / f"{uuid4().hex}.removed"
                source.replace(staged)
                staging.append((source, staged))

        with database_connection() as connection:
            result = connection.execute("DELETE FROM videos WHERE id = ?", (video_id,))
            if result.rowcount != 1:
                raise RuntimeError("El video cambió mientras se intentaba eliminar.")
    except Exception:
        for source, staged in reversed(staging):
            if staged.exists():
                staged.replace(source)
        raise

    # La transacción SQL ya terminó: ninguno de estos archivos es accesible
    # desde la galería. Si falla la limpieza, se puede retirar .trash luego.
    failures = []
    for _, staged in staging:
        try:
            staged.unlink(missing_ok=True)
        except OSError as error:
            failures.append(str(error))
    if failures:
        raise RuntimeError("Registro eliminado; hay temporales por limpiar en data/.trash.")

    return True

"""Validación de MP4 y generación de miniaturas de video."""

# ============================================================================
# BLOQUE 1 — DEPENDENCIAS PARA PROCESAR IMÁGENES Y VIDEOS
# imageio-ffmpeg ofrece un ejecutable FFmpeg para las plataformas principales.
# Pillow ajusta el fotograma a un thumbnail uniforme de 16:9.
# ============================================================================
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageOps


# ============================================================================
# BLOQUE 2 — RECONOCIMIENTO BÁSICO DEL CONTENEDOR MP4
# La extensión subida no demuestra que el contenido sea un MP4. Se exige la
# marca 'ftyp' al inicio del archivo; FFmpeg realiza después la validación
# real de que el archivo contiene un video decodificable.
# ============================================================================
def has_mp4_signature(first_bytes: bytes) -> bool:
    """Confirma la cabecera habitual de un contenedor ISO Base Media/MP4."""
    return len(first_bytes) >= 12 and first_bytes[4:8] == b"ftyp"


# ============================================================================
# BLOQUE 3 — EXTRACCIÓN AUTOMÁTICA DEL FOTOGRAMA
# Intenta una imagen del segundo 1 y, para videos muy cortos, vuelve a intentar
# desde el principio. No ejecuta comandos del usuario: subprocess recibe una
# lista fija de argumentos y rutas internas creadas por MyTube.
# ============================================================================
def _extract_frame(video_path: Path, output_path: Path, seconds: int) -> bool:
    """Pide a FFmpeg un fotograma JPEG y verifica que se produjo."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-y",
        "-ss", str(seconds),
        "-i", str(video_path),
        "-frames:v", "1",
        "-vf", "scale=960:-2",
        "-q:v", "3",
        str(output_path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
        return result.returncode == 0 and output_path.is_file() and output_path.stat().st_size > 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# ============================================================================
# BLOQUE 4 — CREACIÓN Y OPTIMIZACIÓN DEL THUMBNAIL
# Recorta el fotograma al centro a 960x540 y guarda un JPEG comprimido; si no
# se puede crear, detiene la publicación para no dejar videos sin miniatura.
# ============================================================================
def create_thumbnail(video_path: Path, thumbnail_path: Path) -> None:
    """Genera un JPEG 16:9 o lanza ValueError si el video es inválido."""
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_frame = thumbnail_path.with_suffix(".frame.jpg")

    try:
        for seconds in (1, 0):
            temporary_frame.unlink(missing_ok=True)
            if not _extract_frame(video_path, temporary_frame, seconds):
                continue

            try:
                with Image.open(temporary_frame) as frame:
                    rgb_frame = ImageOps.exif_transpose(frame).convert("RGB")
                    thumbnail = ImageOps.fit(
                        rgb_frame,
                        (960, 540),
                        method=Image.Resampling.LANCZOS,
                        centering=(0.5, 0.5),
                    )
                    thumbnail.save(thumbnail_path, format="JPEG", quality=85, optimize=True)
                return
            except (OSError, ValueError):
                continue

        raise ValueError("No se pudo leer el MP4 ni generar su miniatura.")
    finally:
        temporary_frame.unlink(missing_ok=True)

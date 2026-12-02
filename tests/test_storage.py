"""Pruebas automáticas de operaciones locales de MyTube."""

# ============================================================================
# BLOQUE 1 — DEPENDENCIAS Y PREPARACIÓN DEL REPOSITORIO TEMPORAL
# Cada prueba utiliza carpetas aisladas; nunca modifica los videos reales.
# ============================================================================
import io
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import imageio_ffmpeg
import pytest

from mytube import storage
from mytube.media import has_mp4_signature


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Redirige las rutas de la aplicación a un espacio temporal de prueba."""
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(storage, "VIDEO_DIR", tmp_path / "data" / "videos")
    monkeypatch.setattr(storage, "TRASH_DIR", tmp_path / "data" / ".trash")
    monkeypatch.setattr(storage, "THUMB_DIR", tmp_path / "static" / "thumbs")
    monkeypatch.setattr(storage, "DATABASE_PATH", tmp_path / "data" / "test.sqlite3")
    storage.initialize_repository()
    return tmp_path


# ============================================================================
# BLOQUE 2 — CREACIÓN DE UN MP4 REAL PARA LA PRUEBA
# FFmpeg crea un clip de 2 segundos, suficiente para confirmar la extracción
# automática de su fotograma sin depender de archivos de terceros.
# ============================================================================
@pytest.fixture
def demo_mp4(tmp_path):
    """Devuelve un video MP4 reproducible generado con FFmpeg."""
    target = tmp_path / "demo.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    result = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-f", "lavfi", "-i", "color=c=#bd657a:s=480x270:r=12:d=2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(target),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip("El ejecutable FFmpeg no pudo crear el video de prueba.")
    return target.read_bytes()


# ============================================================================
# BLOQUE 3 — VALIDACIONES DE MP4 Y DE LAS ENTRADAS DEL USUARIO
# Confirma que no se aceptan archivos falsos, títulos vacíos ni rutas libres.
# ============================================================================
def test_rejects_fake_mp4(repo):
    """Un archivo con extensión MP4 y contenido inválido debe rechazarse."""
    with pytest.raises(ValueError, match="cabecera MP4"):
        storage.add_video(io.BytesIO(b"no es un video"), "falso.mp4", "Título", "Desc")
    assert storage.list_videos() == []
    assert not list(storage.VIDEO_DIR.glob("*.mp4"))


def test_rejects_invalid_id_and_metadata(repo):
    """No permite rutas relativas ni títulos vacíos."""
    assert storage.get_video("../../secret") is None
    with pytest.raises(ValueError):
        storage.video_file("../../secret")
    with pytest.raises(ValueError, match="título"):
        storage.add_video(io.BytesIO(b""), "video.mp4", "  ", "Texto")
    assert has_mp4_signature(b"bad data") is False


# ============================================================================
# BLOQUE 4 — ALTA, BÚSQUEDA Y ELIMINACIÓN COMPLETA
# Comprueba que el MP4 y thumbnail aparecen al subir y desaparecen al borrar,
# junto con su fila SQLite. También verifica búsqueda por descripción.
# ============================================================================
def test_upload_search_delete(repo, demo_mp4):
    """Ejecuta el ciclo de vida completo de un video real de prueba."""
    video = storage.add_video(
        io.BytesIO(demo_mp4), "mi_video.mp4", "Viaje de prueba", "Playa al atardecer"
    )
    file_path = storage.video_file(video.id)
    thumb_path = storage.thumbnail_file(video.id)
    assert file_path.is_file()
    assert thumb_path.is_file()
    assert file_path.read_bytes() == demo_mp4
    assert thumb_path.read_bytes().startswith(b"\xff\xd8")
    assert storage.get_video(video.id) == video
    assert len(storage.list_videos(search="playa")) == 1
    assert storage.count_videos(search="playa") == 1
    assert len(storage.list_videos(search="NO EXISTE")) == 0
    assert len(storage.list_videos(sort="title")) == 1

    assert storage.delete_video(video.id) is True
    assert storage.delete_video(video.id) is False
    assert storage.get_video(video.id) is None
    assert not file_path.exists()
    assert not thumb_path.exists()
    assert list(storage.TRASH_DIR.iterdir()) == []


# ============================================================================
# BLOQUE 5 — PRUEBA DE BÚSQUEDA LITERAL
# Los caracteres especiales de LIKE deben tratarse como texto, no como
# comodines que devuelvan resultados adicionales.
# ============================================================================
def test_search_treats_wildcards_as_literals(repo, demo_mp4):
    """Busca el símbolo % como carácter textual y no como operador SQL."""
    storage.add_video(io.BytesIO(demo_mp4), "clip.mp4", "100% video", "Texto")
    storage.add_video(io.BytesIO(demo_mp4), "otro.mp4", "Otro video", "Texto")
    assert storage.count_videos("%") == 1
    assert len(storage.list_videos(search="%")) == 1


def test_update_preserves_files_and_changes_search_and_order(repo, demo_mp4):
    original = storage.add_video(io.BytesIO(demo_mp4), "clip.mp4", "Original", "Antes")
    other = storage.add_video(io.BytesIO(demo_mp4), "otro.mp4", "Otro", "Texto")
    mp4 = storage.video_file(original.id).read_bytes()
    thumbnail = storage.thumbnail_file(original.id).read_bytes()
    date = datetime(2001, 2, 3, 12, 30, tzinfo=timezone(timedelta(hours=-4)))
    assert storage.update_video(original.id, " Nuevo título ", " Nueva descripción ", date)
    updated = storage.get_video(original.id)
    assert updated.title == "Nuevo título"
    assert updated.description == "Nueva descripción"
    assert updated.created_at == "2001-02-03T16:30:00.000000+00:00"
    assert storage.list_videos(search="Nueva descripción") == [updated]
    assert storage.list_videos()[0].id == other.id
    assert storage.video_file(original.id).read_bytes() == mp4
    assert storage.thumbnail_file(original.id).read_bytes() == thumbnail
    with pytest.raises(ValueError):
        storage.update_video(original.id, " ", "", date)
    with pytest.raises(ValueError):
        storage.update_video(original.id, "Título", "", datetime(2001, 1, 1))
    assert storage.get_video(original.id) == updated
    assert storage.update_video("0" * 32, "Título", "", date) is False

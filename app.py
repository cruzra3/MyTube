"""MyTube: galería y reproductor MP4 con administración en computadora."""

# ============================================================================
# BLOQUE 1 — DEPENDENCIAS Y CONFIGURACIÓN DE STREAMLIT
# Inicializa la página antes de dibujar controles. Se importan funciones
# específicas para mantener independientes presentación, videos y base de datos.
# ============================================================================
import hmac
import logging
import os
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import streamlit as st

from mytube.config import MAX_DESCRIPTION_LENGTH, MAX_TITLE_LENGTH, MAX_VIDEO_MB
from mytube.storage import (
    add_video,
    count_videos,
    delete_video,
    get_video,
    initialize_repository,
    list_videos,
    update_video,
    video_file,
)
from mytube.ui import (
    apply_styles,
    render_empty,
    render_gallery,
    render_header,
    render_page_heading,
    render_related,
    render_sidebar,
    render_video_text,
)

st.set_page_config(
    page_title="MyTube · Galería de videos",
    page_icon="▶️",
    layout="wide",
    initial_sidebar_state="auto",
)


# ============================================================================
# BLOQUE 2 — DETECCIÓN DE DISPOSITIVOS MÓVILES
# El servidor consulta User-Agent y Client Hints. La función es deliberadamente
# conservadora: bloquea iPhone, Android, iPad y navegadores móviles conocidos.
# Los encabezados pueden falsearse (por ejemplo con "sitio de escritorio");
# por ello la comprobación NO sustituye la contraseña de administrador.
# ============================================================================
def is_mobile_device(headers) -> bool:
    """Estima si la sesión corresponde a un teléfono o una tableta."""
    user_agent = (headers.get("user-agent", "") or "").lower()
    mobile_hint = (headers.get("sec-ch-ua-mobile", "") or "").strip()
    mobile_signatures = (
        "iphone", "ipad", "ipod", "android", "windows phone", "blackberry",
        "opera mini", "iemobile", "webos", "kindle", "silk/", "mobile", "tablet",
    )
    return mobile_hint == "?1" or any(signature in user_agent for signature in mobile_signatures)


# ============================================================================
# BLOQUE 3 — CONTRASEÑA DE ADMINISTRACIÓN
# Lee primero MYTUBE_ADMIN_PASSWORD del entorno y luego st.secrets. No hay
# contraseña predeterminada para impedir que terceros borren videos por error.
# El inicio de sesión se mantiene solo en el estado de la sesión actual.
# ============================================================================
def admin_password() -> str:
    """Busca la contraseña configurada sin exponerla en la interfaz."""
    configured = os.getenv("MYTUBE_ADMIN_PASSWORD", "")
    if configured:
        return configured
    try:
        return str(st.secrets.get("MYTUBE_ADMIN_PASSWORD", ""))
    except (FileNotFoundError, RuntimeError, KeyError):
        return ""


def require_admin_login() -> bool:
    """Exige autenticación antes de mostrar formularios administrativos."""
    secret = admin_password()
    if not secret:
        with st.container(key="mt_missing_admin_password"):
            st.markdown(
                "<style>"
                ".st-key-mt_missing_admin_password [data-testid='stAlert'] "
                "[data-testid='stMarkdownContainer'] p { color: #FFFFFF !important; }"
                "</style>",
                unsafe_allow_html=True,
            )
            st.error("Antes de administrar, configura MYTUBE_ADMIN_PASSWORD en el servidor o en .streamlit/secrets.toml.")
        st.caption("El archivo README.md explica cómo establecer una contraseña segura.")
        return False

    if st.session_state.get("mytube_admin_authenticated", False):
        return True

    st.info("La subida y eliminación de videos requieren contraseña de administrador.")
    with st.form("mytube_login_form"):
        attempted = st.text_input("Contraseña de administrador", type="password")
        login = st.form_submit_button("Entrar", type="primary")

    if login:
        if hmac.compare_digest(attempted.encode(), secret.encode()):
            st.session_state["mytube_admin_authenticated"] = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta.")
    return False


# ============================================================================
# BLOQUE 4 — LECTURA DE LA NAVEGACIÓN Y ENLACES COMPARTIBLES
# ?view=home muestra el catálogo; ?view=admin abre administración; ?v=ID
# abre un video y permite compartir directamente esa página.
# ============================================================================
def route_from_query() -> tuple[str, str]:
    """Obtiene la ruta a partir de parámetros conocidos de la URL."""
    video_id = str(st.query_params.get("v", ""))
    if video_id:
        return "watch", video_id
    if str(st.query_params.get("view", "home")) == "admin":
        return "admin", ""
    return "home", ""


def shareable_url(video_id: str) -> str:
    """Construye un enlace directo sin arrastrar la búsqueda actual."""
    current = urlsplit(st.context.url)
    return urlunsplit((current.scheme, current.netloc, current.path, f"v={video_id}", ""))


# ============================================================================
# BLOQUE 5 — PÁGINA PRINCIPAL, BÚSQUEDA Y ORDENACIÓN
# Ofrece cuadrícula de miniaturas con títulos, un buscador en tiempo real y
# orden por fecha o alfabético. No agrega funciones excluidas de YouTube.
# ============================================================================
def show_home_page() -> None:
    """Renderiza la biblioteca de videos con filtro y ordenación."""
    render_page_heading("Explora tu galería", "Todos tus videos MP4 en un solo lugar.")
    col_search, col_sort = st.columns([3, 1], gap="medium")
    with col_search:
        search = st.text_input(
            "Buscar videos",
            placeholder="🔎  Buscar por título o descripción...",
            key="mt_search",
        )
    with col_sort:
        sort_label = st.selectbox("Ordenar por", ["Más recientes", "Título A–Z"])

    filter_key = (search, sort_label)
    if st.session_state.get("mt_filter_key") != filter_key:
        st.session_state["mt_filter_key"] = filter_key
        st.session_state["mt_visible_videos"] = 24

    total = count_videos(search)
    visible = st.session_state.get("mt_visible_videos", 24)
    videos = list_videos(
        search=search,
        sort="title" if sort_label == "Título A–Z" else "newest",
        limit=visible,
    )
    st.markdown(
        f'<div class="mt-count">{total} video{"s" if total != 1 else ""} en la galería</div>',
        unsafe_allow_html=True,
    )
    if videos:
        render_gallery(videos)
        if len(videos) < total and st.button("Cargar más videos"):
            st.session_state["mt_visible_videos"] = visible + 24
            st.rerun()
    else:
        render_empty(searching=bool(search.strip()))


# ============================================================================
# BLOQUE 6 — REPRODUCCIÓN Y VIDEOS RELACIONADOS
# Usa el reproductor HTML5 nativo que Streamlit proporciona mediante st.video.
# El navegador ofrece pausa, volumen, barra de tiempo y pantalla completa.
# A la derecha muestra otros videos. En teléfonos se apilan las columnas.
# ============================================================================
def show_watch_page(video_id: str) -> None:
    """Presenta el MP4 seleccionado con título, descripción y relacionados."""
    video = get_video(video_id)
    if video is None:
        st.warning("Ese video no existe o ya fue eliminado.")
        st.markdown('[Regresar a Inicio](?view=home)')
        return

    file_path = video_file(video.id)
    if not file_path.is_file():
        st.error("El video existe en la base de datos, pero falta su archivo MP4.")
        return

    st.markdown('[← Volver a la galería](?view=home)')
    main, side = st.columns([2.6, 1], gap="large")

    with main:
        st.video(str(file_path), format="video/mp4", autoplay=False)
        render_video_text(video)
        with st.popover("Compartir enlace"):
            st.caption("Copia este enlace para abrir el video directamente.")
            st.code(shareable_url(video.id), language=None)

    with side:
        st.markdown("**Seguir explorando**")
        related = [candidate for candidate in list_videos(limit=9) if candidate.id != video.id][:8]
        render_related(related)


# ============================================================================
# BLOQUE 7 — FORMULARIO ÚNICO DE SUBIDA
# La navegación contiene un solo acceso 'Subir video'. Dentro del formulario,
# el usuario elige un MP4, escribe únicamente título y descripción y pulsa
# 'Publicar video'. El thumbnail se genera y guarda automáticamente.
# ============================================================================
def show_upload_form() -> None:
    """Gestiona el formulario de publicación y sus mensajes de validación."""
    st.markdown("### Publicar un video")
    st.caption(f"Formato: MP4. Tamaño máximo: {MAX_VIDEO_MB} MB. Miniatura automática.")

    with st.form("mt_video_upload", clear_on_submit=True):
        uploaded = st.file_uploader("Archivo MP4", type=["mp4"], accept_multiple_files=False)
        title = st.text_input("Título", max_chars=MAX_TITLE_LENGTH, placeholder="Título del video")
        description = st.text_area(
            "Descripción",
            max_chars=MAX_DESCRIPTION_LENGTH,
            height=145,
            placeholder="Escribe una descripción para el video...",
        )
        submitted = st.form_submit_button("Publicar video", type="primary", width="stretch")

    if submitted:
        if uploaded is None:
            st.error("Selecciona un archivo MP4 antes de publicar.")
        else:
            try:
                with st.spinner("Guardando el MP4 y creando la miniatura..."):
                    video = add_video(uploaded, uploaded.name, title, description)
                st.success(f"«{video.title}» se publicó correctamente y ya está en la galería.")
                st.markdown(f'[▶ Ver el video publicado](?v={video.id})')
            except (ValueError, OSError) as error:
                st.error(f"No se pudo publicar: {error}")
            except Exception:
                logging.exception("Falló la publicación de un video en MyTube")
                st.error("Ocurrió un error al guardar el video. Consulta los registros del servidor.")


# ============================================================================
# BLOQUE 8 — SELECCIÓN Y CONFIRMACIÓN PARA BORRAR
# El borrado es deliberado: primero se escoge un video y después se confirma.
# El servicio delete_video elimina la fila SQLite, el MP4 y el thumbnail JPG.
# ============================================================================
def show_edit_form() -> None:
    """Permite mantener los datos de un video desde la administración."""
    st.markdown("### Editar información del video")
    search = st.text_input("Buscar video para editar", key="mt_edit_search")
    videos = list_videos(search=search, sort="title", limit=500)
    if not videos:
        st.info("No hay videos que coincidan con la búsqueda.")
        return
    options = {video.id: video for video in videos}
    if st.session_state.get("mt_edit_choice") not in options:
        st.session_state.pop("mt_edit_choice", None)
    selected_id = st.selectbox(
        "Selecciona el video que deseas editar",
        options=list(options),
        format_func=lambda key: f"{options[key].title} · {key[:8]}",
        key="mt_edit_choice",
    )
    selected = options[selected_id]
    local_zone = ZoneInfo("America/Puerto_Rico")
    uploaded_at = datetime.fromisoformat(selected.created_at).astimezone(local_zone)
    with st.form(f"mt_edit_{selected.id}"):
        title = st.text_input("Título", value=selected.title, max_chars=MAX_TITLE_LENGTH)
        description = st.text_area(
            "Descripción", value=selected.description,
            max_chars=MAX_DESCRIPTION_LENGTH, height=145,
        )
        date = st.date_input("Fecha de subida", value=uploaded_at.date(), min_value=None, max_value=None)
        time = st.time_input("Hora de subida (Puerto Rico, UTC−4)", value=uploaded_at.time(), step=60)
        st.caption("Cambiar la fecha modifica el orden de los videos más recientes.")
        submitted = st.form_submit_button("Guardar cambios", type="primary")
    if submitted:
        try:
            created_at = datetime.combine(date, time, tzinfo=local_zone)
            if update_video(selected.id, title, description, created_at):
                st.session_state["mt_flash"] = "Información del video actualizada."
                st.rerun()
            else:
                st.warning("El video ya no existe. Actualiza la selección.")
        except ValueError as error:
            st.error(str(error))
        except Exception:
            logging.exception("Falló la actualización de un video en MyTube")
            st.error("No se pudieron guardar los cambios. Consulta los registros del servidor.")


def show_delete_form() -> None:
    """Permite eliminar definitivamente un video, con confirmación explícita."""
    st.markdown("### Eliminar un video")
    st.caption("El borrado retira el video del repositorio y de la base de datos SQLite.")
    deletion_search = st.text_input(
        "Buscar video para eliminar",
        placeholder="Escribe parte del título o descripción...",
        key="mt_delete_search",
    )
    videos = list_videos(search=deletion_search, sort="title", limit=500)
    if not videos:
        st.info("No hay videos para eliminar.")
        return

    options = {video.id: video for video in videos}
    if st.session_state.get("mt_delete_choice") not in options:
        st.session_state.pop("mt_delete_choice", None)
    selected_id = st.selectbox(
        "Selecciona el video que deseas borrar",
        options=list(options),
        format_func=lambda key: options[key].title,
        key="mt_delete_choice",
    )
    selected = options[selected_id]
    st.markdown(f"**Título:** {selected.title}")
    st.write(f"**Descripción:** {selected.description or 'Sin descripción'}")

    confirmed = st.checkbox(
        "Confirmo que quiero eliminar permanentemente este MP4, su miniatura y su registro.",
        key=f"mt_confirm_{selected.id}",
    )
    if st.button("Eliminar video", type="primary", disabled=not confirmed):
        try:
            if delete_video(selected.id):
                st.session_state["mt_flash"] = "Video, miniatura y registro eliminados."
                st.rerun()
            else:
                st.warning("El video seleccionado ya no existe.")
        except (OSError, RuntimeError) as error:
            st.error(f"No se pudo completar la eliminación: {error}")


# ============================================================================
# BLOQUE 9 — PÁGINA DE ADMINISTRACIÓN (ESCRITORIO)
# Solo en computadoras y tras autenticación se crean los controles de alta
# y baja. No existe una página independiente llamada 'Mis videos'.
# ============================================================================
def show_admin_page(is_mobile: bool) -> None:
    """Enruta la administración a formularios protegidos para escritorio."""
    if is_mobile:
        st.warning("En celulares y tabletas MyTube solo permite ver y buscar videos.")
        st.markdown('[Regresar a Inicio](?view=home)')
        return

    render_page_heading("Subir video", "Administra tu galería desde una computadora.")
    if not require_admin_login():
        return

    top_left, top_right = st.columns([4, 1])
    with top_right:
        if st.button("Cerrar sesión", width="stretch"):
            st.session_state.pop("mytube_admin_authenticated", None)
            st.rerun()

    if st.session_state.get("mt_flash"):
        st.success(st.session_state.pop("mt_flash"))

    upload_tab, edit_tab, delete_tab = st.tabs(["Subir video", "Editar información", "Eliminar video"])
    with upload_tab:
        show_upload_form()
    with edit_tab:
        show_edit_form()
    with delete_tab:
        show_delete_form()


# ============================================================================
# BLOQUE 10 — PUNTO DE ENTRADA PRINCIPAL
# Prepara el almacenamiento, detecta el tipo de cliente y muestra la ruta
# seleccionada. Cada solicitud administrativa vuelve a verificar el móvil.
# ============================================================================
def main() -> None:
    """Inicia MyTube y despacha a la página solicitada."""
    initialize_repository()
    apply_styles()
    route, video_id = route_from_query()
    mobile = is_mobile_device(st.context.headers)
    render_sidebar(is_mobile=mobile, section=route)
    render_header()

    if route == "watch":
        show_watch_page(video_id)
    elif route == "admin":
        show_admin_page(is_mobile=mobile)
    else:
        show_home_page()


# ============================================================================
# BLOQUE 11 — EJECUCIÓN COMO APLICACIÓN STREAMLIT
# Facilita el comando 'streamlit run app.py' desde la raíz del proyecto.
# ============================================================================
if __name__ == "__main__":
    main()

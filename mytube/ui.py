"""Diseño visual de MyTube inspirado en la galería de referencia."""

# ============================================================================
# BLOQUE 1 — IMPORTACIONES Y UTILIDADES DE ESCAPE HTML
# Todos los títulos y descripciones procedentes del usuario se escapan
# antes de incorporarlos a HTML para evitar inyección de código.
# ============================================================================
from html import escape
from urllib.parse import quote

import streamlit as st

from mytube.storage import Video


# ============================================================================
# BLOQUE 2 — HOJA DE ESTILOS GLOBAL Y RESPONSIVA
# Reproduce los tonos azul pizarra y coral, el fondo diagonal y las tarjetas
# de la referencia. Usa CSS Grid para mostrar 4 columnas en escritorio, 2
# en tableta y 1 en teléfonos. No incluye JavaScript de terceros.
# ============================================================================
STYLE = r"""
<style>
/* 2.1 — Variables de color, tipografía y fondo diagonal. */
:root {
    --mt-navy: #30475e;
    --mt-navy-deep: #21364a;
    --mt-coral: #ff575c;
    --mt-text: #f8fafc;
    --mt-muted: #cad6e0;
    --mt-border: rgba(255, 255, 255, 0.17);
}
html, body, [data-testid="stAppViewContainer"], .stApp {
    background: linear-gradient(150deg,
        #30475e 0%,
        #30475e 54%,
        #ff575c 54.15%,
        #ff575c 100%) fixed !important;
    color: var(--mt-text);
}
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stMainBlockContainer"] {
    max-width: 1510px;
    padding-top: 1.25rem;
    padding-bottom: 5rem;
}
[data-testid="stSidebar"] {
    background: #1d3145 !important;
    border-right: 1px solid var(--mt-border);
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1.6rem;
}
#MainMenu, footer { visibility: hidden; }

/* 2.2 — Logotipo MyTube y cabecera. */
.mt-top-bar {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:16px;
    margin:0 0 18px;
    padding:3px 0 16px;
    border-bottom:1px solid rgba(255,255,255,.16);
}
.mt-brand {
    display:inline-flex;
    align-items:center;
    gap:5px;
    font-weight:850;
    font-size:clamp(1.7rem, 3vw, 2.2rem);
    color:white !important;
    text-decoration:none !important;
    letter-spacing:-1.1px;
}
.mt-brand span {
    background:var(--mt-coral);
    border-radius:10px;
    padding:1px 10px 4px;
    box-shadow:0 3px 12px rgba(0,0,0,.12);
}
.mt-kicker {
    font-size:.71rem;
    letter-spacing:2.1px;
    text-transform:uppercase;
    color:#fff;
    opacity:.83;
    font-weight:750;
}
.mt-heading {
    margin:3px 0 5px;
    font-size:clamp(1.55rem, 3.1vw, 2.65rem);
    font-weight:790;
    line-height:1.12;
    letter-spacing:-.75px;
}
.mt-subheading {
    margin:0 0 20px;
    color:#e4edf3;
    font-size:.98rem;
}

/* 2.3 — Navegación lateral: Inicio y único acceso para subir videos. */
.mt-sidebrand { font-size:1.75rem; font-weight:900; margin:0 0 24px; }
.mt-sidebrand span { color:var(--mt-coral); }
.mt-navitem {
    display:flex;
    align-items:center;
    gap:12px;
    border-radius:10px;
    color:#f6fafc !important;
    text-decoration:none !important;
    padding:12px 14px;
    font-weight:670;
    margin:7px 0;
    border:1px solid transparent;
}
.mt-navitem:hover, .mt-navitem.active {
    border-color:rgba(255,255,255,.2);
    background:rgba(255,255,255,.13);
}
.mt-navitem svg { width:19px; height:19px; flex-shrink:0; }
.mt-sidenote { color:#bdcfdb; font-size:.79rem; line-height:1.5; margin-top:25px; }

/* 2.4 — Galería semejante a la captura: 4 columnas en escritorio. */
.mt-gallery {
    display:grid;
    grid-template-columns:repeat(4, minmax(0, 1fr));
    gap:19px 17px;
    margin:16px 0 30px;
}
.mt-card {
    display:block;
    overflow:hidden;
    border-radius:8px;
    background:rgba(26,44,61,.9);
    border:1px solid rgba(255,255,255,.12);
    text-decoration:none !important;
    color:#fff !important;
    box-shadow:0 5px 14px rgba(0,0,0,.12);
    transition:transform .18s ease, box-shadow .18s ease;
}
.mt-card:hover, .mt-card:focus-visible {
    transform:translateY(-3px);
    box-shadow:0 12px 27px rgba(0,0,0,.26);
    outline:1px solid rgba(255,255,255,.5);
}
.mt-card-visual { position:relative; width:100%; aspect-ratio:16/9; overflow:hidden; }
.mt-card-visual img { width:100%; height:100%; object-fit:cover; display:block; }
.mt-play {
    position:absolute; left:12px; bottom:12px; width:38px; height:38px;
    display:flex; justify-content:center; align-items:center;
    background:rgba(15,31,46,.79); border:1px solid rgba(255,255,255,.6);
    color:white; border-radius:50%; font-size:18px; padding-left:2px;
}
.mt-card:hover .mt-play { background:var(--mt-coral); }
.mt-card-title {
    min-height:62px;
    padding:11px 12px 13px;
    font-size:.93rem;
    font-weight:700;
    line-height:1.35;
    overflow-wrap:anywhere;
    display:-webkit-box;
    -webkit-line-clamp:2;
    -webkit-box-orient:vertical;
    overflow:hidden;
}
.mt-count { font-size:.83rem; color:#f2f5f8; opacity:.9; margin-top:12px; }

/* 2.5 — Tarjetas relacionadas en la página de reproducción. */
.mt-related { display:flex; flex-direction:column; gap:11px; margin-top:15px; }
.mt-related-item {
    display:flex;
    align-items:center;
    gap:12px;
    padding:8px;
    background:rgba(26,44,61,.86);
    border-radius:9px;
    color:white !important;
    text-decoration:none !important;
    border:1px solid rgba(255,255,255,.12);
}
.mt-related-item:hover { background:rgba(26,44,61,1); }
.mt-related-item img { width:42%; max-width:140px; aspect-ratio:16/9; object-fit:cover; border-radius:5px; }
.mt-related-item span { font-size:.86rem; font-weight:700; line-height:1.35; overflow-wrap:anywhere; }
.mt-video-title { font-size:clamp(1.35rem, 2vw, 1.8rem); font-weight:850; margin:12px 0 10px; }
.mt-description {
    background:rgba(19,35,49,.78);
    border:1px solid rgba(255,255,255,.14);
    padding:17px 19px;
    line-height:1.65;
    border-radius:10px;
    color:#e9f0f5;
    overflow-wrap:anywhere;
    white-space:pre-wrap;
}
.mt-empty {
    background:rgba(22,41,57,.84);
    border:1px solid rgba(255,255,255,.22);
    border-radius:15px;
    padding:38px 28px;
    margin-top:18px;
    text-align:center;
}
.mt-empty strong { font-size:1.25rem; }
.mt-empty p { color:#e4eaf0; margin-top:8px; }

/* 2.6 — Controles nativos: formularios, búsqueda, botones y pestañas. */
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] > div > div {
    background:rgba(20,36,50,.92) !important;
    color:white !important;
    border-color:rgba(255,255,255,.22) !important;
    border-radius:9px !important;
}
[data-testid="stForm"] {
    border-radius:15px !important;
    background:rgba(19,35,49,.9) !important;
    border:1px solid rgba(255,255,255,.2) !important;
    padding:24px !important;
}
[data-testid="stFileUploader"] {
    background:rgba(255,255,255,.05);
    border-radius:10px;
    padding:10px;
}
[data-testid="stButton"] button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {
    background:var(--mt-coral) !important;
    border-color:var(--mt-coral) !important;
    color:white !important;
}
[data-testid="stVideo"] { border-radius:10px; overflow:hidden; }

/* 2.7 — Diseño adaptable; la administración desaparece en pantallas pequeñas. */
@media (max-width:1120px) {
    .mt-gallery { grid-template-columns:repeat(3, minmax(0,1fr)); }
}
@media (max-width:820px) {
    .mt-gallery { grid-template-columns:repeat(2, minmax(0,1fr)); gap:13px; }
    [data-testid="stMainBlockContainer"] { padding-left:1rem; padding-right:1rem; }
}
@media (max-width:600px) {
    .mt-gallery { grid-template-columns:repeat(1, minmax(0,1fr)); gap:15px; }
    .mt-top-bar { margin-top:1rem; }
    .mt-kicker { font-size:.6rem; letter-spacing:1.3px; }
    .mt-card-title { min-height:55px; }
    .mt-desktop-admin { display:none !important; }
    .mt-sidebrand { margin-bottom:12px; }
    .mt-heading { font-size:1.75rem; }
}
</style>
"""


# ============================================================================
# BLOQUE 3 — APLICACIÓN DE CSS
# Inyecta la hoja de estilos una vez en cada ejecución de la página.
# ============================================================================
def apply_styles() -> None:
    """Muestra los estilos globales sin cargar archivos CSS externos."""
    st.markdown(STYLE, unsafe_allow_html=True)


# ============================================================================
# BLOQUE 4 — CABECERA Y ENLACES DE NAVEGACIÓN
# Los enlaces usan parámetros de URL fáciles de compartir. El acceso a
# administración solo aparece si el cliente no es un dispositivo móvil.
# ============================================================================
def render_header() -> None:
    """Presenta el logotipo y el encabezado de la aplicación."""
    st.markdown(
        '<div class="mt-top-bar">'
        '<a class="mt-brand" href="?view=home">My<span>Tube</span></a>'
        '<span class="mt-kicker">Tu cine · Tus videos · A tu ritmo</span>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_sidebar(is_mobile: bool, section: str) -> None:
    """Dibuja Inicio y un único acceso a la página de subir video."""
    home_cls = " active" if section == "home" else ""
    admin_cls = " active" if section == "admin" else ""
    home_icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z"/><path d="M9 21v-8h6v8"/></svg>'
    upload_icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 16V3m-5 5 5-5 5 5"/><path d="M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/></svg>'

    with st.sidebar:
        st.markdown('<div class="mt-sidebrand">My<span>Tube</span></div>', unsafe_allow_html=True)
        st.markdown(
            f'<a class="mt-navitem{home_cls}" href="?view=home">{home_icon} Inicio</a>',
            unsafe_allow_html=True,
        )
        if not is_mobile:
            st.markdown(
                f'<a class="mt-navitem mt-desktop-admin{admin_cls}" href="?view=admin">'
                f'{upload_icon} Subir video</a>',
                unsafe_allow_html=True,
            )
        st.markdown(
            '<div class="mt-sidenote">Videos MP4 con reproducción directa. '
            'En celulares puedes explorar y reproducir; la administración '
            'solo está disponible en computadoras.</div>',
            unsafe_allow_html=True,
        )


# ============================================================================
# BLOQUE 5 — ENCABEZADOS DE PÁGINAS
# Separa el estilo visual de la lógica de búsqueda y almacenamiento.
# ============================================================================
def render_page_heading(title: str, subtitle: str) -> None:
    """Muestra un título y una frase breve bajo la marca MyTube."""
    st.markdown(
        f'<h1 class="mt-heading">{escape(title)}</h1>'
        f'<p class="mt-subheading">{escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


# ============================================================================
# BLOQUE 6 — TARJETAS Y GALERÍA DE VIDEOS
# Cada thumbnail es un enlace a ?v=ID y ocupa toda la zona clicable.
# El título se escapa y los enlaces solo incorporan IDs generados por el app.
# ============================================================================
def _thumbnail_url(video: Video) -> str:
    """Devuelve la URL relativa del JPEG público para un video."""
    return f"./app/static/thumbs/{quote(video.id)}.jpg"


def _video_card(video: Video) -> str:
    """Genera una tarjeta HTML accesible y clicable para un video."""
    title = escape(video.title)
    return (
        f'<a class="mt-card" href="?v={quote(video.id)}" aria-label="Ver {title}">'
        f'<div class="mt-card-visual">'
        f'<img src="{_thumbnail_url(video)}" alt="Miniatura de {title}" loading="lazy">'
        f'<span class="mt-play" aria-hidden="true">▶</span></div>'
        f'<div class="mt-card-title">{title}</div></a>'
    )


def render_gallery(videos: list[Video]) -> None:
    """Dibuja un grid completo con las miniaturas y títulos disponibles."""
    cards = "".join(_video_card(video) for video in videos)
    st.markdown(f'<section class="mt-gallery">{cards}</section>', unsafe_allow_html=True)


# ============================================================================
# BLOQUE 7 — VIDEOS RELACIONADOS Y DESCRIPCIÓN
# Presenta una lista lateral enlazada con títulos y thumbnails, sin likes,
# suscripciones, historial ni otras funciones excluidas por el usuario.
# ============================================================================
def render_related(videos: list[Video]) -> None:
    """Lista otros videos junto al reproductor."""
    if not videos:
        st.caption("Todavía no hay otros videos para explorar.")
        return

    cards = []
    for video in videos:
        title = escape(video.title)
        cards.append(
            f'<a class="mt-related-item" href="?v={quote(video.id)}">'
            f'<img src="{_thumbnail_url(video)}" alt="Miniatura de {title}" loading="lazy">'
            f'<span>{title}</span></a>'
        )
    st.markdown(f'<div class="mt-related">{"".join(cards)}</div>', unsafe_allow_html=True)


def render_video_text(video: Video) -> None:
    """Muestra únicamente el título y la descripción del video elegido."""
    description = escape(video.description) if video.description else "Este video no tiene descripción."
    st.markdown(f'<h2 class="mt-video-title">{escape(video.title)}</h2>', unsafe_allow_html=True)
    st.markdown(f'<div class="mt-description">{description}</div>', unsafe_allow_html=True)


# ============================================================================
# BLOQUE 8 — ESTADO VACÍO DE LA GALERÍA
# Informa al usuario cuando aún no hay videos o cuando una búsqueda no
# encuentra coincidencias, sin simular videos que no se pueden reproducir.
# ============================================================================
def render_empty(searching: bool) -> None:
    """Muestra un mensaje contextual en ausencia de resultados."""
    if searching:
        title = "No encontramos videos"
        message = "Prueba otra palabra o borra el texto de búsqueda."
    else:
        title = "Tu galería está lista"
        message = "Aún no hay videos publicados. En una computadora, abre «Subir video» para añadir el primero."
    st.markdown(
        f'<div class="mt-empty"><strong>{escape(title)}</strong>'
        f'<p>{escape(message)}</p></div>',
        unsafe_allow_html=True,
    )

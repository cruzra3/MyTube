# MyTube — Videoteca MP4 en Python + Streamlit

MyTube es una videoteca personal inspirada en YouTube, con una **interfaz azul pizarra y coral basada en la imagen de referencia**. Permite explorar una galería de miniaturas, buscar videos, reproducir MP4, compartir enlaces directos y administrar archivos desde una computadora.

## Funciones implementadas

- **Inicio:** galería responsive de miniaturas clicables (4 columnas en computadoras grandes, 2 en tabletas y 1 en celulares).
- **Buscar:** filtra videos por título o descripción, permite ordenar por fecha o título y carga más miniaturas progresivamente.
- **Reproducir:** reproductor integrado con controles habituales del navegador, como pausa, volumen, barra de avance y pantalla completa.
- **Compartir:** enlace directo a cada video (`?v=IDENTIFICADOR`), accesible desde el reproductor.
- **Subir video:** un único acceso en la navegación lateral, que conduce a la página de administración. Se elige **un MP4**, se escribe el **título** y la **descripción**, y se pulsa **Publicar video**.
- **Miniatura automática:** FFmpeg extrae un fotograma del segundo 1 (o del inicio si el clip es corto) y Pillow crea un JPEG de **960 × 540**.
- **Eliminar video:** desde la pestaña «Eliminar video» de administración, con selección y confirmación. Elimina el **registro de SQLite, el MP4 y el thumbnail**.
- **Celulares:** solo permiten ver, buscar y reproducir. La página administrativa se oculta de la navegación y se bloquea por detección del tipo de dispositivo.
- **Contraseña:** necesaria para subir o eliminar, incluso desde una computadora.
- **Editar información:** desde administración permite buscar un video y actualizar título, descripción y fecha/hora de subida (hora de Puerto Rico). Requiere contraseña. Cambiar la fecha afecta al orden de los más recientes; el MP4, la miniatura y el enlace se conservan.

### Funciones omitidas expresamente

No hay Tendencias, Suscripciones, Ver más tarde, Me gusta ni página «Mis videos». Tampoco hay formularios de canal, etiquetas, categorías o metadatos editoriales distintos de **título** y **descripción**.

> **Alcance:** MyTube es una videoteca propia inspirada en funciones esenciales de YouTube, no un reemplazo de su infraestructura de transmisión a gran escala. No incluye cuentas de espectadores, comentarios, recomendaciones algorítmicas, conversión de formatos, anuncios ni CDN.

## Estructura del proyecto

```text
MyTube/
├── app.py                         # Navegación, reproductor y formularios
├── mytube/
│   ├── __init__.py
│   ├── config.py                  # Rutas y límites
│   ├── storage.py                 # SQLite, subida, búsqueda y borrado
│   ├── media.py                   # Validación MP4 y miniaturas FFmpeg
│   └── ui.py                      # HTML, CSS y galería adaptativa
├── .streamlit/
│   ├── config.toml                # Apariencia y límite de subida
│   └── secrets.example.toml       # Plantilla de contraseña
├── static/thumbs/                # Miniaturas JPEG (servidas públicamente)
├── data/videos/                  # MP4 originales (NO servidos como estáticos)
├── data/.trash/                  # Paso temporal para borrado seguro
├── data/mytube.sqlite3           # Base de datos (se crea automáticamente)
├── tests/test_storage.py         # Pruebas de validación, subida y borrado
├── requirements.txt
└── README.md
```

## Instalación paso a paso

Necesitas **Python 3.10 o superior** y acceso a internet durante la instalación de dependencias.

**1. Descomprime `MyTube.zip`, entra en la carpeta `MyTube` y crea un entorno virtual.**

En Windows (PowerShell):

```powershell
cd MyTube
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

En macOS o Linux:

```bash
cd MyTube
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**2. Configura una contraseña de administrador.** Hay dos maneras:

- **Recomendada:** copia `.streamlit/secrets.example.toml` a `.streamlit/secrets.toml` y sustituye el valor de `MYTUBE_ADMIN_PASSWORD` por una contraseña privada y fuerte. El archivo real está excluido de Git.
- **Alternativa:** establece la variable de entorno `MYTUBE_ADMIN_PASSWORD` antes de iniciar la app. En PowerShell: `$env:MYTUBE_ADMIN_PASSWORD="tu-clave-larga"`. En macOS/Linux: `export MYTUBE_ADMIN_PASSWORD="tu-clave-larga"`.

Si no configuras ninguna contraseña, **la galería y la reproducción funcionan**, pero los formularios de subida y borrado permanecen desactivados.

**3. Ejecuta MyTube.**

```bash
streamlit run app.py
```

Abre la dirección que Streamlit muestra, normalmente **http://localhost:8501**.

**4. Publica tu primer video.** Desde una computadora: entra en «Subir video», autentícate, adjunta el MP4 y escribe el título y la descripción. La miniatura se crea sola. El video aparecerá de inmediato en Inicio.

## Visualizar MyTube desde un celular

La computadora o servidor debe seguir encendido y accesible desde el teléfono.

1. Conecta el teléfono y la computadora a la misma red Wi‑Fi (o utiliza un servidor con HTTPS).
2. Inicia Streamlit permitiendo conexiones de la red:

   ```bash
   streamlit run app.py --server.address 0.0.0.0
   ```

3. Consulta la dirección IP local de la computadora y abre desde el teléfono `http://IP-DE-TU-COMPUTADORA:8501`.
4. Si la red bloquea el puerto 8501, revisa el firewall. La administración no se muestra a los navegadores móviles identificados.

**Importante:** la detección de celular usa `User-Agent` y `Sec-CH-UA-Mobile`, que los navegadores pueden modificar (por ejemplo mediante «Solicitar sitio de escritorio»). Por ello **no es una barrera de seguridad infalsificable**. La contraseña de administrador sigue siendo obligatoria en cualquier dispositivo. El diseño también oculta el acceso de administrador en pantallas estrechas mediante CSS.

## Compatibilidad de video y tamaño

- Solo se admiten archivos con extensión **`.mp4`** y cabecera MP4 válida; FFmpeg debe poder extraer un fotograma.
- Para reproducir bien en navegadores de escritorio y celular, se recomienda **video H.264 y audio AAC** dentro del archivo MP4. Si tu MP4 usa códecs incompatibles con el navegador, conviértelo antes de subirlo.
- Límite configurado: **1,024 MB por video** (archivo `.streamlit/config.toml` y `mytube/config.py`).
- Los MP4 se conservan sin recomprimir ni retranscodificar, por lo que mantienen su calidad y tamaño originales.
- `imageio-ffmpeg` trae su propio FFmpeg en la mayoría de plataformas y crea thumbnails sin instalar FFmpeg globalmente.

## Persistencia, copias y publicación en internet

Los archivos se guardan en `data/videos`, los thumbnails en `static/thumbs` y la base de datos en `data/mytube.sqlite3`. **Guarda copias de estas tres ubicaciones juntas** para recuperar una videoteca completa.

Si publicas MyTube en un servidor, usa una **unidad de almacenamiento persistente**, acceso HTTPS y contraseñas robustas. En Streamlit Community Cloud, los archivos creados durante la ejecución **no tienen persistencia garantizada**; para uso estable, utiliza un servidor propio o infraestructura con volumen persistente. La aplicación está pensada para una instalación personal o pequeña, no para un servicio público masivo sin controles adicionales de acceso, almacenamiento y límites.

El borrado desplaza temporalmente los archivos a `data/.trash` antes de confirmar la transacción SQLite. Si el servidor se interrumpe justo después de esta fase, pueden quedar temporales para limpieza manual. Evita borrar archivos manualmente mientras se procesa una publicación o eliminación.

## Pruebas

Con dependencias instaladas, ejecuta desde la carpeta raíz:

```bash
python -m pip install pytest
python -m pytest -q
```

Las pruebas generan un MP4 corto y verifican la creación de thumbnail, la búsqueda y el borrado completo en carpetas temporales.

## Notas sobre los archivos de código

Cada módulo está dividido en **bloques funcionales separados** por grandes comentarios que explican qué hace el bloque antes de presentar el código. Las funciones incluyen docstrings. Los estilos CSS tienen sus propias secciones comentadas. El HTML se genera en funciones específicas de `mytube/ui.py`, con escape de los títulos introducidos por el usuario.

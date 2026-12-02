# Descargar y Ejecutar MyTube en otra computadora

Guía para **macOS y Linux**. Necesitas Internet para clonar e instalar dependencias.
No se encontró un remoto Git local para confirmar la URL. Sustituye TU_USUARIO
por el dueño real del repositorio y verifica el enlace antes de clonar. Si el código
aún no está en GitHub, primero debe subirse; esta guía no crea el repositorio remoto.

1. **Comprueba Git y Python.** Abre una terminal:

   ```bash
   git --version
   python3 --version
   ```

   Deben aparecer versiones. Usa Python 3.10 o superior. Si falta una herramienta,
   instálala antes de continuar.

2. **Elige dónde guardar el proyecto.** Por ejemplo:

   ```bash
   cd ~/Documents
   ```

   La carpeta debe existir. No uses una ubicación donde ya haya otra carpeta MyTube.

3. **Descarga el proyecto y entra en su carpeta.**

   ```bash
   git clone https://github.com/TU_USUARIO/MyTube.git
   cd MyTube
   ```

   Si es privado, necesitas acceso. Para autenticación HTTPS usa un token cuando
   solicite contraseña, no la contraseña de GitHub. No incluyas tokens en la URL
   ni en archivos. Los pasos siguientes se ejecutan dentro de MyTube.

4. **Crea un entorno virtual nuevo.**

   ```bash
   python3 -m venv .venv
   ```

   No copies el entorno del equipo anterior. Los comandos usan directamente su
   Python, sin tener que activarlo. Este entorno está excluido por el .gitignore
   actual del proyecto.

5. **Instala las bibliotecas.**

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```

   Espera a que termine sin errores. No uses --break-system-packages. Si falla,
   guarda el mensaje y resuelve ese paso antes de continuar.

6. **Ejecuta las pruebas automáticas.**

   ```bash
   .venv/bin/python -m pip install pytest
   .venv/bin/python -m pytest -q
   ```

   Deben terminar sin fallos. Estas pruebas comprueban código; no sustituyen
   revisar la aplicación en el navegador. Esta guía se preparó revisando el
   proyecto local, sin instalarlo ni ejecutar sus pruebas en otra computadora.

7. **Configura el administrador y, si quieres, restaura tus videos.** Copia la
   plantilla de secretos, si todavía no existe el archivo de destino:

   ```bash
   cp .streamlit/secrets.example.toml .streamlit/secrets.toml
   ```

   Abre `.streamlit/secrets.toml` con tu editor y reemplaza el valor de
   `MYTUBE_ADMIN_PASSWORD` por una contraseña privada. Guarda el archivo. No lo subas
   a GitHub. Sin contraseña puedes ver la galería, pero no administrar videos.

   Para conservar la videoteca, detén MyTube en ambos equipos y traslada juntos
   `data/` y `static/thumbs/` por un medio privado. Así conservas la base
   `data/mytube.sqlite3`, los MP4 de `data/videos/` y sus miniaturas. Restaura las
   mismas rutas. La contraseña se configura aparte; puedes usar una nueva en este
   equipo. Respalda datos existentes antes de reemplazar; no se combinan bases.

8. **Inicia y comprueba la aplicación.**

   ```bash
   .venv/bin/python -m streamlit run app.py
   ```

   Abre la dirección que indique Streamlit, normalmente http://localhost:8501.
   Deja abierta la terminal. Desde una computadora, entra en Subir video y usa tu contraseña. Prueba un MP4 pequeño con video H.264 y audio AAC. Comprueba que aparezca su miniatura y que se reproduzca. Si restauraste la videoteca, revisa también un video anterior.

9. **Detén y vuelve a abrir la app.** Pulsa Ctrl+C en la terminal para detenerla.
   Otro día entra en la carpeta MyTube y repite el comando del paso 8. No hace
   falta crear el entorno ni instalar las bibliotecas cada vez.

GitHub no incluye videos, base de datos, miniaturas ni secretos locales. Si pytest indica que omitió una prueba de video por FFmpeg, no significa que esa prueba pasó: revisa la causa.
Clonar descarga código e historial, no los archivos ignorados. Trasladar datos es
un paso separado y privado. Esta guía ejecuta la aplicación localmente; no la
publica en Internet.

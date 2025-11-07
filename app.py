from flask import Flask, render_template, request, send_file
import os
import tempfile
import shutil
import threading
import time

try:
    import yt_dlp
except Exception:
    yt_dlp = None

app = Flask(__name__)


def _cleanup_later(path, delay=30):
    def _worker():
        time.sleep(delay)
        try:
            shutil.rmtree(path)
        except Exception:
            pass

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


@app.route('/', methods=['GET', 'POST'])
def index():
    error = None

    if request.method == 'POST':
        url = (request.form.get('url') or '').strip()
        if not url:
            error = 'Por favor ingrese una URL.'
            return render_template('index.html', error=error)

        if yt_dlp is None:
            error = 'La librería yt-dlp no está instalada. Instale las dependencias.'
            return render_template('index.html', error=error)
        
        tmpdir = tempfile.mkdtemp(prefix='video_dl_')

        ydl_opts = {
            'outtmpl': os.path.join(tmpdir, '%(title).200s.%(ext)s'),
            'format': 'bestvideo[ext=mp4]/bestvideo/best[ext=mp4]/best', 
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
            'no_warnings': True,
            'postprocessors': [],
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)


            files = [os.path.join(tmpdir, f) for f in os.listdir(tmpdir) if os.path.isfile(os.path.join(tmpdir, f))]
            if not files:
                raise RuntimeError('No se encontró ningún archivo descargado.')

            file_to_send = max(files, key=lambda p: os.path.getsize(p))
            _cleanup_later(tmpdir, delay=30)
            return send_file(file_to_send, as_attachment=True)

        except Exception as e:
            try:
                shutil.rmtree(tmpdir)
            except Exception:
                pass
            if "ffmpeg is not installed" in str(e):
                error = "Error: Se requiere FFmpeg para descargar este video. Por favor instale FFmpeg y vuelva a intentar."
            else:
                error = f"Error descargando el video: {e}"

    return render_template('index.html', error=error)


if __name__ == '__main__':
    app.run(debug=True)


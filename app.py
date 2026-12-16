"""Punto de entrada.

Desarrollo:   python app.py
Operación:    gunicorn -w 3 -b 127.0.0.1:8000 "app:app"   (detrás de Nginx con TLS)
"""

import os

from dotenv import load_dotenv

load_dotenv()

from pfpa_firma import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    # Servidor de desarrollo de Flask: nunca usarlo en producción.
    app.run(host="127.0.0.1", port=int(os.environ.get("PFPA_PUERTO", "5000")), debug=False)

from flask import Flask, render_template, request, redirect, session, jsonify
import time

app = Flask(__name__)
app.secret_key = "clave_super_secreta"

# Usuario simulado
USERS = {"usuario": "contraseña123"}

# Diccionarios para intentos de login e índice
login_attempts = {}
index_attempts = {}

# Funciones relacionadas con login

def get_login_attempts(ip):
    """Obtiene los intentos recientes de login para la IP (últimos 60s)."""
    ahora = time.time()
    if ip not in login_attempts:
        login_attempts[ip] = []
    login_attempts[ip] = [t for t in login_attempts[ip] if ahora - t < 60]
    return login_attempts[ip]

def is_login_ratelimited(ip, max_attempts=3, window=60):
    """Verifica si se excedió el límite de intentos para login."""
    intentos = get_login_attempts(ip)
    if len(intentos) >= max_attempts:
        retry = int(window - (time.time() - intentos[0]))
        return True, retry
    return False, 0

def registrar_login_intento(ip):
    """Registra nuevo intento de login para la IP."""
    get_login_attempts(ip)
    login_attempts[ip].append(time.time())

# Funciones relacionadas con acceso index

def get_index_attempts(ip):
    """Obtiene los accesos recientes a index (últimos 30s)."""
    ahora = time.time()
    if ip not in index_attempts:
        index_attempts[ip] = []
    index_attempts[ip] = [t for t in index_attempts[ip] if ahora - t < 30]
    return index_attempts[ip]

def is_index_ratelimited(ip, max_attempts=10, window=30):
    """Verifica si se excedió el límite de visitas a index."""
    intentos = get_index_attempts(ip)
    if len(intentos) >= max_attempts:
        retry = int(window - (time.time() - intentos[0]))
        return True, retry
    return False, 0

def registrar_index_intento(ip):
    """Registra nuevo intento de acceso a index para la IP."""
    get_index_attempts(ip)
    index_attempts[ip].append(time.time())

# Rutas

@app.route("/", methods=["GET"])
def index():
    """Página principal con límite de carga por IP."""
    ip = request.remote_addr
    limited, retry_after = is_index_ratelimited(ip)
    if limited:
        resp = jsonify({
            "ok": False,
            "msg": f"Has excedido el límite de accesos. Intenta de nuevo en {retry_after} segundos."
        })
        resp.status_code = 429
        resp.headers["Retry-After"] = str(retry_after)
        return resp
    registrar_index_intento(ip)
    usuario = session.get("usuario")
    return render_template("index.html", usuario=usuario)

@app.route("/login", methods=["POST"])
def login():
    """Procesa el inicio de sesión con ratelimit y control de intentos."""
    ip = request.remote_addr
    limited, retry_after = is_login_ratelimited(ip)
    if limited:
        return (
            jsonify({
                "ok": False,
                "msg": f"Demasiados intentos. Espera {retry_after} segundos para volver a intentar.",
                "retry_after": retry_after
            }),
            429
        )
    usuario = request.form.get("usuario", "")
    password = request.form.get("password", "")
    registrar_login_intento(ip)
    if USERS.get(usuario) == password:
        session["usuario"] = usuario
        # Limpia intentos exitosos
        login_attempts[ip] = []
        return jsonify({"ok": True, "msg": "Bienvenido"})
    else:
        return jsonify({"ok": False, "msg": "Usuario o contraseña incorrectos."})

@app.route("/logout")
def logout():
    """Cierra sesión y redirige al inicio."""
    session.pop("usuario", None)
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)

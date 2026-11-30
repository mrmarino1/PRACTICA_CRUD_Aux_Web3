"""Configuración de Flask y rutas. No contiene SQL: todo está en db.py."""
import os
import re
import mysql.connector
from dotenv import load_dotenv
from flask import (Blueprint, Flask, abort, flash, jsonify, redirect, render_template,
                   make_response, render_template_string, request, url_for)
import db
from datetime import datetime, timedelta
from flask_jwt_extended import (JWTManager, create_access_token, get_jwt,
                                get_jwt_identity, jwt_required,
                                set_access_cookies, unset_jwt_cookies,
                                verify_jwt_in_request)
from werkzeug.security import check_password_hash, generate_password_hash
from auth import roles_requeridos, web_roles_requeridos

load_dotenv()

app = Flask(__name__)
app.json.ensure_ascii = False
# --------------------------------------------------------------- JWT
jwt_secret = os.getenv("JWT_SECRET")
if not jwt_secret:
    raise RuntimeError("Falta JWT_SECRET en el archivo .env")

app.config["JWT_SECRET_KEY"] = jwt_secret
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)   # expira en 30 min
# El navegador guarda el JWT en una cookie HttpOnly; Thunder Client sigue
# usando el encabezado Authorization: Bearer. Ambos pasan por las mismas reglas.
app.config["JWT_TOKEN_LOCATION"] = ["headers", "cookies"]
app.config["JWT_COOKIE_SECURE"] = False      # pon True si algún día usas HTTPS
app.config["JWT_COOKIE_SAMESITE"] = "Lax"    # el navegador no envía la cookie desde otros sitios
app.config["JWT_COOKIE_CSRF_PROTECT"] = False
jwt = JWTManager(app)

@jwt.unauthorized_loader
def token_ausente(motivo):
    return jsonify({
        "ok": False,
        "mensaje": "Falta el token. Inicia sesión en /api/login y envía "
                   "el encabezado Authorization: Bearer <token>.",
    }), 401


@jwt.invalid_token_loader
def token_invalido(motivo):
    return jsonify({"ok": False, "mensaje": "El token no es válido."}), 401


@jwt.expired_token_loader
def token_vencido(jwt_header, jwt_payload):
    return jsonify({
        "ok": False,
        "mensaje": "El token venció. Inicia sesión otra vez en /api/login.",
    }), 401

@jwt.token_in_blocklist_loader
def token_en_lista_negra(jwt_header, jwt_payload):
    """Rechaza los tokens que se cancelaron al cerrar sesión."""
    return db.token_revocado(jwt_payload["jti"])


@jwt.revoked_token_loader
def token_cancelado(jwt_header, jwt_payload):
    return jsonify({
        "ok": False,
        "mensaje": "La sesión fue cerrada. Inicia sesión otra vez.",
    }), 401


@app.context_processor
def inyectar_sesion():
    """Pone la variable 'usuario' (username y rol) en TODAS las plantillas."""
    usuario = None
    try:
        verify_jwt_in_request(optional=True)
        datos = get_jwt()
        if datos:
            usuario = {"username": get_jwt_identity(), "rol": datos.get("rol")}
    except Exception:
        usuario = None   # token vencido, falso o cancelado: se trata como sin sesión
    return {"usuario": usuario}


app.secret_key = os.getenv("SECRET_KEY", "clave-de-desarrollo")

CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------------ errores
@app.errorhandler(404)
def pagina_no_encontrada(e):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "mensaje": "Registro no encontrado."}), 404
    return render_template("404.html"), 404


@app.errorhandler(mysql.connector.Error)
def error_de_base_de_datos(e):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "mensaje": "Error de base de datos."}), 500
    return render_template_string(
        """{% extends "base.html" %}{% block contenido %}
        <div class="alert alert-danger">No se pudo acceder a la base de datos.
        Revisa que MySQL esté iniciado en XAMPP y que exista la base
        <strong>academico</strong>.</div>{% endblock %}"""
    ), 500


# --------------------------------------------------------------- validación
def validar_carrera(form, excluir_id=None):
    datos = {
        "nombre": form.get("nombre", "").strip(),
        "descripcion": form.get("descripcion", "").strip(),
    }
    errores = {}
    if not datos["nombre"]:
        errores["nombre"] = "El nombre es obligatorio."
    elif len(datos["nombre"]) > 100:
        errores["nombre"] = "El nombre no puede pasar de 100 caracteres."
    elif db.nombre_carrera_existe(datos["nombre"], excluir_id):
        errores["nombre"] = "Ya existe una carrera con ese nombre."
    if len(datos["descripcion"]) > 255:
        errores["descripcion"] = "La descripción no puede pasar de 255 caracteres."
    return datos, errores


def validar_estudiante(form, excluir_id=None):
    datos = {
        "nombre": form.get("nombre", "").strip(),
        "apellido": form.get("apellido", "").strip(),
        "correo": form.get("correo", "").strip(),
        "carrera_id": form.get("carrera_id", "").strip(),
    }
    errores = {}
    for campo, maximo in (("nombre", 80), ("apellido", 80)):
        if not datos[campo]:
            errores[campo] = "Este campo es obligatorio."
        elif len(datos[campo]) > maximo:
            errores[campo] = f"No puede pasar de {maximo} caracteres."

    if not datos["correo"]:
        errores["correo"] = "El correo es obligatorio."
    elif len(datos["correo"]) > 120:
        errores["correo"] = "El correo no puede pasar de 120 caracteres."
    elif not CORREO_RE.match(datos["correo"]):
        errores["correo"] = "El correo no tiene un formato válido."
    elif db.correo_existe(datos["correo"], excluir_id):
        errores["correo"] = "Ya existe un estudiante con ese correo."

    if not datos["carrera_id"]:
        errores["carrera_id"] = "Elige una carrera."
    elif not datos["carrera_id"].isdigit() or not db.carrera_existe(
        int(datos["carrera_id"])
    ):
        errores["carrera_id"] = "La carrera elegida no existe."
    return datos, errores


def mensaje_integridad(e, destino):
    """Por si dos personas guardan lo mismo a la vez (error 1062 = duplicado)."""
    if e.errno == 1062:
        return f"Ese {destino} ya está registrado."
    return "Ocurrió un error al guardar en la base de datos."


# ------------------------------------------------------------------ inicio
@app.route("/")
def inicio():
    return redirect(url_for("listar_carreras"))


# ----------------------------------------------------------------- carreras
@app.route("/carreras")
def listar_carreras():
    # Los datos los carga el JS desde /api/carreras
    return render_template("carreras/lista.html")


@app.route("/carreras/nueva", methods=["GET", "POST"])
@web_roles_requeridos("editor", "admin")
def crear_carrera():
    if request.method == "POST":
        datos, errores = validar_carrera(request.form)
        if not errores:
            try:
                db.insertar_carrera(datos["nombre"], datos["descripcion"] or None)
            except mysql.connector.Error as e:
                flash(mensaje_integridad(e, "nombre de carrera"), "danger")
            else:
                flash("Carrera creada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
        else:
            flash("Revisa los campos marcados.", "danger")
        return render_template(
            "carreras/form.html", titulo="Nueva carrera", valores=datos, errores=errores
        )
    return render_template(
        "carreras/form.html", titulo="Nueva carrera", valores={}, errores={}
    )


@app.route("/carreras/<int:id>")
def detalle_carrera(id):
    carrera = db.obtener_carrera(id)
    if carrera is None:
        abort(404)
    # La lista de estudiantes la carga el JS desde /api/carreras/<id>
    return render_template("carreras/detalle.html", carrera=carrera)


@app.route("/carreras/<int:id>/editar", methods=["GET", "POST"])
@web_roles_requeridos("editor", "admin")
def editar_carrera(id):
    carrera = db.obtener_carrera(id)
    if carrera is None:
        abort(404)
    titulo = "Editar carrera"
    if request.method == "POST":
        datos, errores = validar_carrera(request.form, excluir_id=id)
        if not errores:
            try:
                db.actualizar_carrera(id, datos["nombre"], datos["descripcion"] or None)
            except mysql.connector.Error as e:
                flash(mensaje_integridad(e, "nombre de carrera"), "danger")
            else:
                flash("Carrera actualizada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
        else:
            flash("Revisa los campos marcados.", "danger")
        return render_template(
            "carreras/form.html", titulo=titulo, valores=datos, errores=errores
        )
    valores = {
        "nombre": carrera["nombre"],
        "descripcion": carrera["descripcion"] or "",
    }
    return render_template(
        "carreras/form.html", titulo=titulo, valores=valores, errores={}
    )


@app.route("/carreras/<int:id>/eliminar", methods=["POST"])
@web_roles_requeridos("admin")
def eliminar_carrera(id):
    carrera = db.obtener_carrera(id)
    if carrera is None:
        abort(404)
    total = db.contar_estudiantes_de_carrera(id)
    if total > 0:
        flash(
            f"No se puede eliminar «{carrera['nombre']}»: tiene {total} "
            f"estudiante(s). Elimínalos o cámbialos de carrera primero.",
            "warning",
        )
    else:
        try:
            db.borrar_carrera(id)
        except mysql.connector.Error:
            flash("No se pudo eliminar la carrera.", "danger")
        else:
            flash("Carrera eliminada correctamente.", "success")
    return redirect(url_for("listar_carreras"))


# -------------------------------------------------------------- estudiantes
@app.route("/estudiantes")
def listar_estudiantes():
    # Lista, búsqueda, filtro y paginación los carga el JS desde /api/estudiantes
    return render_template("estudiantes/lista.html")

@app.route("/estudiantes/nuevo", methods=["GET", "POST"])
@web_roles_requeridos("editor", "admin")
def crear_estudiante():
    carreras = db.obtener_carreras()
    if request.method == "POST":
        datos, errores = validar_estudiante(request.form)
        if not errores:
            try:
                db.insertar_estudiante(
                    datos["nombre"], datos["apellido"], datos["correo"],
                    int(datos["carrera_id"]),
                )
            except mysql.connector.Error as e:
                flash(mensaje_integridad(e, "correo"), "danger")
            else:
                flash("Estudiante creado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
        else:
            flash("Revisa los campos marcados.", "danger")
        return render_template(
            "estudiantes/form.html", titulo="Nuevo estudiante",
            valores=datos, errores=errores, carreras=carreras,
        )
    return render_template(
        "estudiantes/form.html", titulo="Nuevo estudiante",
        valores={}, errores={}, carreras=carreras,
    )


@app.route("/estudiantes/<int:id>/editar", methods=["GET", "POST"])
@web_roles_requeridos("editor", "admin")
def editar_estudiante(id):
    estudiante = db.obtener_estudiante(id)
    if estudiante is None:
        abort(404)
    carreras = db.obtener_carreras()
    titulo = "Editar estudiante"
    if request.method == "POST":
        datos, errores = validar_estudiante(request.form, excluir_id=id)
        if not errores:
            try:
                db.actualizar_estudiante(
                    id, datos["nombre"], datos["apellido"], datos["correo"],
                    int(datos["carrera_id"]),
                )
            except mysql.connector.Error as e:
                flash(mensaje_integridad(e, "correo"), "danger")
            else:
                flash("Estudiante actualizado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
        else:
            flash("Revisa los campos marcados.", "danger")
        return render_template(
            "estudiantes/form.html", titulo=titulo,
            valores=datos, errores=errores, carreras=carreras,
        )
    valores = {
        "nombre": estudiante["nombre"],
        "apellido": estudiante["apellido"],
        "correo": estudiante["correo"],
        "carrera_id": str(estudiante["carrera_id"]),
    }
    return render_template(
        "estudiantes/form.html", titulo=titulo,
        valores=valores, errores={}, carreras=carreras,
    )


@app.route("/estudiantes/<int:id>/eliminar", methods=["POST"])
@web_roles_requeridos("admin")
def eliminar_estudiante(id):
    if db.obtener_estudiante(id) is None:
        abort(404)
    try:
        db.borrar_estudiante(id)
    except mysql.connector.Error:
        flash("No se pudo eliminar el estudiante.", "danger")
    else:
        flash("Estudiante eliminado correctamente.", "success")
    return redirect(url_for("listar_estudiantes"))


# ----------------------------------------------------------------- API JSON
@app.route("/api/carreras")
def api_carreras():
    """Carreras con su conteo de estudiantes."""
    return jsonify({"ok": True, "carreras": db.obtener_carreras_con_conteo()})


@app.route("/api/carreras/<int:id>")
def api_carrera_detalle(id):
    """Una carrera y la lista de sus estudiantes."""
    carrera = db.obtener_carrera(id)
    if carrera is None:
        abort(404)
    return jsonify({
        "ok": True,
        "carrera": carrera,
        "estudiantes": db.obtener_estudiantes_de_carrera(id),
    })



@app.route("/api/resumen")
def api_resumen():
    """Totales para las tarjetas del panel + últimos estudiantes."""
    totales = db.obtener_totales()
    carreras = db.obtener_carreras_con_conteo()
    n_carreras = totales["total_carreras"]
    n_estudiantes = totales["total_estudiantes"]
    top = max(carreras, key=lambda c: c["total_estudiantes"], default=None)
    return jsonify({
        "ok": True,
        "total_carreras": n_carreras,
        "total_estudiantes": n_estudiantes,
        "promedio": round(n_estudiantes / n_carreras, 1) if n_carreras else 0,
        "carrera_top": top["nombre"] if top and top["total_estudiantes"] > 0 else None,
        "ultimos": db.obtener_ultimos_estudiantes(),
    })

# =====================================================================
#  PRÁCTICA 3: API REST DE ESTUDIANTES (JSON)
# =====================================================================
# Va en un Blueprint con prefijo /api. Así las funciones pueden llamarse
# exactamente como pide la práctica (listar_estudiantes, crear_estudiante...)
# sin chocar con las rutas HTML que tienen los mismos nombres.
api = Blueprint("api", __name__, url_prefix="/api")


def respuesta_error(mensaje, codigo, errores=None):
    cuerpo = {"ok": False, "mensaje": mensaje}
    if errores:
        cuerpo["errores"] = errores
    return jsonify(cuerpo), codigo


@app.errorhandler(405)
def metodo_no_permitido(e):
    if request.path.startswith("/api/"):
        return respuesta_error("Método no permitido en esta ruta.", 405)
    return e


def validar_estudiante_json(datos, excluir_id=None):
    """Valida el JSON recibido. Devuelve (datos_limpios, errores, codigo_http).

    400 = faltan campos, formato inválido o la carrera no existe.
    409 = el correo ya está registrado.
    """
    if not isinstance(datos, dict):
        return None, {"cuerpo": "Envía un JSON válido con los datos."}, 400

    limpios, errores = {}, {}

    for campo, maximo in (("nombre", 80), ("apellido", 80), ("correo", 120)):
        valor = datos.get(campo)
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            errores[campo] = "Este campo es obligatorio."
        elif not isinstance(valor, str):
            errores[campo] = "Debe ser texto."
        elif len(valor.strip()) > maximo:
            errores[campo] = f"No puede pasar de {maximo} caracteres."
        else:
            limpios[campo] = valor.strip()

    if "correo" in limpios and not CORREO_RE.match(limpios["correo"]):
        errores["correo"] = "El correo no tiene un formato válido."

    carrera_id = datos.get("carrera_id")
    if carrera_id is None or carrera_id == "":
        errores["carrera_id"] = "Este campo es obligatorio."
    elif isinstance(carrera_id, bool) or not str(carrera_id).isdigit():
        errores["carrera_id"] = "Debe ser el número (id) de una carrera."
    elif not db.carrera_existe(int(carrera_id)):
        errores["carrera_id"] = "La carrera indicada no existe."
    else:
        limpios["carrera_id"] = int(carrera_id)

    if errores:
        return limpios, errores, 400

    if db.correo_existe(limpios["correo"], excluir_id):
        return limpios, {"correo": "Ya existe un estudiante con ese correo."}, 409

    return limpios, {}, 200


def error_de_integridad(e):
    """Por si dos peticiones llegan a la vez y MySQL rechaza el dato."""
    if e.errno == 1062:   # duplicado
        return respuesta_error(
            "El correo ya está registrado.", 409,
            {"correo": "Ya existe un estudiante con ese correo."})
    if e.errno == 1452:   # clave foránea
        return respuesta_error(
            "La carrera indicada no existe.", 400,
            {"carrera_id": "La carrera indicada no existe."})
    raise e


# ---------------------------------------------------------------- LISTAR
@api.route("/estudiantes", methods=["GET"])
def listar_estudiantes():
    """Público. Parámetros opcionales: q, carrera, pagina, por_pagina."""
    q = request.args.get("q", "").strip()
    carrera_id = request.args.get("carrera", type=int)
    pagina = request.args.get("pagina", 1, type=int)
    por_pagina = request.args.get("por_pagina", db.POR_PAGINA, type=int)
    por_pagina = min(max(por_pagina, 1), 100)

    filas, total, pagina, total_paginas = db.buscar_estudiantes(
        q, carrera_id, pagina, por_pagina)
    return jsonify({
        "ok": True,
        "estudiantes": filas,
        "total": total,
        "pagina": pagina,
        "total_paginas": total_paginas,
    }), 200


# ---------------------------------------------------------------- DETALLE
@api.route("/estudiantes/<int:id>", methods=["GET"])
def detalle_estudiante(id):
    estudiante = db.obtener_estudiante_detalle(id)
    if estudiante is None:
        return respuesta_error("El estudiante no existe.", 404)
    return jsonify({"ok": True, "estudiante": estudiante}), 200


# ----------------------------------------------------------------- CREAR
@api.route("/estudiantes", methods=["POST"])
@roles_requeridos("editor", "admin")
def crear_estudiante():
    datos, errores, codigo = validar_estudiante_json(request.get_json(silent=True))
    if errores:
        mensaje = "Datos inválidos." if codigo == 400 else "El correo ya está registrado."
        return respuesta_error(mensaje, codigo, errores)

    try:
        nuevo_id = db.insertar_estudiante_id(
            datos["nombre"], datos["apellido"], datos["correo"], datos["carrera_id"])
    except mysql.connector.IntegrityError as e:
        return error_de_integridad(e)

    return jsonify({
        "ok": True,
        "mensaje": "Estudiante creado correctamente.",
        "estudiante": db.obtener_estudiante_detalle(nuevo_id),
    }), 201


# ---------------------------------------------------------------- EDITAR
@api.route("/estudiantes/<int:id>", methods=["PUT"])
@roles_requeridos("editor", "admin")
def editar_estudiante(id):
    if db.obtener_estudiante(id) is None:
        return respuesta_error("El estudiante no existe.", 404)

    datos, errores, codigo = validar_estudiante_json(
        request.get_json(silent=True), excluir_id=id)
    if errores:
        mensaje = "Datos inválidos." if codigo == 400 else "El correo ya está registrado."
        return respuesta_error(mensaje, codigo, errores)

    try:
        db.actualizar_estudiante(
            id, datos["nombre"], datos["apellido"], datos["correo"], datos["carrera_id"])
    except mysql.connector.IntegrityError as e:
        return error_de_integridad(e)

    return jsonify({
        "ok": True,
        "mensaje": "Estudiante actualizado correctamente.",
        "estudiante": db.obtener_estudiante_detalle(id),
    }), 200


# -------------------------------------------------------------- ELIMINAR
@api.route("/estudiantes/<int:id>", methods=["DELETE"])
@roles_requeridos("admin")
def eliminar_estudiante(id):
    if db.obtener_estudiante(id) is None:
        return respuesta_error("El estudiante no existe.", 404)
    db.borrar_estudiante(id)
    return jsonify({"ok": True, "mensaje": "Estudiante eliminado correctamente."}), 200

# ----------------------------------------------------------------- LOGIN
@api.route("/login", methods=["POST"])
def login():
    """Público. Devuelve un JWT de 30 minutos con el rol dentro."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return respuesta_error("Envía un JSON con username y password.", 400)

    username = datos.get("username")
    password = datos.get("password")
    if not isinstance(username, str) or not username.strip() \
            or not isinstance(password, str) or not password:
        return respuesta_error("username y password son obligatorios.", 400)

    usuario = db.obtener_usuario(username.strip())

    # Mismo mensaje si el usuario no existe o la contraseña falla:
    # así no se revela qué usernames están registrados.
    if usuario is None or not check_password_hash(usuario["password_hash"], password):
        return respuesta_error("Credenciales incorrectas.", 401)

    token = create_access_token(
        identity=usuario["username"],
        additional_claims={"rol": usuario["rol"]},
    )
    return jsonify({
        "access_token": token,
        "username": usuario["username"],
        "rol": usuario["rol"],
    }), 200
# ------------------------------------------------------------------- ME
@api.route("/me", methods=["GET"])
@jwt_required()
def me():
    """Quién eres según tu token (útil para comprobar la sesión)."""
    datos = get_jwt()
    return jsonify({
        "ok": True,
        "username": get_jwt_identity(),
        "rol": datos.get("rol"),
        "expira": datetime.fromtimestamp(datos["exp"]).isoformat(timespec="seconds"),
        "segundos_restantes": max(0, int(datos["exp"] - datetime.now().timestamp())),
    }), 200


# ------------------------------------------- USUARIOS (solo administradores)
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")
ROLES_VALIDOS = ("admin", "editor")


@api.route("/usuarios", methods=["GET"])
@roles_requeridos("admin")
def api_listar_usuarios():
    """Nunca incluye el hash de la contraseña."""
    return jsonify({"ok": True, "usuarios": db.listar_usuarios()}), 200


@api.route("/usuarios", methods=["POST"])
@roles_requeridos("admin")
def api_crear_usuario():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return respuesta_error("Envía un JSON con username, password y rol.", 400)

    username = datos.get("username")
    password = datos.get("password")
    rol = datos.get("rol")

    errores = {}
    if not isinstance(username, str) or not USERNAME_RE.match(username.strip()):
        errores["username"] = "De 3 a 50 caracteres: letras, números, punto, guion o guion bajo."
    if not isinstance(password, str) or len(password) < 6:
        errores["password"] = "Debe tener al menos 6 caracteres."
    elif len(password) > 128:
        errores["password"] = "No puede pasar de 128 caracteres."
    if rol not in ROLES_VALIDOS:
        errores["rol"] = "Debe ser 'admin' o 'editor'."
    if errores:
        return respuesta_error("Datos inválidos.", 400, errores)

    username = username.strip()
    if db.obtener_usuario(username) is not None:
        return respuesta_error("El usuario ya existe.", 409,
                               {"username": "Ese nombre de usuario ya está en uso."})
    try:
        nuevo_id = db.crear_usuario(username, generate_password_hash(password), rol)
    except mysql.connector.IntegrityError as e:
        if e.errno == 1062:   # dos peticiones a la vez con el mismo nombre
            return respuesta_error("El usuario ya existe.", 409,
                                   {"username": "Ese nombre de usuario ya está en uso."})
        raise
    return jsonify({
        "ok": True,
        "mensaje": "Usuario creado correctamente.",
        "usuario": {"id": nuevo_id, "username": username, "rol": rol},
    }), 201


@api.route("/usuarios/<int:id>", methods=["DELETE"])
@roles_requeridos("admin")
def api_eliminar_usuario(id):
    usuario = db.obtener_usuario_por_id(id)
    if usuario is None:
        return respuesta_error("El usuario no existe.", 404)
    # Así siempre queda al menos un admin: quien borra es admin y no puede borrarse a sí mismo.
    if usuario["username"] == get_jwt_identity():
        return respuesta_error("No puedes eliminar tu propio usuario.", 400)
    db.borrar_usuario(id)
    return jsonify({"ok": True, "mensaje": "Usuario eliminado correctamente."}), 200


# ---------------------------------------------------------------- LOGOUT
@api.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """Cancela el token actual: deja de servir aunque no haya vencido."""
    datos = get_jwt()
    db.revocar_token(datos["jti"], datetime.fromtimestamp(datos["exp"]))
    db.limpiar_tokens_vencidos()
    respuesta = jsonify({"ok": True, "mensaje": "Sesión cerrada correctamente."})
    unset_jwt_cookies(respuesta)   # borra la cookie del navegador (si la hay)
    return respuesta, 200


# ------------------------------------------------- LOGIN DE LA WEB (cookie)
@app.route("/login", methods=["GET", "POST"])
def login_pagina():
    """GET: muestra el formulario. POST: lo llama login.js.

    El POST reutiliza la validación de /api/login y además guarda el JWT en
    una cookie HttpOnly. /api/login (para Thunder Client) sigue devolviendo
    solo el token, sin cookies.
    """
    if request.method == "GET":
        siguiente = request.args.get("siguiente", "")
        if (not siguiente.startswith("/") or siguiente.startswith("//")
                or "\\" in siguiente or siguiente.startswith("/login")):
            siguiente = url_for("listar_carreras")
        return render_template("login.html", siguiente=siguiente)

    respuesta = make_response(login())       # misma validación que /api/login
    if respuesta.status_code != 200:
        return respuesta
    datos = respuesta.get_json()
    token = datos.pop("access_token")        # el token no llega al JavaScript
    nueva = jsonify(datos)
    set_access_cookies(nueva, token)
    return nueva


# ---------------------------------------- PÁGINA DE USUARIOS (solo admin)
@app.route("/usuarios")
@web_roles_requeridos("admin")
def listar_usuarios_pagina():
    # La lista y el formulario de alta usan /api/usuarios desde usuarios.js
    return render_template("usuarios.html")


@app.route("/usuarios/<int:id>/eliminar", methods=["POST"])
@web_roles_requeridos("admin")
def eliminar_usuario_pagina(id):
    usuario = db.obtener_usuario_por_id(id)
    if usuario is None:
        abort(404)
    if usuario["username"] == get_jwt_identity():
        flash("No puedes eliminar tu propio usuario.", "warning")
    else:
        db.borrar_usuario(id)
        flash(f"Usuario «{usuario['username']}» eliminado correctamente.", "success")
    return redirect(url_for("listar_usuarios_pagina"))


# Siempre al final del bloque: registra todas las rutas del Blueprint.
app.register_blueprint(api)

if __name__ == "__main__":
    app.run(debug=True)
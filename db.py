"""Acceso a datos: aquí vive TODO el SQL del proyecto.

Reglas:
- Todo acceso a datos usa un cursor.
- Los valores del usuario van como parámetros (%s), nunca dentro del SQL.
- Cada función confirma (commit), revierte (rollback) si hay error
  y siempre cierra cursor y conexión.
"""
import os
from math import ceil

import mysql.connector
from dotenv import load_dotenv

load_dotenv()

POR_PAGINA = 10


def conectar():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "academico"),
    )


def _leer(sql, params=(), uno=False):
    """SELECT con cursor. Devuelve una fila (dict) o una lista de filas."""
    conn = conectar()
    cur = None
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchone() if uno else cur.fetchall()
    finally:
        if cur:
            cur.close()
        conn.close()


def _escribir(sql, params=()):
    """INSERT/UPDATE/DELETE con cursor. Commit si sale bien, rollback si no."""
    conn = conectar()
    cur = None
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.rowcount
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        conn.close()


# ----------------------------------------------------------------- CARRERAS
def obtener_carreras_con_conteo():
    return _leer(
        """SELECT c.id, c.nombre, c.descripcion, COUNT(e.id) AS total_estudiantes
           FROM carreras c
           LEFT JOIN estudiantes e ON e.carrera_id = c.id
           GROUP BY c.id, c.nombre, c.descripcion
           ORDER BY c.nombre"""
    )


def obtener_carreras():
    """Lista simple, para los desplegables."""
    return _leer("SELECT id, nombre FROM carreras ORDER BY nombre")


def obtener_carrera(id):
    return _leer(
        "SELECT id, nombre, descripcion FROM carreras WHERE id = %s", (id,), uno=True
    )


def nombre_carrera_existe(nombre, excluir_id=None):
    fila = _leer(
        "SELECT id FROM carreras WHERE nombre = %s AND id <> %s",
        (nombre, excluir_id or 0),
        uno=True,
    )
    return fila is not None


def insertar_carrera(nombre, descripcion):
    _escribir(
        "INSERT INTO carreras (nombre, descripcion) VALUES (%s, %s)",
        (nombre, descripcion),
    )


def actualizar_carrera(id, nombre, descripcion):
    _escribir(
        "UPDATE carreras SET nombre = %s, descripcion = %s WHERE id = %s",
        (nombre, descripcion, id),
    )


def contar_estudiantes_de_carrera(carrera_id):
    fila = _leer(
        "SELECT COUNT(*) AS total FROM estudiantes WHERE carrera_id = %s",
        (carrera_id,),
        uno=True,
    )
    return fila["total"]


def borrar_carrera(id):
    _escribir("DELETE FROM carreras WHERE id = %s", (id,))


def obtener_estudiantes_de_carrera(carrera_id):
    return _leer(
        """SELECT id, nombre, apellido, correo
           FROM estudiantes WHERE carrera_id = %s
           ORDER BY apellido, nombre""",
        (carrera_id,),
    )


# -------------------------------------------------------------- ESTUDIANTES
def buscar_estudiantes(texto="", carrera_id=None, pagina=1, por_pagina=POR_PAGINA):
    """Búsqueda por apellido o correo + filtro por carrera + paginación.

    Devuelve (filas, total, pagina_actual, total_paginas).
    """
    condiciones = []
    params = []

    if texto:
        # Se escapan \ % _ para que se busquen como texto normal.
        patron = (
            "%"
            + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            + "%"
        )
        condiciones.append("(e.apellido LIKE %s OR e.correo LIKE %s)")
        params += [patron, patron]

    if carrera_id:
        condiciones.append("e.carrera_id = %s")
        params.append(carrera_id)

    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""

    total = _leer(
        f"SELECT COUNT(*) AS total FROM estudiantes e {where}", tuple(params), uno=True
    )["total"]

    total_paginas = max(1, ceil(total / por_pagina))
    pagina = min(max(1, pagina), total_paginas)
    offset = (pagina - 1) * por_pagina

    filas = _leer(
        f"""SELECT e.id, e.nombre, e.apellido, e.correo,
                   e.carrera_id, c.nombre AS carrera
            FROM estudiantes e
            JOIN carreras c ON c.id = e.carrera_id
            {where}
            ORDER BY e.apellido, e.nombre
            LIMIT %s OFFSET %s""",
        tuple(params) + (por_pagina, offset),
    )
    return filas, total, pagina, total_paginas


def obtener_estudiante(id):
    return _leer(
        """SELECT id, nombre, apellido, correo, carrera_id
           FROM estudiantes WHERE id = %s""",
        (id,),
        uno=True,
    )


def correo_existe(correo, excluir_id=None):
    fila = _leer(
        "SELECT id FROM estudiantes WHERE correo = %s AND id <> %s",
        (correo, excluir_id or 0),
        uno=True,
    )
    return fila is not None


def carrera_existe(carrera_id):
    return (
        _leer("SELECT id FROM carreras WHERE id = %s", (carrera_id,), uno=True)
        is not None
    )


def insertar_estudiante(nombre, apellido, correo, carrera_id):
    _escribir(
        """INSERT INTO estudiantes (nombre, apellido, correo, carrera_id)
           VALUES (%s, %s, %s, %s)""",
        (nombre, apellido, correo, carrera_id),
    )


def actualizar_estudiante(id, nombre, apellido, correo, carrera_id):
    _escribir(
        """UPDATE estudiantes
           SET nombre = %s, apellido = %s, correo = %s, carrera_id = %s
           WHERE id = %s""",
        (nombre, apellido, correo, carrera_id, id),
    )


def borrar_estudiante(id):
    _escribir("DELETE FROM estudiantes WHERE id = %s", (id,))

# ------------------------------------------------------------------ RESUMEN
def obtener_totales():
    return _leer(
        """SELECT (SELECT COUNT(*) FROM carreras)    AS total_carreras,
                  (SELECT COUNT(*) FROM estudiantes) AS total_estudiantes""",
        uno=True,
    )


def obtener_ultimos_estudiantes(limite=5):
    return _leer(
        """SELECT e.id, e.nombre, e.apellido, e.correo, c.nombre AS carrera
           FROM estudiantes e
           JOIN carreras c ON c.id = e.carrera_id
           ORDER BY e.id DESC
           LIMIT %s""",
        (limite,),
    )

# =====================================================================
#  PRÁCTICA 3: API, USUARIOS Y TOKENS
# =====================================================================
def _insertar(sql, params=()):
    """INSERT con cursor. Igual que _escribir, pero devuelve el id nuevo."""
    conn = conectar()
    cur = None
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        conn.close()


# ----------------------------------------------- ESTUDIANTES (para la API)
def obtener_estudiante_detalle(id):
    """Un estudiante con el nombre de su carrera, o None si no existe."""
    return _leer(
        """SELECT e.id, e.nombre, e.apellido, e.correo,
                  e.carrera_id, c.nombre AS carrera
           FROM estudiantes e
           JOIN carreras c ON c.id = e.carrera_id
           WHERE e.id = %s""",
        (id,),
        uno=True,
    )


def insertar_estudiante_id(nombre, apellido, correo, carrera_id):
    """Crea un estudiante y devuelve su id (para responder 201)."""
    return _insertar(
        """INSERT INTO estudiantes (nombre, apellido, correo, carrera_id)
           VALUES (%s, %s, %s, %s)""",
        (nombre, apellido, correo, carrera_id),
    )


# ------------------------------------------------------------- USUARIOS
def obtener_usuario(username):
    """Incluye password_hash: solo se usa para verificar el login."""
    return _leer(
        "SELECT id, username, password_hash, rol FROM usuarios WHERE username = %s",
        (username,),
        uno=True,
    )


def obtener_usuario_por_id(id):
    return _leer(
        "SELECT id, username, rol FROM usuarios WHERE id = %s", (id,), uno=True
    )


def listar_usuarios():
    """Nunca devuelve el hash de la contraseña."""
    return _leer("SELECT id, username, rol FROM usuarios ORDER BY username")


def crear_usuario(username, password_hash, rol):
    return _insertar(
        "INSERT INTO usuarios (username, password_hash, rol) VALUES (%s, %s, %s)",
        (username, password_hash, rol),
    )


def borrar_usuario(id):
    _escribir("DELETE FROM usuarios WHERE id = %s", (id,))


# ------------------------------------------ TOKENS REVOCADOS (cerrar sesión)
def revocar_token(jti, expira_en):
    _escribir(
        "INSERT IGNORE INTO tokens_revocados (jti, expira_en) VALUES (%s, %s)",
        (jti, expira_en),
    )


def token_revocado(jti):
    fila = _leer(
        "SELECT jti FROM tokens_revocados WHERE jti = %s", (jti,), uno=True
    )
    return fila is not None


def limpiar_tokens_vencidos():
    _escribir("DELETE FROM tokens_revocados WHERE expira_en < NOW()")
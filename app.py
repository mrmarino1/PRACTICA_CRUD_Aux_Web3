"""Configuración de Flask y rutas. No contiene SQL: todo está en db.py."""
import os
import re

import mysql.connector
from dotenv import load_dotenv
from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   render_template_string, request, url_for)

import db

load_dotenv()

app = Flask(__name__)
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


@app.route("/api/estudiantes")
def api_estudiantes():
    """Búsqueda (q) + filtro por carrera (carrera) + paginación (pagina)."""
    q = request.args.get("q", "").strip()
    carrera_id = request.args.get("carrera", type=int)
    pagina = request.args.get("pagina", 1, type=int)

    filas, total, pagina, total_paginas = db.buscar_estudiantes(q, carrera_id, pagina)
    return jsonify({
        "ok": True,
        "estudiantes": filas,
        "total": total,
        "pagina": pagina,
        "total_paginas": total_paginas,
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

if __name__ == "__main__":
    app.run(debug=True)
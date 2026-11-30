"""Decoradores de roles para proteger rutas con JWT."""
from functools import wraps

from flask import flash, jsonify, redirect, request, url_for
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def roles_requeridos(*roles):
    """Para la API (JSON). Permite el acceso solo a los roles indicados.

    Uso:
        @roles_requeridos("editor", "admin")
        def mi_ruta(): ...

    - Sin token, o token inválido, vencido o cancelado: 401 (lo responde JWTManager).
    - Token válido pero con un rol que no está en la lista: 403.
    """
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            verify_jwt_in_request()        # valida el token (firma, expiración, lista negra)
            rol = get_jwt().get("rol")     # el claim que pusimos en el login
            if rol not in roles:
                return jsonify({
                    "ok": False,
                    "mensaje": "No tienes permiso para realizar esta acción.",
                    "tu_rol": rol,
                    "roles_permitidos": list(roles),
                }), 403
            return funcion(*args, **kwargs)
        return envoltura
    return decorador


def web_roles_requeridos(*roles):
    """Igual que roles_requeridos, pero para las PÁGINAS web.

    En lugar de responder JSON, redirige con un mensaje:
    - Sin sesión: va a /login (y vuelve a la página pedida al entrar).
    - Con sesión pero sin el rol necesario: vuelve al listado con un aviso.
    """
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            try:
                verify_jwt_in_request()
            except Exception:
                flash("Inicia sesión para continuar.", "warning")
                if request.method == "GET":
                    return redirect(url_for(
                        "login_pagina", siguiente=request.full_path.rstrip("?")))
                return redirect(url_for("login_pagina"))

            if get_jwt().get("rol") not in roles:
                flash("No tienes permiso para realizar esta acción.", "danger")
                return redirect(url_for("listar_carreras"))
            return funcion(*args, **kwargs)
        return envoltura
    return decorador
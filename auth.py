"""Decorador de roles para proteger rutas con JWT."""
from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def roles_requeridos(*roles):
    """Permite el acceso solo a los roles indicados.

    Uso:
        @roles_requeridos("editor", "admin")
        def mi_ruta(): ...

    - Sin token, o token inválido o vencido: 401 (lo responde JWTManager).
    - Token válido pero con un rol que no está en la lista: 403.
    """
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            verify_jwt_in_request()        # valida el token (firma y expiración)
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
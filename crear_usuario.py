"""Registra usuarios con la contraseña cifrada (generate_password_hash).

Uso:
    python crear_usuario.py <username> <rol> [password]

Ejemplos:
    python crear_usuario.py admin admin
    python crear_usuario.py editor1 editor MiClave123

Si no escribes la contraseña, el script la pide sin mostrarla en pantalla.
Roles válidos: admin, editor.
"""
import sys
from getpass import getpass

import mysql.connector
from werkzeug.security import generate_password_hash

import db

ROLES = ("admin", "editor")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    username = sys.argv[1].strip()
    rol = sys.argv[2].strip().lower()
    password = sys.argv[3] if len(sys.argv) > 3 else getpass("Contraseña: ")

    if not username or len(username) > 50:
        sys.exit("Error: el username es obligatorio y de máximo 50 caracteres.")
    if rol not in ROLES:
        sys.exit(f"Error: el rol debe ser uno de {ROLES}.")
    if len(password) < 6:
        sys.exit("Error: la contraseña debe tener al menos 6 caracteres.")

    try:
        nuevo_id = db.crear_usuario(username, generate_password_hash(password), rol)
    except mysql.connector.IntegrityError:
        sys.exit(f"Error: el usuario '{username}' ya existe.")
    except mysql.connector.Error as e:
        sys.exit(f"Error de base de datos: {e}")

    print(f"Usuario creado: id={nuevo_id}, username={username}, rol={rol}")


if __name__ == "__main__":
    main()
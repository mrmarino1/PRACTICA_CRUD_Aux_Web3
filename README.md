# Gestión académica: CRUD con Flask y MySQL

| | |
|---|---|
| **Apellidos** | MARIÑO FERNANDEZ |
| **Nombres** | MOISES RICARDO |
| **Paralelo** | B - INF 133 - PROGRAMACION WEB III |
| **CI** | 9889032 |
| **Fecha** | [30/11/2026] |

---

## Descripción

Aplicación web en **Flask** con CRUD completo, buscador, filtros y paginación sobre dos tablas relacionadas de **MySQL (XAMPP)**: `carreras` y `estudiantes`. Una carrera tiene muchos estudiantes y cada estudiante pertenece a una sola carrera.

> **Para ejecutar el proyecto, sigue las instrucciones de [`LEEME.txt`](LEEME.txt).**

## Funcionalidades

- CRUD completo de carreras y estudiantes, con la carrera elegida en una lista desplegable.
- No se eliminan carreras que tienen estudiantes (solo advierte).
- Mensaje de éxito, error o advertencia en cada operación.
- Validaciones: campos obligatorios, longitudes máximas, correo con formato válido, nombre de carrera y correo sin repetir, y carrera existente.
- Conteo de estudiantes por carrera.
- Buscador (apellido o correo) y filtro por carrera, combinados.
- Paginación de 10 estudiantes por página.
- Detalle de carrera con la lista de sus estudiantes.
- Página 404 personalizada.
- Extras: panel de resumen, modo oscuro, notificaciones tipo toast e imágenes aleatorias (DiceBear y Picsum).

## Tecnologías

Python 3.10+, Flask, Jinja2, MySQL (XAMPP), mysql-connector-python (con cursor), python-dotenv, Bootstrap 5, JavaScript (`fetch` a una API JSON).

## Estructura

```
practica_crud_flask/
├── app.py              # Configuración de Flask, rutas y API JSON (sin SQL)
├── db.py               # Conexión y funciones de acceso a datos (todo el SQL)
├── requirements.txt
├── LEEME.txt           # Instrucciones para ejecutar el proyecto
├── README.md
├── academico.sql       # Base de datos exportada desde phpMyAdmin
├── .env.example
├── .gitignore
├── static/
│   ├── css/estilos.css
│   └── js/             # api.js, carreras.js, estudiantes.js, form.js
└── templates/
    ├── base.html
    ├── 404.html
    ├── carreras/       # lista.html, form.html, detalle.html
    └── estudiantes/    # lista.html, form.html
```
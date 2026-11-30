# Práctica 3: API REST con Flask, JWT y roles

| | |
|---|---|
| **Apellidos** | MARIÑO FERNANDEZ |
| **Nombres** | MOISES RICARDO |
| **Paralelo** | B - INF 133 - PROGRAMACION WEB III |
| **CI** | 9889032 |
| **Fecha** | [01/12/2026] |

---

## Descripción

API REST en **Flask** que protege el CRUD de `estudiantes` con **autenticación JWT** y **roles** (`admin` y `editor`). Usa MySQL (XAMPP) con la base `academico1`, que contiene las tablas `carreras`, `estudiantes` (con su relación a carreras) y la tabla nueva `usuarios`.

El proyecto reutiliza la interfaz web de la práctica anterior y le agrega **inicio de sesión**: los botones de crear, editar y eliminar aparecen según el rol de quien entró.

### Quién puede hacer qué

| Quién | Qué puede hacer |
|---|---|
| Sin token | Consultar (`GET`) |
| `editor` | Consultar, crear (`POST`) y editar (`PUT`) |
| `admin` | Todo, incluido eliminar (`DELETE`) |

---

## Requisitos

- Python 3.10 o superior
- XAMPP (Apache y MySQL)
- [Thunder Client](https://www.thunderclient.com/) (extensión de VS Code) para probar la API
- Conexión a internet (Bootstrap, iconos, fuente e imágenes de la interfaz se cargan por CDN)

---

## Pasos de ejecución

### 1. Iniciar XAMPP
Abre el panel de XAMPP y pulsa **Start** en **Apache** y **MySQL**.

### 2. Importar la base de datos
1. Entra a <http://localhost/phpmyadmin>.
2. Pestaña **Importar** → elige `academico1.sql` → **Continuar**.

Esto crea la base `academico1` con las tablas `carreras`, `estudiantes`, `usuarios` y `tokens_revocados`, y sus datos de ejemplo.

### 3. Crear el entorno virtual e instalar

**Windows:**
```bash
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

> Si PowerShell bloquea la activación, ejecuta una vez
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 4. Configurar el archivo `.env`
Copia la plantilla y renómbrala:

```bash
copy .env.example .env      # Windows
cp .env.example .env        # Linux / macOS
```

Edita `.env` y cambia `JWT_SECRET` por una clave larga. Para generar una:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Descripción |
|---|---|
| `DB_HOST` | Servidor de MySQL (`localhost`) |
| `DB_USER` | Usuario de MySQL (`root` en XAMPP) |
| `DB_PASSWORD` | Contraseña (vacía en XAMPP) |
| `DB_NAME` | Base de datos (`academico1`) |
| `SECRET_KEY` | Clave de Flask para los mensajes de la interfaz web |
| `JWT_SECRET` | Clave con la que se firman los tokens JWT |

### 5. Crear los usuarios de prueba
Si tu `academico1.sql` ya trae los usuarios, omite este paso. Si no, créalos con el script (la contraseña se guarda cifrada):

```bash
python crear_usuario.py admin admin Admin123*
python crear_usuario.py editor editor Editor123*
```

### 6. Ejecutar

```bash
python app.py
```

Abre <http://127.0.0.1:5000> para la interfaz web. La API está en `http://127.0.0.1:5000/api`.

---

## Usuarios de prueba

| Usuario | Contraseña | Rol |
|---|---|---|
| `admin` | `Admin123*` | admin |
| `editor` | `Editor123*` | editor |

---

## Estructura del proyecto

```
├── app.py                 # Configuración de Flask y JWT, y rutas (API y web)
├── db.py                  # Conexión y acceso a datos (todo el SQL)
├── auth.py                # Decoradores de roles (API y páginas)
├── crear_usuario.py       # Registra usuarios con contraseña cifrada
├── requirements.txt
├── README.md
├── academico1.sql         # Base de datos exportada desde phpMyAdmin
├── .env.example           # Plantilla de variables (el .env real no se entrega)
├── .gitignore
├── capturas/              # Capturas de Thunder Client
├── static/
│   ├── css/estilos.css
│   └── js/                # api.js, carreras.js, estudiantes.js, form.js, login.js, usuarios.js
└── templates/             # base, 404, login, usuarios, carreras/, estudiantes/
```

- **`db.py`** es el único archivo con SQL. Toda consulta usa cursor y parámetros (`%s`), confirma con `commit`, revierte con `rollback` si hay un error y siempre cierra la conexión.
- **`auth.py`** contiene `roles_requeridos` (para la API, responde JSON 401/403) y `web_roles_requeridos` (para las páginas, redirige con un aviso).

---

## API

Todas las respuestas son JSON. Las rutas protegidas piden el encabezado:

```
Authorization: Bearer <access_token>
```

### Autenticación

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| POST | `/api/login` | Público | Devuelve `{"access_token": ...}` (JWT de 30 minutos) |
| GET | `/api/me` | Token | Usuario, rol y tiempo restante del token |
| POST | `/api/logout` | Token | Cancela el token (queda inservible aunque no haya vencido) |

**Ejemplo de login**

```
POST /api/login
{"username": "admin", "password": "Admin123*"}
```
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "rol": "admin",
  "username": "admin"
}
```

El token se crea con `create_access_token(identity=username, additional_claims={"rol": rol})`. La contraseña se verifica con `check_password_hash`; si las credenciales son incorrectas responde **401**.

### Estudiantes

| Método | Ruta | Función | Acceso |
|---|---|---|---|
| GET | `/api/estudiantes` | `listar_estudiantes` | Público |
| GET | `/api/estudiantes/<id>` | `detalle_estudiante` | Público |
| POST | `/api/estudiantes` | `crear_estudiante` | editor, admin |
| PUT | `/api/estudiantes/<id>` | `editar_estudiante` | editor, admin |
| DELETE | `/api/estudiantes/<id>` | `eliminar_estudiante` | admin |

`GET /api/estudiantes` acepta parámetros opcionales: `q` (busca por apellido o correo), `carrera` (id), `pagina` y `por_pagina`.

**Cuerpo para crear o editar**

```json
{
  "nombre": "Prueba",
  "apellido": "Thunder",
  "correo": "prueba.thunder@correo.com",
  "carrera_id": 4
}
```

### Usuarios (extra, solo admin)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/usuarios` | Lista los usuarios (nunca incluye el hash) |
| POST | `/api/usuarios` | Crea un usuario: `{"username", "password", "rol"}` |
| DELETE | `/api/usuarios/<id>` | Elimina un usuario (no permite borrarse a uno mismo) |

### Otras rutas públicas (usadas por la interfaz)

`GET /api/carreras`, `GET /api/carreras/<id>` y `GET /api/resumen`.

### Códigos de respuesta

| Código | Cuándo ocurre |
|---|---|
| **200** | Operación correcta |
| **201** | Registro creado |
| **400** | Faltan campos, correo con formato inválido, la carrera no existe o JSON inválido |
| **401** | Sin token, token inválido o vencido, token cancelado o credenciales incorrectas |
| **403** | Token válido, pero el rol no tiene permiso para esa acción |
| **404** | El registro o la ruta no existe |
| **405** | Método no permitido en esa ruta |
| **409** | El correo (o el usuario) ya está registrado |

**Ejemplo de error de validación (400)**

```json
{
  "errores": { "correo": "El correo no tiene un formato válido." },
  "mensaje": "Datos inválidos.",
  "ok": false
}
```

---

## Interfaz web

La interfaz usa el mismo token, guardado en una cookie `HttpOnly`.

| Ruta | Acceso |
|---|---|
| `/login` | Público |
| `/carreras`, `/carreras/<id>`, `/estudiantes` | Público (solo consulta) |
| `/carreras/nueva`, `/carreras/<id>/editar`, `/estudiantes/nuevo`, `/estudiantes/<id>/editar` | editor, admin |
| `/carreras/<id>/eliminar`, `/estudiantes/<id>/eliminar` | admin |
| `/usuarios` | admin |

Sin sesión, las páginas protegidas redirigen a `/login`. Con sesión pero sin permiso, vuelven al listado con un aviso. Los botones de crear, editar y eliminar solo se muestran cuando el rol lo permite.

---

## Seguridad

- **Contraseñas cifradas** con `generate_password_hash`; nunca se guarda la contraseña real.
- **Consultas parametrizadas:** los valores del usuario nunca van dentro del texto SQL (evita la inyección SQL).
- **JWT firmado** (HS256) con expiración de 30 minutos; el rol viaja dentro del token.
- **Cierre de sesión real:** el token cancelado se guarda en la tabla `tokens_revocados` y deja de funcionar.
- **Mismo mensaje** para usuario inexistente y contraseña incorrecta, para no revelar qué usuarios existen.
- **Cookie `HttpOnly` y `SameSite=Lax`** en la interfaz web.
- **Secretos fuera del código:** se leen del `.env`, que no se sube al repositorio.

---

## Capturas (`capturas/`)

Pruebas hechas en Thunder Client y phpMyAdmin.

### 1. CRUD de estudiantes sin protección (Paso 2)

**CRUD sin protección, antes de aplicar JWT**

![CRUD sin protección, antes de aplicar JWT](capturas/sinProteccion.png)

### 2. Consultas públicas (sin token)

**GET /api/estudiantes sin token (200)**

![GET /api/estudiantes sin token (200)](capturas/sinTokenListado.png)

**GET /api/estudiantes con búsqueda y filtro, sin token (200)**

![GET /api/estudiantes con búsqueda y filtro, sin token (200)](capturas/sinTokenListadoFiltrado.png)

### 3. Login y generación del token JWT

**Login como admin: devuelve el access_token (200)**

![Login como admin: devuelve el access_token (200)](capturas/generacionDeTokenADMIN.png)

**Login como editor: devuelve el access_token (200)**

![Login como editor: devuelve el access_token (200)](capturas/generacionDeTokenEDITOR.png)

### 4. Rutas protegidas sin token

**POST /api/estudiantes sin token (401)**

![POST /api/estudiantes sin token (401)](capturas/POSTsinToken.png)

**DELETE /api/estudiantes/<id> sin token (401)**

![DELETE /api/estudiantes/<id> sin token (401)](capturas/DELETEsinAUTH.png)

**Error 401: acceso no autorizado**

![Error 401: acceso no autorizado](capturas/error401.png)

### 5. Rutas protegidas con token

**POST /api/estudiantes con token (201)**

![POST /api/estudiantes con token (201)](capturas/POSTconAUTH.png)

**DELETE /api/estudiantes/<id> con token de admin (200)**

![DELETE /api/estudiantes/<id> con token de admin (200)](capturas/DELETEconAUTH.png)

### 6. Validaciones (400)

**Error 400: datos inválidos**

![Error 400: datos inválidos](capturas/erro400.png)

**Error 400 al crear un estudiante con datos inválidos**

![Error 400 al crear un estudiante con datos inválidos](capturas/error400estudiante.png)

### 7. Contraseñas cifradas en la base de datos

**Tabla usuarios en phpMyAdmin: password_hash cifrado**

![Tabla usuarios en phpMyAdmin: password_hash cifrado](capturas/MYSQLUSUAROIS.png)

---

## Solución de problemas

| Problema | Causa probable | Solución |
|---|---|---|
| `Can't connect to MySQL server` | MySQL no está iniciado | Pulsa **Start** en MySQL dentro de XAMPP |
| `Unknown database 'academico1'` | No se importó el `.sql` | Repite el paso 2 |
| `Falta JWT_SECRET en el archivo .env` | No existe el `.env` o falta la variable | Repite el paso 4 |
| `ModuleNotFoundError` | El entorno no está activo o faltan paquetes | Activa `env` y ejecuta `pip install -r requirements.txt` |
| 401 «Credenciales incorrectas» | Usuario o contraseña distintos | Revisa mayúsculas; recrea el usuario con `crear_usuario.py` |
| 401 al usar un token | Venció (30 min) o se cerró la sesión | Vuelve a iniciar sesión en `/api/login` |
| 500 en rutas protegidas | Falta la tabla `tokens_revocados` | Vuelve a importar `academico1.sql` |
| La interfaz se ve sin estilos | Sin internet (CDN) o caché | Conéctate y recarga con `Ctrl + F5` |
# FastAPI + MySQL API - Sistema de Gestión Académica

Este proyecto es una API desarrollada con [FastAPI](https://fastapi.tiangolo.com/) conectada a una base de datos MySQL para la gestión académica de estudiantes, materias y calificaciones. ***El proyecto se encuentra en proceso de desarrollo y está destinado únicamente con fines educativos.***

---

## 🚀 Características

- Autenticación JWT con roles (Admin, Profesor, Estudiante)
- Gestión completa de usuarios (crear, leer, actualizar, eliminar)
- Gestión de materias con inscripciones de estudiantes
- Sistema de calificaciones por materia y estudiante
- Inscripción y desinscripción de estudiantes en materias
- Validaciones específicas por rol de usuario
- Documentación automática con Swagger UI y ReDoc
- Docker y docker-compose para entorno local

---

## 🛠️ Tecnologías Utilizadas

| Categoría        | Tecnología                                   |
|------------------|----------------------------------------------|
| Framework        | [FastAPI](https://fastapi.tiangolo.com/)     |
| ORM / Modelos    | SQLModel + SQLAlchemy                        |
| Validación       | Pydantic v2                                  |
| Autenticación    | python-jose (JWT), passlib + bcrypt          |
| Base de datos    | MySQL (driver PyMySQL)                       |
| Servidor         | Uvicorn                                      |
| Entorno          | Docker y docker-compose                      |

---

## ⚙️ Requisitos

- Python 3.10+
- MySQL 8.x
- pip / venv
- Docker y docker-compose (opcional)

---

## 📁 Estructura del Proyecto

```
Api - FastApi_Mysql/
├── app/
│   ├── main.py             # Punto de entrada
│   ├── main_factory.py     # Fabricación de la app FastAPI
│   ├── config.py           # Configuración y variables de entorno
│   ├── db.py               # Conexión a la base de datos
│   ├── models.py           # Modelos SQLModel
│   ├── schemas.py          # Esquemas Pydantic
│   ├── auth/
│   │   ├── auth.py         # Autenticación JWT
│   │   ├── permissions.py  # Permisos por rol
│   │   └── utils.py        # Utilidades de autenticación
│   ├── routers/
│   │   ├── users_routers.py    # Endpoints de usuarios
│   │   ├── subjects_routers.py # Endpoints de materias
│   │   └── scores_routers.py   # Endpoints de calificaciones
│   └── scripts/
│       └── init_db.py      # Inicialización de la base de datos
├── run.py                  # Lanzador alternativo del servidor
├── requirements.txt        # Dependencias del proyecto
├── docker-compose.yml      # Entorno local con MySQL
└── .env                    # Variables de entorno (no subir a git)
```

---

## 🔐 Roles y Permisos

| Rol            | Permisos                                                                                                             |
|----------------|----------------------------------------------------------------------------------------------------------------------|
| **ADMIN**      | Crear/eliminar usuarios, ver todas las materias, ver/eliminar cualquier usuario                                      |
| **PROFESOR**   | Crear/actualizar/eliminar sus materias, inscribir/desinscribir estudiantes, gestionar calificaciones de sus materias |
| **ESTUDIANTE** | Ver sus materias, ver sus calificaciones, actualizar su propio perfil                                                |

---

## 📦 Instalación Local

```bash
# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno en archivo .env
# DATABASE_URL=mysql+pymysql://{User}:{Password}@localhost:{port}/{db name}
# SECRET_KEY=tu_secret_key_aqui
# ALGORITHM=HS256
# ACCESS_TOKEN_EXPIRE_MINUTES=30

# Iniciar MySQL con Docker (opcional)
docker-compose up -d db

# Inicializar la base de datos (crea tablas y catálogos de roles/géneros)
python app/scripts/init_db.py
```

---

## 🚀 Ejecución

```bash
# Desarrollo (con auto-reload)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Alternativa usando la factory (la misma que usan los tests)
uvicorn app.main_factory:create_app --reload --host 0.0.0.0 --port 8000

# Alternativa simple
python run.py

# Producción
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Accede a:
- http://localhost:8000/docs - Documentación Swagger UI
- http://localhost:8000/redoc - Documentación ReDoc
- http://localhost:8000/health - Endpoint de salud

---

## 🔑 Uso Rápido (Flujo de Ejemplo)

1. **Crea un usuario administrador** en Swagger UI (`POST /usuarios/Create_user`) con `role: "admin"` (la creación está abierta a usuarios anónimos).
2. **Inicia sesión** en `POST /token` con el formulario OAuth2 (`username` y `password`). Copia el `access_token` devuelto.
3. **Autoriza Swagger**: pulsa el botón **Authorize** (arriba a la derecha) y pega el token.
4. **Crea un profesor** (`role: "professor"`, requiere `specialization`) y un estudiante (`role: "student"`, requiere `career`).
5. **Como profesor**: inicia sesión con su token y crea una materia (`POST /materias/Crear_cursos`).
6. **Inscribe al estudiante** en la materia (`POST /materias/{subject_id}/{student_id}/Inscribir_estudiantes`).
7. **Crea una calificación** para el estudiante (`POST /calificaciones/Crear_nota`).
8. **Como estudiante**: inicia sesión y consulta sus notas (`GET /calificaciones/Ver_mis_notas/Estudiantes`).

---

## 📡 Endpoints de la API

### Autenticación
| Método | Endpoint | Descripción    | Auth |
|--------|----------|----------------|------|
| POST   | /token   | Iniciar sesión | No   |

### Usuarios (/usuarios)
| Método | Endpoint                | Descripción       | Auth | Rol           |
|--------|-------------------------|-------------------|------|---------------|
| POST   | /Create_user            | Crear usuario     | No   | Admin/anónimo |
| GET    | /Read_my_user           | Mi perfil         | Sí   | Cualquiera    |
| GET    | /read_user_id/{user_id} | Usuario por ID    | Sí   | Admin/propio  |
| PATCH  | /Update_user            | Actualizar perfil | Sí   | Cualquiera    |
| DELETE | /Delete_user/{user_id}  | Eliminar usuario  | Sí   | Admin         |
| GET    | /List_users             | Listar usuarios   | Sí   | Admin         |

### Materias (/materias)
| Método | Endpoint                                            | Descripción                    | Auth | Rol      |
|--------|-----------------------------------------------------|--------------------------------|------|----------|
| POST   | /Crear_cursos                                       | Crear materia                  | Sí   | Profesor |
| GET    | /Lista_de_cursos                                    | Listar todas                   | Sí   | Admin    |
| GET    | /Mis_cursos                                         | Mis materias                   | Sí   | Profesor |
| GET    | /{subject_id}/ver_curso                             | Ver materia                    | Sí   | Admin    |
| PATCH  | /{subject_id}/Actualizar_curso                      | Actualizar                     | Sí   | Profesor |
| DELETE | /{subject_id}/Borrar_curso                          | Eliminar                       | Sí   | Profesor |
| GET    | /Estudiantes_de_cursos                              | Estudiantes de mis materias    | Sí   | Profesor |
| POST   | /{subject_id}/{student_id}/Inscribir_estudiantes    | Inscribir                      | Sí   | Profesor |
| DELETE | /{subject_id}/{student_id}/Desinscribir_estudiantes | Desinscribir                   | Sí   | Profesor |

### Calificaciones (/calificaciones)
| Método | Endpoint                                        | Descripción                    | Auth | Rol         |
|--------|-------------------------------------------------|--------------------------------|------|-------------|
| POST   | /Crear_nota                                     | Crear calificación             | Sí   | Profesor    |
| GET    | /Ver_mis_notas/Estudiantes                      | Mis notas (estudiante)         | Sí   | Estudiante  |
| GET    | /Ver_notas_de_mis_estudiantes/Profesor          | Mis notas creadas (profesor)   | Sí   | Profesor    |
| GET    | /Ver_notas_por_estudiante/Profesor/{student_id} | Notas por estudiante           | Sí   | Profesor    |
| GET    | /ver_notas_por_materia/Estudiante/{subject_id}  | Notas por materia (estudiante) | Sí   | Estudiante  |
| PATCH  | /Actualizar_nota/{score_id}                     | Actualizar nota                | Sí   | Profesor    |
| DELETE | /Borrar_nota/{score_id}                         | Eliminar nota                  | Sí   | Profesor    |
| GET    | /Ver_nota_by_materia/Profesor/{subject_id}      | Notas por materia (profesor)   | Sí   | Profesor    |

---

## 🛣️ Roadmap / Pendientes

- Endpoint para que los **estudiantes comenten sus notas** (el campo `comentario` ya existe en el modelo `Score`)
- Suite de pruebas automatizadas con pytest y cobertura
- Migraciones de esquema de base de datos
- Frontend o cliente de consumo de la API

---

## ☁️ Despliegue en AWS EC2 + RDS

1. Crea una instancia EC2 (Ubuntu 22.04) y una base de datos MySQL en RDS.
2. Instala Python, venv y git en el servidor.
3. Clona este repositorio:

```bash
git clone https://github.com/AAQuijano/Api_FastApi_AcademicApp.git
cd Api_FastApi_AcademicApp
```

4. Configura entorno:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
nano .env  # Configura tus credenciales reales
```

5. Inicializa la base de datos y lanza el servidor:

```bash
python app/scripts/init_db.py

# Puedes lanzar el server desde el comando uvicorn o con run.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
python run.py
```

---

## 🔐 Seguridad

- Nunca subas el archivo `.env` a GitHub.
- Usa HTTPS con Nginx o CloudFront en producción.
- Considera usar AWS Secrets Manager o SSM Parameter Store para almacenar claves.
- Configura CORS apropiadamente para producción (no usar `["*"]`, que solo aplica en desarrollo local).

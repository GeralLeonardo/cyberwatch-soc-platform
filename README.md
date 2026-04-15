# CyberWatch SOC Platform

Aplicacion web funcional para gestion de incidentes de seguridad con:

- FastAPI
- Jinja2
- Sesiones con `SessionMiddleware`
- SQLite
- Registro e inicio de sesion reales
- CRUD completo de incidentes
- Dashboard y perfil con datos dinamicos

## Ejecutar localmente

1. Instala Python 3.11+.
2. Crea un entorno virtual.
3. Instala dependencias:

```bash
pip install -r requirements.txt
```

4. Inicia la aplicacion:

```bash
uvicorn app.main:app --reload
```

5. Abre:

```text
http://127.0.0.1:8000
```

## Rutas principales

- `/` Landing page
- `/register` Registro real de usuarios
- `/login` Login real
- `/dashboard` Vista protegida
- `/incidents` Listado y filtros
- `/incidents/create` Crear incidente
- `/profile` Perfil del usuario autenticado

## Nota

La base de datos SQLite se crea automaticamente como `cyberwatch.db` al iniciar la aplicacion.

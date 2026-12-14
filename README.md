# BioVet — Sistema de Gestión Veterinaria

Aplicación web para gestionar las operaciones de una clínica veterinaria: pacientes, citas, historiales clínicos, servicios, farmacia y facturación. La interfaz está en español y se sirve mediante Flask y plantillas Jinja.

## Arquitectura

- `app.py`: aplicación Flask, modelos SQLAlchemy, autenticación con Flask-Login y rutas HTTP.
- `templates/`: vistas Jinja agrupadas por módulo (`auth`, `dashboard`, `pacientes`, `citas`, `historial`, `servicios`, `farmacia` y `facturacion`).
- `static/`: hojas de estilo, JavaScript e imágenes.
- `instance/`: almacenamiento local SQLite durante el desarrollo. La base de datos local se excluye de Git.

## Tecnologías

- Python 3.10 o posterior
- Flask, Flask-Login y Flask-SQLAlchemy
- SQLite para desarrollo; SQLAlchemy permite configurar otro motor mediante `DATABASE_URL`
- python-dotenv para cargar configuración local desde `.env`
- Gunicorn como servidor WSGI para despliegues Linux
- Bootstrap, Font Awesome y JavaScript en la interfaz

## Módulos

- **Autenticación y usuarios:** inicio de sesión, registro y control de acceso por rol.
- **Paneles:** vistas para administración y personal veterinario.
- **Pacientes y citas:** registro de mascotas, agenda y seguimiento de citas.
- **Historial clínico:** diagnósticos y tratamientos vinculados a pacientes.
- **Servicios:** consulta, cirugía, laboratorio, vacunación, peluquería, hospitalización, odontología y emergencias.
- **Farmacia:** catálogo, inventario, ventas y recetas.
- **Facturación:** consulta y creación de facturas.

## Configuración local

1. Crea y activa un entorno virtual.
2. Instala las dependencias:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copia `.env.example` a `.env` y establece un `SECRET_KEY` aleatorio y privado. Puedes generarlo con `python -c "import secrets; print(secrets.token_hex(32))"`.
4. Configura `DATABASE_URL`. El ejemplo usa `sqlite:///veterinaria.db`, que Flask-SQLAlchemy almacena bajo `instance/`.
5. Para mostrar el acceso demo local, configura `DEMO_LOGIN_ENABLED=true` en `.env`. El acceso inicia una sesión de administrador en modo de solo lectura y está desactivado por defecto.
6. Inicia el servidor de desarrollo:

   ```bash
   flask --app app run --debug
   ```

La importación de la aplicación no crea tablas ni datos de ejemplo. Al ejecutar `python app.py`, el inicializador local carga datos de muestra; las cuentas demo solo se crean cuando defines `DEMO_ADMIN_PASSWORD`, `DEMO_VET_PASSWORD` y `DEMO_CLIENT_PASSWORD` en `.env`. No reutilices esas claves en producción. Para desplegar, prepara la base de datos mediante un proceso de inicialización controlado.

## Despliegue con Gunicorn

Configura `SECRET_KEY` y `DATABASE_URL` como variables del entorno del servicio y ejecuta:

```bash
gunicorn --bind 0.0.0.0:8000 app:app
```

No publiques `.env`, la base de datos local ni credenciales de demostración. Usa una base de datos persistente y copias de seguridad para producción. Configura HTTPS en el proxy o plataforma de despliegue.

El acceso `/demo-login` no solicita contraseña, por lo que habilítalo solo con datos ficticios y una base de datos aislada para demostraciones. Las sesiones demo bloquean solicitudes que modifican datos.

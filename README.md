# Movilidad CDMX · Login por roles (Django + MySQL)

Un login único (usuario + contraseña) que identifica el **rol** del usuario en la base de datos
y lo manda al panel de su departamento. Cada departamento tiene dos carpetas:
`logica/` (Python) y `vista/` (HTML).

Solo **Recursos humanos** tiene tablas propias (contratación, pagos, nóminas, evaluación de
desempeño y clima laboral). Los demás departamentos, por ahora, solo entran con su login.

## 1. Preparar el entorno (una sola vez)

Necesitas Python 3.12 y MySQL encendido (MySQL Server, XAMPP o Laragon).

- **Windows:** ejecuta `setup.bat`
- **Linux / Mac:** ejecuta `./setup.sh`

Crea el `venv`, instala `requirements.txt` y crea tu `.env`.
Abre `.env` y escribe tu contraseña de MySQL en `DB_PASSWORD`.

Activar el entorno cuando abras una terminal nueva:

```bash
# Windows PowerShell:  .\venv\Scripts\Activate.ps1
# Linux / Mac:         source venv/bin/activate
```

## 2. Cargar la base de datos (ya trae tablas y datos)

```bash
python database/importar_bd.py
```

Crea `movilidad_db` completa: usuarios con su rol, y las tablas y datos de Recursos humanos.
(Alternativa: importar `database/movilidad_db.sql` con MySQL Workbench o phpMyAdmin.)

**No ejecuten `migrate` ni `makemigrations`.** La base de datos ya viene lista; los modelos
usan `managed = False`, así que Django nunca crea ni modifica tablas.

## 3. Arrancar

```bash
python manage.py runserver
```

Abre http://127.0.0.1:8000/

## Usuarios de prueba

| Usuario | Contraseña | Rol en la BD | Va a |
|---|---|---|---|
| admin | admin1234 | (superusuario) | /admin/ |
| trafico | demo1234 | trafico | /trafico/ |
| operativo | demo1234 | operativo | /operativo/ |
| atencion | demo1234 | atencion | /atencion/ |
| flota | demo1234 | flota | /flota/ |
| infra | demo1234 | infra | /infraestructura/ |
| ingenieria | demo1234 | ingenieria | /ingenieria/ |
| rh | demo1234 | rh | /rh/ |
| seguridad | demo1234 | seguridad | /seguridad/ |

La redirección sale del campo `rol` de la tabla `core_usuario`. Para cambiar a dónde cae un
usuario, cambia su `rol` en la BD (o en `/admin/`).

## Estructura

```
movilidad_cdmx/
├── .env / .env.example      Conexión a MySQL (.env NO se sube a Git)
├── requirements.txt         Librerías
├── setup.bat / setup.sh     Crean el venv e instalan todo
├── manage.py
├── database/
│   ├── movilidad_db.sql     BD completa con datos
│   └── importar_bd.py       Carga el .sql en tu MySQL
├── config/                  Líder: settings.py y urls.py
├── core/                    Líder: login, roles, notificaciones, plantilla base
├── notificaciones/          Buzones JSON (no se suben a Git)
├── recursos_humanos/        El único con tablas propias
│   ├── models.py            Importa los modelos de logica/models.py
│   ├── logica/              models.py, views.py, urls.py
│   └── vista/               panel.html, base_rh.html, contrataciones.html, pagos.html,
│                            nominas.html, evaluaciones.html, clima.html
└── <otro departamento>/
    ├── logica/              views.py y urls.py  ← TU PYTHON
    └── vista/               panel.html          ← TU HTML (+ static/<depto>/ opcional)
```

## Tablas de la base de datos

| Tabla | Qué guarda |
|---|---|
| `core_usuario` | Usuario, contraseña (cifrada) y **rol**. Es la base del login. |
| `rh_empleado` | Datos del empleado: número, nombre, puesto, área, ingreso y salario. |
| `rh_contratacion` | Contratos: tipo, fechas de inicio y fin, puesto, salario y estatus. |
| `rh_pago` | Pagos sueltos: bonos, horas extra, reembolsos (concepto, monto, método). |
| `rh_nomina` | Nómina por periodo: sueldo base, percepciones, deducciones, neto y estatus. |
| `rh_evaluacion` | Evaluación de desempeño: puntualidad, calidad, trabajo en equipo y final. |
| `rh_clima` | Encuestas de clima laboral por área (satisfacción, comunicación, ambiente). |
| `auth_*`, `django_*`, `core_usuario_*` | Tablas internas de Django (sesiones y permisos). No se tocan. |

Los datos de empleados son de ejemplo (ficticios).

## Qué hace cada archivo

| Archivo | Para qué sirve |
|---|---|
| `config/settings.py` | Conexión a MySQL (lee `.env`), apps registradas y login. |
| `config/urls.py` | Conecta `/rh/`, `/flota/`, etc. con `logica/urls.py` de cada depto. |
| `core/models.py` | Modelo `Usuario` con el campo `rol` (tabla ya existente). |
| `core/departamentos.py` | Roles: nombre, color y URL de cada departamento. |
| `core/views.py` | Redirección por rol y panel base (bandeja + enviar notificación). |
| `core/decorators.py` | `@rol_requerido('rh')` bloquea el acceso a otros roles. |
| `core/notificaciones.py` | `enviar()`, `leer()` y `marcar_leida()` con archivos JSON. |
| `<depto>/logica/views.py` | Tu lógica. Ya trae la vista `panel` protegida por rol. |
| `<depto>/logica/urls.py` | Agrega aquí tus rutas. |
| `<depto>/vista/panel.html` | Tu pantalla. Edita el bloque `contenido_depto`. |

## Cómo agrega su trabajo un departamento

1. **Vista (HTML):** crea `tu_depto/vista/horarios.html` con
   `{% extends 'core/panel.html' %}` y llena `{% block contenido_depto %}`.
2. **Lógica (Python):** en `tu_depto/logica/views.py`:

   ```python
   from django.shortcuts import render
   from core.decorators import rol_requerido

   @rol_requerido('trafico')
   def horarios(request):
       return render(request, 'trafico_control/vista/horarios.html', {'datos': []})
   ```
3. **Ruta:** en `tu_depto/logica/urls.py` agrega `path('horarios/', views.horarios, name='horarios')`.
4. Se abre en `/trafico/horarios/`.

**Si tu departamento necesita tablas:** pídelas al Líder (se agregan al `.sql`) y defínelas en
`logica/models.py` con `managed = False`, igual que en `recursos_humanos/logica/models.py`.

## Enviar una notificación a otro departamento

```python
from core.notificaciones import enviar, leer

enviar('trafico', 'flota', 'Unidad con falla', {'unidad': 'T-204', 'linea': '3'})
mensajes = leer('flota')
```

Cada mensaje es un `.json` en `notificaciones/<destino>/` con `id`, `de`, `para`, `fecha`,
`asunto`, `leida` y `datos` (libre para cada departamento).

## Reglas del equipo

1. Solo editas tu carpeta (`<depto>/logica/` y `<depto>/vista/`).
2. No se toca `core/` ni `config/` (solo el Líder).
3. No crear migraciones ni ejecutar `migrate`.
4. Si necesitas una librería: `pip install ...` y agrega **a mano** una línea a `requirements.txt`
   (no uses `pip freeze`). Los demás hacen `pip install -r requirements.txt`.
5. Si el Líder cambia la BD, todos vuelven a correr `python database/importar_bd.py`.

## Importante

- Los JSON de notificaciones se guardan en la PC donde corre el servidor. Para que crucen entre
  departamentos, todos deben usar el mismo servidor (`python manage.py runserver 0.0.0.0:8000`
  en una PC y los demás entran por su IP).
- `importar_bd.py` **borra y recrea** `movilidad_db` en tu MySQL local.

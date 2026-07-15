# migracion-rpa-cuentas-transitorias

Bot RPA que automatiza SAP GUI para migrar cuentas transitorias (locale CO/ES).
Construido con Python 3.11 y arquitectura hexagonal.

## Comandos rápidos

```powershell
uv run pytest                       # todas las pruebas
uv run pytest tests -v              # pruebas con detalle
uv run pytest -k "test_int"         # filtrar por nombre
ruff check .                        # lint (E/W/F/UP/B/I)
ruff check . --fix                  # auto-fix lint
ruff format .                       # formatear todos los archivos
uv run python -m app.main           # ejecutar el bot
uv add <paquete>                    # agregar dependencia producción
uv add --dev <paquete>              # agregar dependencia dev
```

Comandos Makefile (requiere GitBash en Windows):

```bash
make help           # mostrar comandos disponibles
make test           # ejecutar pruebas (uv run pytest tests -vv)
make check          # ejecutar linter ruff
make fix            # auto-fix ruff
make clean          # eliminar __pycache__, .pytest_cache, .ruff_cache
make git-graph      # mostrar git log con gráfico
```

## Arquitectura

### Hexagonal (Puertos y Adaptadores)

```
┌──────────────────────────────────────────────────────┐
│  app/main.py  (punto de entrada)                     │
├──────────────────────────────────────────────────────┤
│  app/aplicacion/  (orquestación)                     │
│  ├── arranque.py        → contenedor DI              │
│  ├── contexto.py        → ContextoApp dataclass       │
│  ├── tuberia.py         → orquestador de historias    │
│  ├── funciones/         → helpers                    │
│  │   └── parametros_config.py → ConexionBasedatos    │
│  ├── notificaciones/    → servicio de correo         │
│  │   ├── mensajes.py    → renderizador Jinja2        │
│  │   ├── plantilla.html → plantilla HTML email       │
│  │   └── servicio_notificacion.py                    │
│  └── historias_usuario/ → historias concretas        │
│      └── us00_configuracion_entorno.py               │
├──────────────────────────────────────────────────────┤
│  app/dominio/  (lógica pura, cero I/O)               │
│  ├── configuracion.py   → Configuracion +            │
│  │                        ConfiguracionApp (pydantic) │
│  ├── entidades/         → modelos del dominio        │
│  │   ├── base_datos.py  → ModeloBaseDatos            │
│  │   └── correo.py      → Correo + ConfigRemitente   │
│  └── puertos/           → interfaces ABC             │
│      ├── base_datos.py  → PuertoBaseDatos + Cursor   │
│      ├── correo.py      → RemitenteCorreo            │
│      └── historias_usuario/                          │
│          └── us_base.py → HistoriaUsuario            │
├──────────────────────────────────────────────────────┤
│  app/infraestructura/  (implementaciones I/O)        │
│  ├── base_datos/                                      │
│  │   └── servidor_sql.py → PuertoBaseDatos (pyodbc)  │
│  ├── correo/                                          │
│  │   └── servicio_ews.py → RemitenteCorreo (EWS)     │
│  └── sap/ (pendiente)                                 │
├──────────────────────────────────────────────────────┤
│  app/libreria/  (cross-cutting)                      │
│  ├── excepciones.py        → jerarquía ErrorRpa      │
│  ├── configuracion_logging.py → LoggerCaptura        │
│  └── reintentos.py          → decorador @reintentar  │
└──────────────────────────────────────────────────────┘
```

### Responsabilidades por capa

- **`app/dominio/`** — Lógica de negocio pura e interfaces (entidades, puertos). Sin I/O. Sin imports de infraestructura.
- **`app/aplicacion/`** — Orquestación. `arranque.py` construye el grafo de dependencias (DI). `tuberia.py` ejecuta historias de usuario secuencialmente. `ConexionBasedatos` carga configuración desde BD y construye un `ConfiguracionApp` validado.
- **`app/infraestructura/`** — Implementaciones de I/O. `ServidorSQL` implementa `PuertoBaseDatos` usando `_CursorAdaptador` (wrappea pyodbc). `RemitenteCorreoEWS` implementa `RemitenteCorreo` via exchangelib. Adaptador SAP pendiente.
- **`app/libreria/`** — Concerns transversales. Logger con captura automática de pantalla en error. Decorador `@reintentar` para operaciones inestables. Jerarquía de excepciones tipadas.

## Detalles clave

- **Gestor de paquetes**: `uv` (no pip). Agregar con `uv add`, dev con `uv add --dev`. Lockfile: `uv.lock`.
- **Linter/Formatter**: `ruff` configurado en `ruff.toml` — line-length 88, target py311, selects E/W/F/UP/B/I, double quotes.
- **Python**: `>=3.11` (`.python-version` + `pyproject.toml`).
- **Framework de pruebas**: `pytest>=8.0.0` (agregado como dev dependency).

### Configuración desde archivo `.env`

`.env` cargado en runtime via `pydantic-settings` clase `Configuracion`. Delimitador `__` para modelos anidados:

| Variable env | Mapping | Tipo |
|---|---|---|
| `DATABASE__IP` | `configuracion_raiz.base_datos.ip` | `ModeloBaseDatos` |
| `DATABASE__USUARIO` | `configuracion_raiz.base_datos.usuario` | |
| `DATABASE__CONTRASENA` | `configuracion_raiz.base_datos.contrasena` | |
| `DATABASE__BASE_DATO` | `configuracion_raiz.base_datos.base_datos` | |
| `DATABASE__ESQUEMA` | `configuracion_raiz.base_datos.esquema` | |
| `LOGS__CARPETA_RAIZ` | `configuracion_raiz.logs.carpeta_raiz` | `ConfigLogging` |
| `LOGS__MENSAJE_INICIO` | `configuracion_raiz.logs.mensaje_inicio` | |
| `LOGS__MENSAJE_FINAL` | `configuracion_raiz.logs.mensaje_final` | |
| `EWS__ID_CLIENTE` | `configuracion_raiz.ews.id_cliente` | `ConfigRemitenteCorreo` |
| `EWS__ID_TENANT` | `configuracion_raiz.ews.id_tenant` | |
| `EWS__USUARIO` | `configuracion_raiz.ews.usuario` | |
| `EWS__SECRETO` | `configuracion_raiz.ews.secreto` | |
| `EWS__SERVIDOR` | `configuracion_raiz.ews.servidor` | |

### Configuración desde base de datos (tabla `parametros`)

Los parámetros operativos del bot se almacenan en la tabla `parametros` y se cargan
al iniciar mediante `ConexionBasedatos.obtener_base_datos_config()`. El resultado
es una instancia de `ConfiguracionApp` (pydantic `BaseModel`) que **valida y
convierte tipos automáticamente**:

| Campo `ConfiguracionApp` | Tipo Python | Descripción |
|---|---|---|
| `CANTIDAD_INTENTOS` | `int` | Reintentos para operaciones |
| `DELAY_ALTO` | `int` | Espera alta (segundos) |
| `DELAY_BAJO` | `int` | Espera baja (segundos) |
| `DELAY_MEDIO` | `int` | Espera media (segundos) |
| `DEPURAR_LOGS` | `bool` | Activar logs de depuración |
| `FOLDER_LOCAL` | `str` | Carpeta raíz local |
| `LOGS_AUDITORIA` | `str` | Subcarpeta para logs de auditoría |
| `NOTIFICACION_ERROR` | `str` | Asunto correo de error |
| `NOTIFICACION_FIN` | `str` | Asunto correo de finalización |
| `NOTIFICACION_INICIO` | `str` | Asunto correo de inicio |
| `NICKNAME_PROCESO` | `str` | Apodo del bot (visible en correos) |
| `NIVEL_LOG` | `str` | Nivel de logging |
| `NOMBRE_PROCESO` | `str` | Nombre formal del proceso |
| `RUTA_TEMPORALES` | `str` | Subcarpeta para archivos temporales |
| `SCREENSHOTS` | `str` | Subcarpeta para capturas de pantalla |
| `TIEMPO_DIAS_DEPURAR_LOG` | `int` | Días de retención de logs |
| `TABLAS_BASEDATOS` | `list[str]` | Tablas a procesar (separadas por `\|`) |

El `model_validator` `_normalizar_valores_crudos` en `ConfiguracionApp` recorre
**todos** los campos del modelo y convierte automáticamente:
- `str` → `bool` reconociendo `true/1/si/sí/yes` / `false/0/no`
- `str` → `list[str]` separando por pipe `|`
- El resto se delega a pydantic (convierte `"42"` → `42` para `int`, etc.)

**Para agregar un nuevo parámetro** solo hay que:
1. Añadir el campo a `ConfiguracionApp` con su tipo
2. Insertar la fila en la tabla `parametros` (columnas `nombre` y `valor`)
3. Acceder como `config.NUEVO_CAMPO` desde cualquier lugar que tenga `ConfiguracionApp`

### Base de datos

SQL Server via ODBC Driver 17. Esquema `mig_cuentas_transitorias`.

**Tablas:**
- **`parametros`** — `nombre` (PK, NVARCHAR), `valor` (NVARCHAR), `descripcion` (NVARCHAR nullable).
  El tipo ya **no** se almacena en BD: se declara exclusivamente en `ConfiguracionApp`.
- **`correos`** — `correo` (PK, NVARCHAR), `negocio` (NVARCHAR), `nombre` (NVARCHAR). UNIQUE(correo, nombre).

Script DDL: `.database/ddl-structure-migracion-cuentas-transitorias-tor.sql`.

### Logging

`ManejadorArchivoDiario` (hereda de `logging.FileHandler`) rota diariamente.
Formato nombre archivo: `LOG_<COMPUTERNAME>_<USERNAME>_YYYYMMDD.log`.
Formato mensaje: `%Y-%m-%d %H:%M:%S | LEVEL | logger: | message`.

`LoggerCaptura` (custom `Logger`) sobreescribe `.error()` para:
1. Tomar captura de pantalla via `pyautogui.screenshot()`
2. Guardar en `logs/capturas_pantalla/ERROR_<COMPUTERNAME>_<USERNAME>_YYYYMMDD_HHMMSS.png`
3. Adjuntar ruta de captura al mensaje de error

Configurado en `arranque.py` via `configurar_logging()`.

### Notificaciones (correo)

- **Puerto**: `RemitenteCorreo` ABC en `app/dominio/puertos/correo.py`
- **Adaptador**: `RemitenteCorreoEWS` en `app/infraestructura/correo/servicio_ews.py` — exchangelib con OAuth2
- **Value object**: `Correo` dataclass + `ConfigRemitenteCorreo` en `app/dominio/entidades/correo.py`
- **Servicio**: `ServicioNotificacion` en `app/aplicacion/notificaciones/servicio_notificacion.py` — wrappea remitente + Jinja2
- **Plantilla**: `app/aplicacion/notificaciones/plantilla.html` — HTML email responsive con Jinja2 (titulo, descripcion, proceso, estado, bot, fecha_hora)

### Tubería / Historias de Usuario

- **Puerto**: `HistoriaUsuario` ABC en `app/dominio/puertos/historias_usuario/us_base.py` — requiere `ejecutar()` + property `nombre`
- **Orquestador**: `Tuberia` en `app/aplicacion/tuberia.py` — itera historias, notifica inicio/error/fin. En fallo, corta y retorna código 1. Recibe `ConfiguracionApp` (config BD) y `Configuracion` (config `.env`).
- **Historias implementadas**:
  - `ConfiguracionEntorno` (US00) — crea carpetas desde `ConfiguracionApp` (`FOLDER_LOCAL` + `RUTA_TEMPORALES`)
- **Entry point**: `main.py` — función `principal()` construye `ContextoApp` via `arranque()`, instancia `Tuberia`, llama a `ejecutar()`

### Decorador @reintentar

`app/libreria/reintentos.py` — `@reintentar(veces=3, segundos_espera=2.0, excepciones=(Exception,))`.
Envuelve la función con reintento configurable. Loggea cada fallo a nivel WARNING.

### Jerarquía de excepciones

```
Exception
├── ErrorRemitenteEWS           (hijo directo de Exception — legacy)
└── ErrorRpa                    (base de todos los errores del framework)
    ├── ErrorConexionSap         (sesión SAP perdida — no implementado)
    ├── ErrorElementoSapNoEncontrado (elemento GUI no encontrado — no implementado)
    ├── ErrorRemitenteCorreo     (fallo en envío de correo)
    └── ErrorFlujoTrabajo       (fallo de regla de negocio — no implementado)
```

### Dependencias

**Producción** (desde `pyproject.toml`):
- `exchangelib>=5.6.0` — correo EWS via OAuth2
- `jinja2>=3.1.6` — plantillas HTML email
- `pyautogui>=0.9.54` — captura de pantalla en errores
- `pydantic>=2.13.4` — validación de datos
- `pydantic-settings>=2.14.2` — carga de configuración desde .env
- `pyodbc>=5.3.0` — conexión SQL Server

**Dev**:
- `pytest>=8.0.0` — framework de pruebas
- `ruff>=0.15.20` — linter + formatter

## Set de pruebas

63 pruebas unitarias distribuidas en 5 archivos:

| Archivo | Pruebas | Cobertura |
|---|---|---|
| `test_parametros_config.py` | 27 | `ConfiguracionApp` (validación bool/list/int), `ConexionBasedatos` con mock |
| `test_entidades_dominio.py` | 11 | `Correo`, `ConfigRemitenteCorreo`, `ModeloBaseDatos`, `ModeloParametrosBD` |
| `test_reintentos.py` | 7 | Decorador `@reintentar`: éxito, fallo, excepción específica, logging, timer |
| `test_tuberia.py` | 7 | `Tuberia`: flujo exitoso/fallido, corte en error, notificaciones, sin historias |
| `test_notificaciones.py` | 11 | `ServicioNotificacion` + plantilla HTML: render, envío, CC, error graceful |

Fixtures compartidos en `tests/pruebas_unitarias/conftest.py`.

Ejecutar: `uv run pytest`

## Trabajo pendiente y conocidos

### Adaptador SAP

- `app/infraestructura/sap/` **no existe** — el propósito principal del bot (automatizar SAP GUI) no tiene implementación.
- No hay test doubles para SAP.

### Mejoras pendientes

- Las consultas SQL en `parametros_config.py` usan **f-strings** — migrar a consultas parametrizadas.
- `ConexionBasedatos` combina dos responsabilidades (carga parámetros + correos). Separar.
- `logger.exception()` llamado fuera de bloques `except` en `parametros_config.py` — corregir.
- Excepciones `ErrorConexionSap`, `ErrorElementoSapNoEncontrado`, `ErrorFlujoTrabajo` definidas pero no implementadas.

### Seguridad

- `.env` está en `.gitignore` — las credenciales no se commitean.
- Las consultas SQL usan interpolación de strings — riesgo de inyección si el esquema fuera modificable.
- `TrustServerCertificate=yes` en cadena de conexión — deshabilita validación TLS.
- Credenciales EWS en texto plano en `.env` — idealmente usar un gestor de secretos.

### NOTA para agentes de IA

Este archivo es la fuente única de verdad sobre la arquitectura del proyecto.
Antes de proponer cambios, leer este archivo completo.
No asumir convenciones que no estén documentadas aquí.
El naming del proyecto está en español (clases, funciones, variables, archivos, comentarios).
Mantener coherencia con el naming existente.

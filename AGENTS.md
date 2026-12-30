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

Comandos Makefile (requieren GitBash en Windows):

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
│  ├── tuberia.py         → orquestador de historias   │
│  ├── funciones/         → helpers                    │
│  │   ├── parametros_config.py → ConexionBasedatos    │
│  │   ├── utilidades_base_datos.py → UtilidadesDB     │
│  │   ├── obtener_correos_insumo.py                   │
│  │   ├── login_sap.py / obtener_sesion_sap.py        │
│  │   ├── programar_job_sap.py                        │
│  │   ├── descargar_reporte_sap.py                    │
│  │   ├── depurar_reporte_transitoria.py              │
│  │   ├── insertar_informacion.py                     │
│  │   ├── obtener_valores_cero.py → ValoresCero       │
│  │   ├── cargar_compensaciones_sap.py                │
│  │   ├── ejecutar_compensaciones.py                  │
│  │   └── transacciones/ → TransaccionSE16 (tx00-tx06)│
│  ├── notificaciones/    → servicio de correo         │
│  │   ├── mensajes.py    → renderizador Jinja2        │
│  │   ├── plantilla.html → plantilla HTML email       │
│  │   └── servicio_notificacion.py                    │
│  └── historias_usuario/ → US00 - US06                │
├──────────────────────────────────────────────────────┤
│  app/dominio/  (lógica pura, interfaces)             │
│  ├── configuracion.py   → ConfiguracionRoot (.env)   │
│  │                        + ConfiguracionApp (BD)    │
│  ├── entidades/         → modelos del dominio        │
│  │   ├── base_datos.py  → ModeloBaseDatos            │
│  │   ├── correo.py      → Correo + ConfigRemitente   │
│  │   ├── sap.py         → CredencialesSap, SesionSap │
│  │   ├── contexto.py    → ContextoApp, ContextoEjecucion, FilaCalendario, ParametrosReporte, TipoReporte │
│  │   ├── insumos.py     → TablaInsumo (pandas)       │
│  │   ├── transaccion.py → ParametrosTransaccion      │
│  │   └── creacion_archivo_base.py → Lookup*          │
│  ├── services/                                          │
│  │   └── fechas_reporte.py → calendario de cierre     │
│  └── puertos/           → interfaces ABC/Protocol    │
│      ├── base_datos.py  → PuertoBaseDatos + Cursor   │
│      ├── correo.py      → RemitenteCorreo            │
│      ├── sap.py         → SapConectorPuerto +        │
│      │                    SapInteraccionesPuerto     │
│      └── interfaces/                                 │
│          ├── us.py            → HistoriaUsuario      │
│          └── transaccion.py   → Transaccion          │
├──────────────────────────────────────────────────────┤
│  app/infraestructura/  (implementaciones I/O)        │
│  ├── base_datos/                                     │
│  │   └── servidor_sql.py → PuertoBaseDatos (pyodbc)  │
│  ├── correo/                                         │
│  │   └── servicio_ews.py → RemitenteCorreo (EWS)     │
│  └── erp/                                            │
│      ├── sap_sesion.py   → SapConectorPuerto (login) │
│      └── sap_gui.py      → SapInteraccionesPuerto    │
├──────────────────────────────────────────────────────┤
│  app/libreria/  (cross-cutting)                      │
│  ├── excepciones.py        → jerarquía ErrorRpa      │
│  ├── configuracion_logging.py → LoggerCaptura        │
│  ├── reintentos.py         → decorador @reintentar   │
│  └── utils.py              → CSV, procesos, fechas   │
└──────────────────────────────────────────────────────┘
```

### Responsabilidades por capa

- **`app/dominio/`** — Lógica de negocio pura e interfaces (entidades, puertos,
  servicios de fechas). Sin imports de infraestructura.
- **`app/aplicacion/`** — Orquestación. `arranque.py` construye el grafo de
  dependencias (DI) y carga la configuración (`.env` + BD). `tuberia.py`
  ejecuta las historias secuencialmente con reanudación y notificaciones.
  `UtilidadesDB` centraliza el acceso a `ticket_insumo` y `control_hu`.
- **`app/infraestructura/`** — Implementaciones de I/O. `ServidorSQL`
  implementa `PuertoBaseDatos` con una única conexión reutilizada (abierta
  perezosamente, reabierta si el servidor la cerró, cerrada en `main.py`
  vía `finally`). `RemitenteCorreoEWS` implementa `RemitenteCorreo` via
  exchangelib + OAuth2. Los adaptadores SAP usan `win32com` (COM).
- **`app/libreria/`** — Concerns transversales: logger con captura de pantalla
  en error, decorador `@reintentar`, jerarquía de excepciones y utilidades de
  normalización de CSV/procesos/fechas.

## Detalles clave

- **Gestor de paquetes**: `uv` (no pip). Agregar con `uv add`, dev con
  `uv add --dev`. Lockfile: `uv.lock`.
- **Linter/Formatter**: `ruff` configurado en `ruff.toml` — line-length **100**,
  target py311, selects E/W/F/UP/B/I, ignore W291, double quotes.
- **Python**: `>=3.11` (`.python-version` + `pyproject.toml`).
- **Framework de pruebas**: `pytest>=8.0.0` (dev dependency). La suite se
  reconstruye; actualmente no hay tests activos.

### Configuración desde archivo `.env`

`.env` cargado en runtime via `pydantic-settings` (clase `ConfiguracionRoot`).
Delimitador `__` para modelos anidados:

| Variable env | Campo | Modelo |
|---|---|---|
| `BASE_DATOS__IP` | `base_datos.ip` | `ModeloBaseDatos` |
| `BASE_DATOS__USUARIO` | `base_datos.usuario` | |
| `BASE_DATOS__CONTRASENA` | `base_datos.contrasena` | |
| `BASE_DATOS__BASE_DATO` | `base_datos.base_datos` | |
| `BASE_DATOS__ESQUEMA` | `base_datos.esquema` | |
| `BASE_DATOS__SERVIDOR_CONFIAR_CERTIFICADO` | `base_datos.servidor_confiar_certificado` | bool, default `True` |
| `LOGS__CARPETA_RAIZ` | `logs.carpeta_raiz` | `ConfigLogging` |
| `LOGS__MENSAJE_INICIO` | `logs.mensaje_inicio` | |
| `LOGS__MENSAJE_FINAL` | `logs.mensaje_final` | |
| `EWS__ID_CLIENTE` | `ews.id_cliente` | `ConfigRemitenteCorreo` |
| `EWS__ID_TENANT` | `ews.id_tenant` | |
| `EWS__USUARIO` | `ews.usuario` | |
| `EWS__SECRETO` | `ews.secreto` | |
| `EWS__SERVIDOR` | `ews.servidor` | |
| `SAP__CONEXION_CORPORATIVO` | `sap.conexion_corporativo` | `ConfigCredencialesSap` |
| `SAP__CONEXION_SALUD` | `sap.conexion_salud` | |
| `SAP__CLIENTE` | `sap.cliente` | |
| `SAP__USUARIO` | `sap.usuario` | |
| `SAP__CONTRASENA_CORPORATIVO` | `sap.contrasena_corporativo` | |
| `SAP__CONTRASENA_SALUD` | `sap.contrasena_salud` | |

### Configuración desde base de datos (tabla `parametros`)

Los parámetros operativos del bot se almacenan en la tabla `parametros` y se
cargan al iniciar mediante `ConexionBasedatos.obtener_base_datos_config()`.
El resultado es una instancia de `ConfiguracionApp` (pydantic `BaseModel`)
que **valida y convierte tipos automáticamente**. El nombre del campo debe
coincidir **exactamente** con la columna `nombre` de la tabla.

Grupos de parámetros declarados en `ConfiguracionApp`:

- **General**: `CANTIDAD_INTENTOS`, `DELAY_ALTO/MEDIO/BAJO` (int),
  `DEPURAR_LOGS` (bool), `TIEMPO_DIAS_DEPURAR_LOG`, `NIVEL_LOG`,
  `HORAS_CONSULTA_TICKET`, `NOMBRE_PROCESO`, `NICKNAME_PROCESO`.
- **Rutas**: `FOLDER_LOCAL`, `RUTA_INPUT`, `RUTA_OUTPUT`, `RUTA_TEMPORALES`,
  `LOGS_AUDITORIA`, `SCREENSHOTS`.
- **Insumo Excel**: `NOMBRE_INSUMO`, `HOJAS_INSUMO` (list), `NOMBRE_HOJA_CORREOS`,
  `NOMBRE_TABLA_CORREOS`, `NOMBRE_HOJA_CALENDARIO`, `COLS_REPORTES` (list).
- **SAP**: `EJECUTABLE_SAP`, `TRANSACCION_REPORTE`, `TRANSACCION_HISTORIAL`,
  `TRANSACCION_SE`, `TRANSACCIONES_ACTIVAS` (str JSON), `CUENTA_MAYOR`,
  `CUENTA_TRANSITORIA`, `LAYOUT_TRANSITORIA`, `NOMBRE_TMP_TX`,
  `TIEMPO_PROGRAMACION` (int), `ESPERA_REPORTE` (int).
- **Reportes**: `FILAS_NO_NECESARIAS_REPORTE`, `COLUMNAS_REPORTE_TRANSITORIA`
  (list), `NOMBRE_HOJA_REPORTE_LIMPIO`, `COLUMNAS_ADICIONALES_REPORTE`
  (str JSON), `NOMBRE_INFORME_FINAL`, `NOMBRE_HOJA_INFORME_FINAL`,
  `COLUMNAS_A_SUPRIMIR_INFORME` (list), `NOMBRE_HOJA_PROPMULT`,
  `NOMBRE_HOJA_UNIDAD_DETALLADA`, `NOMBRE_HOJA_SUBDIVISION`,
  `NOMBRES_COLUMNAS_NORMALIZADOS` (str JSON).
- **Compensaciones**: `MONEDA_PLANTILLA`, `ID_PROCESO`, `NUMERO_CUENTA`,
  `TX_CARGAR_COMPENSACIONES`, `TX_EJECUTAR_COMPNESACIONES` (nombre exacto del
  campo), `PREFIJO_FICHERO`, `FORMATO_TRANSFERENCIA`,
  `CANTIDAD_INTENTOS_COMPENSACIONES` (int), `MSG_COMPENSACIONES`,
  `ASUNTO_COMPENSACIONES`.
- **Ejecución**: `HISTORIAS_ACTIVAS` (list) — HUs que corre la tubería;
  incluir `HU06` para habilitar las compensaciones.
- **Notificaciones**: `NOTIFICACION_INICIO/FIN/ERROR`,
  `MENSAJE_NOTIFICACION_INICIO/FINAL/ERROR`,
  `NOTIFICACION_ERROR_REPORTE`, `MENSAJE_NOTIFICACION_ERROR_REPORTE`.

El `model_validator` `_normalizar_valores_crudos` en `ConfiguracionApp` recorre
todos los campos y convierte automáticamente:
- `str` → `bool` reconociendo `true/1/si/sí/yes` / `false/0/no`
- `str` → `list[str]` separando por pipe `|`
- El resto se delega a pydantic (convierte `"42"` → `42` para `int`, etc.)

**Para agregar un nuevo parámetro**:
1. Añadir el campo a `ConfiguracionApp` con su tipo (nombre idéntico a la tabla).
2. Insertar la fila en la tabla `parametros`.
3. Acceder como `config.NUEVO_CAMPO`.

### Base de datos

SQL Server via **ODBC Driver 17** (pyodbc). Esquema definido en
`.database/ddl-structure-migracion-cuentas-transitorias-tor.sql`.
`ServidorSQL` mantiene una única conexión reutilizada: se abre perezosamente,
se reabre si el servidor la cerró y se cierra explícitamente con `cerrar()`
al finalizar la aplicación.

**Tablas:**

| Tabla | Propósito |
|---|---|
| `parametros` | `nombre` (PK), `valor`, `descripcion` (nullable). El tipo vive solo en `ConfiguracionApp`. |
| `correos` | `correo` (PK), `negocio`, `nombre`, `tipo_notificacion` (`TO`/`CC`). Cargada desde el insumo Excel por US01. |
| `ticket_insumo` | Control de ejecución: `maquina`, `estado`, `observaciones`, `fecha_reporte`, `marca_programacion`, `tipo_reporte`. |
| `control_hu` | `codigo_hu` + `id_ticket` (PK), `estado` (0/1), `contexto` (JSON), `tipo_reporte` por historia. |
| `calendario_cierre` | Fechas de cierre y procesamiento por mes (referencia). |
| `nit`, `razon_social`, `denominacion_compras`, `logistico_compras`, `punto_recibo`, `usuario_creacion` | Información descargada de SAP vía SE16. |
| `tmp_argumentos` | Tabla temporal para lookups por lotes (`InsertarDatosEnColumnas`). |

### Logging

`ManejadorArchivoDiario` (hereda de `logging.FileHandler`) rota diariamente.
Formato nombre archivo: `LOG_<COMPUTERNAME>_<USERNAME>_YYYYMMDD.log`.
Formato mensaje: `%Y-%m-%d %H:%M:%S | LEVEL | logger: | message` (una línea).

`LoggerCaptura` (custom `Logger`) sobreescribe `.error()` para:
1. Tomar captura de pantalla via `pyautogui.screenshot()`
2. Guardar en `logs/capturas_pantalla/ERROR_<COMPUTERNAME>_<USERNAME>_YYYYMMDD_HHMMSS.png`
3. Adjuntar ruta de captura al mensaje y **retornar la ruta** (la usan la
   `Tuberia` y `obtener_ruta_log()` para adjuntar el log activo a los correos)

Configurado en `arranque.py` via `configurar_logging()`. Las librerías externas
(`exchangelib`, `requests_oauthlib`, `urllib3`) se fijan en nivel `WARNING` para
evitar ruido en los logs. `DEPURAR_LOGS` + `TIEMPO_DIAS_DEPURAR_LOG` controlan
la depuración de logs y temporales antiguos (US00).

### Notificaciones (correo)

- **Puerto**: `RemitenteCorreo` ABC en `app/dominio/puertos/correo.py`
- **Adaptador**: `RemitenteCorreoEWS` en `app/infraestructura/correo/servicio_ews.py`
  — exchangelib con OAuth2 (client credentials), adjuntos con `FileAttachment`
  y envío HTML.
- **Value objects**: `Correo`, `ConfigRemitenteCorreo`, `TiposDestinatarios`
  en `app/dominio/entidades/correo.py`.
- **Destinatarios**: leídos del insumo Excel (hoja `NOMBRE_HOJA_CORREOS`) por
  `obtener_correos_insumo.obtener_correos_notificacion()` al momento del arranque:
  negocio (TO), soporte RPA (TO) y copias (CC).
- **Servicio**: `ServicioNotificacion` en
  `app/aplicacion/notificaciones/servicio_notificacion.py` — wrappea remitente +
  Jinja2 (`plantilla.html`: titulo, descripcion, proceso, estado, bot,
  fecha_hora). Antes de renderizar el HTML elimina los corchetes del asunto
  (`re.sub(r"\[.*?\]", "", asunto)`) para usarlo como título. Los fallos de
  envío se registran como WARNING sin tumbar el proceso.
- La `Tuberia` envía error **duplicado**: uno a negocio+soporte con captura, y
  otro solo a soporte con el log activo adjunto.

### Tubería / Historias de Usuario

- **Puerto**: `HistoriaUsuario` ABC en `app/dominio/puertos/interfaces/us.py` —
  requiere `ejecutar()` + atributo de clase `codigo_hu` + property `nombre`.
- **Orquestador**: `Tuberia` en `app/aplicacion/tuberia.py` — consulta
  `ctx_ejecucion` en cada iteración; ejecuta solo HUs activas (HU00 siempre);
  marca completado en `control_hu`; al fallar notifica, marca observación de
  error en el ticket y corta retornando código 1; al finalizar notifica con el
  estado real (completado/error) y cierra el ticket si todo salió bien.
- **Contexto de ejecución**: `ContextoApp` (dataclass mutable) +
  `ContextoEjecucion` (`historias_activas`, `id_ticket`, `parametros_reporte`,
  `ejecutar_compensaciones` bool, default `True`), en
  `app/dominio/entidades/contexto.py`. US00 lo asigna.
- **Reanudación**: cada HU guarda su contexto JSON en `control_hu`
  (`actualizar_contexto_hu`) y sus sub-actividades con estado
  `PENDIENTE/COMPLETADO` (IntEnum); al re-ejecutar se omiten las completadas.
- **Historias implementadas**:
  - `DespliegueAmbienteUS00` (US00) — carpetas, depuración de logs/temporales,
    validación del insumo (hojas `HOJAS_INSUMO`), ticket activo (`HORAS_CONSULTA_TICKET`)
    o nuevo, HUs activas, `ParametrosReporte` desde la hoja calendario con la
    fecha actual (`planificar_dia`: CIERRE / BASE / ventana extemporánea),
    persistencia de `fecha_reporte` del ticket, marca `tipo_reporte = 'CIERRE'`
    en `control_hu` cuando aplica y calcula `ejecutar_compensaciones` según el
    rango de días de espera (`ESPERAR DIAS HABILES`) del calendario.
  - `CargueInsumosDBUS01` (US01) — hoja correos del Excel → tabla `correos`
    (TRUNCATE + INSERT con rollback).
  - `ProgramacionReporteSapUS02` (US02) — login SAP, limpieza del historial de
    jobs, programación del job (fecha `PA_STIDA` del ticket), espera de
    finalización y descarga del CSV a `RUTA_TEMPORALES`.
  - `GenerarInformeBaseUS03` (US03) — depuración del reporte transitoria,
    truncado de tablas de transacciones, descarga de información con sesiones
    SAP corporativo y salud (transacciones SE16), bulk insert en BD y copia del
    informe base a `RUTA_OUTPUT`.
  - `ConsolidarReporteBaseUS04` (US04) — inserción de columnas adicionales
    (`TRANSACCIONES_ACTIVAS` + `COLUMNAS_ADICIONALES_REPORTE`), lookups
    (`InsertarDatosEnColumnas` contra BD y hojas del insumo), supresión de
    columnas, normalización numérica y de `usuario_creacion`, desglose de
    fechas y generación del informe final.
  - `ReporteExtemporaneoUS05` (US05) — si el calendario lo indica: crea (o
    reutiliza) un ticket tipo `EXTEMPORANEO`, ejecuta US02–US04 con
    `informe_extemporaneo=True` bajo ese ticket, restablece el ticket original
    y completa el extemporáneo.
  - `CompensacionesValorCeroUS06` (US06) — si `ctx_ejecucion.ejecutar_compensaciones`
    es `True`: toma el reporte depurado del contexto de US03, identifica con
    `ValoresCero` los documentos cuyo importe suma cero, genera el archivo plano
    `compensaciones_<ddmmyyyy>.txt` (lotes divididos por CeBe si superan 999
    posiciones), adiciona la hoja `valores-cero` al reporte original, copia el
    reporte a `RUTA_OUTPUT`, y carga/ejecuta el plano en SAP corporativo con
    reintentos; persiste el contexto y notifica los resultados con adjuntos.
- **Entry point**: `main.py` — `principal()` construye `ContextoApp` via
  `ArranqueBot.arranque()`, arma la reportería con `crear_reporteria()`, agrega
  `CompensacionesValorCeroUS06` al final de la tubería, instancia la `Tuberia`
  y cierra la conexión BD en `finally`.
- **Ejecución programada**: `execute.bat` (raíz) lanza `python -m app.main`
  usando `.venv\Scripts\python.exe`, redirige salida a
  `consola-cuenta-transitoria.log` y evita ejecuciones simultáneas con el lock
  `cuenta-transitoria.lock`.

### Integración SAP (infraestructura/erp)

- **`SapGuiScriptingAdapter`** (`SapConectorPuerto`): levanta/valida el proceso
  `saplogon.exe` (`EJECUTABLE_SAP`), abre la conexión por nombre
  (`SAP__CONEXION_CORPORATIVO` / `SAP__CONEXION_SALUD`), diligencia cliente,
  usuario, contraseña e idioma (ES) y valida la barra de estado (`MessageType=E`
  lanza `ErrorInicioSesionSAP`). `obtener_sesion_sap()` envuelve el login con
  `@reintentar(CANTIDAD_INTENTOS, DELAY_BAJO)`.
- **`SapInteraccionesAdaptador`** (`SapInteraccionesPuerto`): `iniciar_transaccion`,
  `llenar_campo`, `clic`, `obtener_campo/elemento`, `seleccionar_radio/tab`,
  `simular_key(vkey)`, `obtener_texto_barra_estado`, `check_opcion`,
  `boton_barra_herramientas`, `activar_elemento_tabla`, `doble_clic_tabla` y
  `elemento_tabla`.
- **Transacciones SE16** (`app/aplicacion/funciones/transacciones/`):
  - `tx00_general_se16.TransaccionSE16` — flujo base: consulta BD → clipboard →
    selección múltiple en SE16 → export CSV a `NOMBRE_TMP_TX` → normalización
    (`utils.normalizacion`) para bulk insert.
  - Especializaciones: `tx01_nit`, `tx02_razon_social`,
    `tx03_denominacion_compras`, `tx04_logistico_compras`, `tx05_punto_recibo`,
    `tx06_usuario_creacion` (tabla y columnas por clase: `TRANSACCION_TABLA`,
    `COLUMNAS`, `CODIGO_TX`).
- **`ProgramadorJobSap`** — diligencia el formulario del reporte (cuenta mayor,
  `PA_STIDA`, layout, sociedad), programa el job en segundo plano a
  `now + TIEMPO_PROGRAMACION` minutos y persiste `marca_programacion`.
- **`DescargarReporteTransitoria`** — espera hasta `marca_programacion +
  ESPERA_REPORTE`, localiza el job por fecha/hora en el historial, espera estado
  terminado, calcula páginas, exporta el CSV a `RUTA_TEMPORALES` con nombre
  `TransitoriaConsolidadoBase[_EXTM]_<ddmmyyyy>.csv`.
- La limpieza del historial de jobs se ejecuta antes de cada programación (US02).
- **`CargarCompensacionesSAP`** — inicia `TX_CARGAR_COMPENSACIONES`, diligencia
  el archivo fuente/destino y `FORMATO_TRANSFERENCIA`, marca sobreescritura,
  guarda y valida autorización/errores de la barra de estado.
- **`EjecutarCompensaciones`** — inicia `TX_EJECUTAR_COMPNESACIONES`, ejecuta el
  archivo en `PREFIJO_FICHERO`, espera `XFINISHED` hasta
  `CANTIDAD_INTENTOS_COMPENSACIONES` con `DELAY_ALTO`, descarga el CSV de
  resultados a `RUTA_TEMPORALES` y retorna `{errores, registros, archivo}`.
- **`ValoresCero`** (`funciones/obtener_valores_cero.py`) — agrupa por
  `Doc.compr.` los registros cuyo `Importe en ML` suma 0, construye lotes con
  `NUMERO DE LOTE` (libro mayor + documento o CeBe si supera 999 posiciones),
  aplica la plantilla de compensación con `ID_PROCESO`, `NUMERO_CUENTA`,
  `MONEDA_PLANTILLA` y fechas `dd.MM.yyyy` solo si `es_ultimo_dia_mes`.

### Servicio de fechas y utilidades

- `fechas_reporte.py`: `mes_actual`, `mes_anterior`, `ultimo_dia_mes_anterior`,
  `es_cierre`, `en_ventana_extemporaneo`, `planificar_dia` y
  `es_ultimo_dia_mes` (usada por las compensaciones para asignar fechas).
- `utils.py`: `normalizacion`/`normalizar_archivo_csv`/`detectar_encoding`,
  `leer_archivo_excel`, `agregar_hojas` (escritura con `xlsxwriter`, omite
  hojas vacías), `dinamica` (pivot_table), `es_dia_habil`,
  `obtener_nombre_dia/mes`, `obtener_proceso` y `terminar_proceso`.

### Decorador @reintentar

`app/libreria/reintentos.py` —
`@reintentar(veces=3, segundos_espera=2.0, excepciones=(Exception,))`.
También usable como `reintentar(n)(func)` para envolver funciones en runtime
(así lo hacen US02/US03 con sus sub-actividades). Loggea cada fallo a WARNING.

### Jerarquía de excepciones

```
Exception
├── ErrorRemitenteEWS                       (legacy, hijo directo de Exception)
└── ErrorRpa                                (base del framework)
    ├── ErrorInicioSesionSAP                (login SAP)
    ├── ErrorCierreSesionSAP                (logout SAP)
    ├── ErrorConexionSap                    (job no programado / sesión perdida)
    ├── ErrorElementoSapNoEncontrado        (elemento GUI no encontrado, guarda id)
    ├── ErrorRemitenteCorreo                (envío de correo)
    ├── ErrorFlujoTrabajo                   (regla de negocio, ej. reglas de división)
    ├── ErrorInsumoNoEncontrado             (insumo Excel ausente)
    │   ├── ErrorReporteTransitoriaCancelado
    │   └── ErrorReporteTransitoriaNoEncontrado
    ├── ErrorHojasFaltanteEnArchivoInsumo   (hojas faltantes en el insumo)
    ├── ErrorCargueInsumo                   (fallo cargando hoja → tabla)
    └── CalendarioIncompletoError es Exception directa (fechas del calendario)
```

Nota: `CalendarioIncompletoError` hereda de `Exception`, no de `ErrorRpa`.

### Dependencias

**Producción** (desde `pyproject.toml`):
- `pandas>=3.0.3` — lectura/transformación de Excel y CSV
- `openpyxl` — motor Excel por defecto de pandas (fallback)
- `python-calamine` — motor de **lectura** Excel (`pd.read_excel(engine="calamine")`,
  ~5–10× más rápido que openpyxl); usado en todas las lecturas del proyecto
- `xlsxwriter` — motor de **escritura** Excel (`df.to_excel(engine="xlsxwriter")`,
  ~3–5× más rápido que openpyxl); usado en `us04` y `depurar_reporte_transitoria`
- `xlrd` — lectura de formatos legados
- `pyodbc>=5.3.0` — conexión SQL Server
- `exchangelib>=5.6.0` — correo EWS via OAuth2
- `jinja2>=3.1.6` — plantillas HTML de correo
- `pydantic>=2.13.4` / `pydantic-settings>=2.14.2` — configuración y validación
- `pywin32>=312` — COM para SAP GUI Scripting
- `psutil>=7.2.2` — gestión del proceso `saplogon.exe`
- `pyautogui>=0.9.54` — captura de pantalla en errores
- `babel` / `holidays-co` — fechas y días hábiles en español (CO)

**Dev**:
- `pytest>=8.0.0` — framework de pruebas
- `ruff>=0.15.20` — linter + formatter
- `typing-extensions` — `override`

## Paso a producción (Git Flow)

El procedimiento completo está documentado en el `README.md`
(sección **🚢 Paso a producción (Git Flow)**). Resumen de pasos y checks:

1. En `develop` limpio: `git flow release start X.Y.Z`.
2. Actualizar versión (`pyproject.toml`, `uv.lock`), badge/README, `CHANGELOG`
   y `AGENTS.md` si aplica.
3. Validar con `uv run pytest` y `ruff check .`.
4. Cerrar con `git flow release finish X.Y.Z` (fusiona a `main`/`develop` y
   crea el tag) y publicar con `git push origin main`, `git push origin develop`
   y `git push origin --tags`.
5. En la máquina de producción: `git checkout main`, `git pull origin main`,
   verificar el tag (`git describe --tags --exact-match`) y `uv sync`.
6. Revisar diferencias de BD entre producción y desarrollo contra
   `.database/ddl-structure-migracion-cuentas-transitorias-tor.sql`:
   incorporar al DDL lo que exista en producción y falte en el repositorio
   (ej. columnas `tipo_reporte`); aplicar en producción solo los cambios
   pendientes de la release, sin ejecutar el DDL completo.
7. Verificar parámetros nuevos en `parametros` y actualizar insumo Excel y
   `.env` de producción.
8. Checks obligatorios:
   - `Select-String -Path pyproject.toml -Pattern '^version'` → coincide con el tag.
   - `uv run python -c "from app.aplicacion.arranque import ArranqueBot; ArranqueBot.arranque(); print('ARRANQUE OK')"`
     → debe imprimir `ARRANQUE OK`.
9. Ejecutar (`execute.bat`/tarea programada) y verificar logs, notificaciones,
   `ticket_insumo` y `control_hu`.

## Set de pruebas

La suite se encuentra en reconstrucción: actualmente no hay tests activos
(`tests/` contiene solo los paquetes). Ejecutar: `uv run pytest`.

## NOTA para agentes de IA

Este archivo es la fuente única de verdad sobre la arquitectura del proyecto.
Antes de proponer cambios, leer este archivo completo.
No asumir convenciones que no estén documentadas aquí.
El naming del proyecto está en español (clases, funciones, variables, archivos, comentarios).
Mantener coherencia con el naming existente.

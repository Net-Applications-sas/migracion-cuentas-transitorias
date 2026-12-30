# migracion-rpa-cuentas-transitorias

![Versión](https://img.shields.io/badge/version-2.0.0-blue?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-ODBC_17-CC2927?style=flat-square&logo=microsoftsqlserver&logoColor=white)
![SAP](https://img.shields.io/badge/SAP-GUI_Scripting-0A6ED1?style=flat-square&logo=sap&logoColor=white)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?style=flat-square&logo=python&logoColor=black)
![uv](https://img.shields.io/badge/package_manager-uv-DE5FE9?style=flat-square)
![Arquitectura](https://img.shields.io/badge/arquitectura-hexagonal-6f42c1?style=flat-square)
![Estado](https://img.shields.io/badge/estado-en_desarrollo-yellow?style=flat-square)
![Licencia](https://img.shields.io/badge/uso-interno_Colsubsidio-lightgrey?style=flat-square)

**Bot RPA** que automatiza **SAP GUI** para migrar y conciliar cuentas transitorias
(locale CO/ES), desde la descarga de datos en SAP hasta el informe final consolidado,
con notificaciones por correo a negocio y soporte en cada etapa.

Construido con **Python 3.11** y **Arquitectura Hexagonal** (Puertos y Adaptadores)
para mantener la lógica de negocio desacoplada de los detalles técnicos
(SAP GUI Scripting, SQL Server, correo Exchange).

---

## ✨ ¿Qué hace el bot?

El proceso se orquesta como una **tubería de historias de usuario** que se ejecutan
en secuencia. Cada historia es una unidad independiente, reanudable y monitoreada:

| HU | Historia | Descripción |
|----|----------|-------------|
| **US00** | Despliegue del ambiente | Crea carpetas locales, depura logs/temporales por retención, valida el insumo Excel y sus hojas, y prepara el ticket de ejecución con los parámetros del calendario de cierre. |
| **US01** | Cargue de insumos a BD | Carga la hoja de correos del insumo Excel hacia la tabla `correos` (reemplazo completo por ejecución). |
| **US02** | Reporte transitoria (SAP) | Limpia el historial de jobs, programa el job del reporte con la fecha `PA_STIDA` del calendario, espera su finalización y descarga el CSV localmente. |
| **US03** | Creación del informe base | Depura el reporte descargado, descarga información complementaria vía transacciones SE16 en SAP corporativo y salud, la almacena en BD y genera el informe base. |
| **US04** | Consolidación del reporte | Enriquece el informe con lookups contra BD y hojas del insumo (NIT, razón social, denominaciones, punto de recibo, negocio), depura columnas y genera el informe final. |
| **US05** | Reporte extemporáneo | Cuando el calendario lo indica, crea un ticket extemporáneo y re-ejecuta US02–US04 con la fecha extemporánea del calendario. |
| **US06** | Compensaciones valor cero | Detecta los documentos del reporte depurado cuyo importe suma cero, genera archivos planos de compensación, los carga y ejecuta en SAP, descarga el resultado y notifica a negocio y soporte. Se omite durante los días de espera definidos en el calendario. |

Cada fallo notifica por correo a negocio y soporte (con captura de pantalla y log
adjuntos) y detiene la tubería con código de salida `1`.

> **US06** solo se ejecuta si `HU06` está incluido en `HISTORIAS_ACTIVAS` y si
> la fecha actual está fuera del rango de días de espera indicado por la columna
> `ESPERAR DIAS HABILES` de la hoja calendario del insumo.

---

## 🏛️ Arquitectura

```
app/
├── main.py                          # Punto de entrada
├── aplicacion/                      # Orquestación
│   ├── arranque.py                  # Contenedor DI (bootstrap)
│   ├── tuberia.py                   # Orquestador de historias de usuario
│   ├── historias_usuario/           # US00 - US06
│   ├── funciones/                   # Helpers: config BD, tickets, SAP, depuración
│   │   ├── obtener_valores_cero.py  # Generación de planos de compensación
│   │   ├── cargar_compensaciones_sap.py
│   │   ├── ejecutar_compensaciones.py
│   │   └── transacciones/           # Transacciones SE16 (tx00 - tx06)
│   └── notificaciones/              # Servicio de correo + plantilla HTML
├── dominio/                         # Lógica de negocio pura
│   ├── configuracion.py             # ConfiguracionRoot (.env) + ConfiguracionApp (BD)
│   ├── entidades/                   # Modelos: BD, correo, SAP, contexto, insumos...
│   ├── puertos/                     # Interfaces: BD, correo, SAP, HUs, transacciones
│   └── services/                    # fechas_reporte (calendario de cierre)
├── infraestructura/                 # Implementaciones I/O
│   ├── base_datos/servidor_sql.py   # PuertoBaseDatos (pyodbc)
│   ├── correo/servicio_ews.py       # RemitenteCorreo (exchangelib + OAuth2)
│   └── erp/                         # SAP GUI Scripting (sesión + interacciones)
└── libreria/                        # Cross-cutting
    ├── excepciones.py               # Jerarquía ErrorRpa
    ├── configuracion_logging.py     # Logs diarios + captura de pantalla
    ├── reintentos.py                # Decorador @reintentar
    └── utils.py                     # Normalización CSV, procesos, fechas
```

**Flujo de ejecución:**

```
main.py
  └─ ArranqueBot.arranque()   → carga .env, BD, notificador → ContextoApp
  └─ Tuberia.ejecutar()       → ejecuta las HUs activas en orden:
       ├─ US00 despliega el ambiente y define el ticket + calendario
       ├─ US01-US04 generan el reporte del mes
       ├─ US05 genera el reporte extemporáneo (si el calendario lo indica)
       ├─ US06 ejecuta las compensaciones de valor cero (si está activa y el calendario lo permite)
       └─ notifica inicio / errores / fin por correo
```

---

## ⚙️ Configuración

### 1. Variables de entorno (`.env`)

Crear un archivo `.env` en la raíz del proyecto (delimitador anidado `__`):

```ini
# Base de datos SQL Server
BASE_DATOS__IP=192.168.x.x
BASE_DATOS__USUARIO=rpa_user
BASE_DATOS__CONTRASENA=********
BASE_DATOS__BASE_DATO=RPA_QA
BASE_DATOS__ESQUEMA=mig_cuentas_transitorias
# Opcional (default: true). false = valida el certificado TLS del servidor
BASE_DATOS__SERVIDOR_CONFIAR_CERTIFICADO=true

# Logs
LOGS__CARPETA_RAIZ=C:\Ruta\a\logs
LOGS__MENSAJE_INICIO=Proceso iniciado correctamente
LOGS__MENSAJE_FINAL=Proceso terminado correctamente

# Correo EWS (Exchange) con OAuth2
EWS__ID_CLIENTE=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EWS__ID_TENANT=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EWS__USUARIO=correo@colsubsidio.com
EWS__SECRETO=********
EWS__SERVIDOR=outlook.office365.com

# Credenciales SAP (dos conexiones)
SAP__CONEXION_CORPORATIVO=NombreConexionCorporativo
SAP__CONEXION_SALUD=NombreConexionSalud
SAP__CLIENTE=100
SAP__USUARIO=RPA_USER
SAP__CONTRASENA_CORPORATIVO=********
SAP__CONTRASENA_SALUD=********
```

> El archivo `.env` está en `.gitignore`: las credenciales no se versionan.

### 2. Parámetros operativos (tabla `parametros`)

Los parámetros operativos viven en la tabla `parametros` de SQL Server
(columnas `nombre`, `valor`, `descripcion`) y se cargan al iniciar en una
instancia validada de `ConfiguracionApp`.

| Grupo | Parámetros |
|-------|------------|
| **General** | `CANTIDAD_INTENTOS`, `DELAY_ALTO`, `DELAY_MEDIO`, `DELAY_BAJO`, `DEPURAR_LOGS` (bool), `TIEMPO_DIAS_DEPURAR_LOG`, `NIVEL_LOG`, `HORAS_CONSULTA_TICKET`, `NOMBRE_PROCESO`, `NICKNAME_PROCESO` |
| **Rutas** | `FOLDER_LOCAL`, `RUTA_INPUT`, `RUTA_OUTPUT`, `RUTA_TEMPORALES`, `LOGS_AUDITORIA`, `SCREENSHOTS` |
| **Insumo Excel** | `NOMBRE_INSUMO`, `HOJAS_INSUMO` (lista `a\|b`), `NOMBRE_HOJA_CORREOS`, `NOMBRE_TABLA_CORREOS`, `NOMBRE_HOJA_CALENDARIO`, `COLS_REPORTES` (lista) |
| **SAP** | `EJECUTABLE_SAP`, `TRANSACCION_REPORTE`, `TRANSACCION_HISTORIAL`, `TRANSACCION_SE`, `TRANSACCIONES_ACTIVAS` (JSON), `CUENTA_MAYOR`, `CUENTA_TRANSITORIA`, `LAYOUT_TRANSITORIA`, `NOMBRE_TMP_TX`, `TIEMPO_PROGRAMACION`, `ESPERA_REPORTE` |
| **Reportes** | `FILAS_NO_NECESARIAS_REPORTE`, `COLUMNAS_REPORTE_TRANSITORIA` (lista), `NOMBRE_HOJA_REPORTE_LIMPIO`, `COLUMNAS_ADICIONALES_REPORTE` (JSON), `NOMBRE_INFORME_FINAL`, `NOMBRE_HOJA_INFORME_FINAL`, `COLUMNAS_A_SUPRIMIR_INFORME` (lista), `NOMBRE_HOJA_PROPMULT`, `NOMBRE_HOJA_UNIDAD_DETALLADA`, `NOMBRE_HOJA_SUBDIVISION`, `NOMBRES_COLUMNAS_NORMALIZADOS` (JSON) |
| **Compensaciones** | `MONEDA_PLANTILLA`, `ID_PROCESO`, `NUMERO_CUENTA`, `TX_CARGAR_COMPENSACIONES`, `TX_EJECUTAR_COMPNESACIONES` (nombre exacto del campo), `PREFIJO_FICHERO`, `FORMATO_TRANSFERENCIA`, `CANTIDAD_INTENTOS_COMPENSACIONES`, `MSG_COMPENSACIONES`, `ASUNTO_COMPENSACIONES` |
| **Ejecución** | `HISTORIAS_ACTIVAS` (lista) — controla qué HUs corre la tubería; incluir `HU06` para habilitar las compensaciones |
| **Notificaciones** | `NOTIFICACION_INICIO`, `NOTIFICACION_FIN`, `NOTIFICACION_ERROR`, `MENSAJE_NOTIFICACION_INICIO`, `MENSAJE_NOTIFICACION_FINAL`, `MENSAJE_NOTIFICACION_ERROR`, `NOTIFICACION_ERROR_REPORTE`, `MENSAJE_NOTIFICACION_ERROR_REPORTE` |

**Conversiones automáticas** (via `model_validator`): `bool` acepta
`true/1/si/sí/yes` y `false/0/no`; `list[str]` acepta valores separados por
pipe `|`; el resto lo convierte pydantic (`"42"` → `42`).

**Agregar un parámetro nuevo** solo requiere:

1. Añadir el campo a `ConfiguracionApp` (`app/dominio/configuracion.py`) con el
   nombre **exactamente igual** al de la tabla (pydantic no normaliza nombres).
2. Insertar la fila en `parametros`:

   ```sql
   INSERT INTO mig_cuentas_transitorias.parametros (nombre, valor, descripcion)
   VALUES ('MiNuevoParametro', 'valor_deseado', 'Descripción opcional');
   ```

3. Usarlo: `config.MiNuevoParametro`.

---

## 🗄️ Base de datos

SQL Server vía **ODBC Driver 17**. Script DDL:
[`.database/ddl-structure-migracion-cuentas-transitorias-tor.sql`](.database/ddl-structure-migracion-cuentas-transitorias-tor.sql)

| Tabla | Propósito |
|-------|-----------|
| `parametros` | Parámetros operativos del bot (`nombre` / `valor` / `descripcion`). |
| `correos` | Destinatarios de notificación (cargados desde el insumo Excel por US01). |
| `ticket_insumo` | Control de ejecución por máquina: estado, observaciones, fecha de reporte, marca de programación del job y tipo de reporte. |
| `control_hu` | Estado, contexto (JSON) y tipo de reporte de cada historia de usuario por ticket — permite reanudar ejecuciones. |
| `calendario_cierre` | Calendario de cierres y fechas de procesamiento (referencia). |
| `nit`, `razon_social`, `denominacion_compras`, `logistico_compras`, `punto_recibo`, `usuario_creacion` | Información descargada de SAP vía transacciones SE16. |
| `tmp_argumentos` | Tabla temporal para lookups por lotes sin límite de parámetros. |

La conexión se abre perezosamente en la primera consulta, se reutiliza durante
toda la corrida y se cierra al finalizar la aplicación.

---

## 🚀 Uso

```powershell
# Ejecutar el bot
uv run python -m app.main

# Lint y formato
ruff check .
ruff format .
```

### Ejecución programada (Windows)

En la raíz del proyecto se incluye `execute.bat` como lanzador para la tarea
programada de Windows:

- Ubica el Python del proyecto en `.venv\Scripts\python.exe` (debe existir).
- Evita ejecuciones simultáneas mediante el archivo candado
  `cuenta-transitoria.lock` (si existe, termina con código `2`).
- Redirige la salida de consola a `consola-cuenta-transitoria.log` y retorna el
  código de salida del bot.
- La tarea programada debe ejecutarse con la sesión del usuario iniciada y sin
  privilegios elevados, ya que SAP GUI y las capturas de pantalla requieren el
  escritorio; se recomienda desactivar el límite de duración y configurar "No
  iniciar una nueva instancia" si la tarea ya está en ejecución.

Comandos del Makefile (requieren **GitBash** en Windows):

```bash
make help        # mostrar comandos disponibles
make test        # ejecutar pruebas (uv run pytest tests -vv)
make check       # linter ruff
make fix         # auto-fix ruff
make clean       # limpiar caches (__pycache__, .pytest_cache, .ruff_cache)
make git-graph   # historial git con gráfico
```

### Ejecutar una historia de usuario de forma unitaria

Para ejecutar una historia individual durante pruebas locales, agrega
temporalmente este bloque al archivo de la historia:

```python
if __name__ == "__main__":
    from datetime import datetime

    from app.aplicacion.arranque import ArranqueBot
    from app.aplicacion.historias_usuario.us04_consolidar_reporte_base import (
        ConsolidarReporteBaseUS04,
    )
    from app.dominio.entidades.contexto import (
        ContextoEjecucion,
        ParametrosReporte,
        TipoReporte,
    )

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion(
        historias_activas=[ConsolidarReporteBaseUS04.codigo_hu],
        id_ticket=16,
        parametros_reporte=ParametrosReporte(
            tipo=TipoReporte.BASE,
            fecha=datetime.now(),
            generar_extemporaneo=False,
            fecha_extemporaneo=None,
        ),
    )
    ConsolidarReporteBaseUS04(contexto_app).ejecutar()
```

> El bot ejecuta únicamente las HUs listadas en el parámetro `HISTORIAS_ACTIVAS`
> (US00 siempre corre). Las HUs ya completadas en `control_hu` se omiten, lo que
> permite reanudar una ejecución interrumpida. Para habilitar la etapa de
> compensaciones de valor cero agrega `HU06` a la lista y configura los
> parámetros del grupo **Compensaciones** en la tabla `parametros`.

---

## 🧪 Principios hexagonales

| Principio | Aplicación |
|-----------|------------|
| **Dominio puro** | Entidades, puertos y reglas en `app/dominio/`. |
| **Puertos (interfaces)** | `PuertoBaseDatos`, `RemitenteCorreo`, `SapConectorPuerto`, `SapInteraccionesPuerto`, `HistoriaUsuario`, `Transaccion`. |
| **Adaptadores** | `ServidorSQL` (pyodbc), `RemitenteCorreoEWS` (exchangelib), adaptadores SAP GUI (`app/infraestructura/erp/`). |
| **Inversión de dependencias** | `arranque.py` construye el grafo e inyecta adaptadores en las historias. |
| **Reintentos** | `@reintentar(veces, segundos_espera, excepciones)` para operaciones inestables (login SAP, sub-actividades de HU). |
| **Observabilidad** | Logs diarios `LOG_<EQUIPO>_<USUARIO>_<fecha>.log` + captura de pantalla automática en cada `.error()`. |

---

## 👥 Información relevante

- **Autor:** Andres Felipe Silva ([AND3SIL4](https://github.com/AND3SIL4)) — Responsable Automatización RPA
- **Organización:** Colsubsidio — equipo de automatización de procesos RPA
- **Soporte:** contactar al líder del equipo para dudas o consultas técnicas
- **Licencia:** Uso interno — Colsubsidio. Todos los derechos reservados (ver [`LICENSE`](./LICENSE))
- **Historial de cambios:** ver [`CHANGELOG`](./CHANGELOG)

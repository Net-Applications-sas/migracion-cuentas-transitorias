# migracion-rpa-cuentas-transitorias

![Versión](https://img.shields.io/badge/version-0.0.1-blue?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-ODBC_17-CC2927?style=flat-square&logo=microsoftsqlserver&logoColor=white)
![Tests](https://img.shields.io/badge/tests-+63-2ea44f?style=flat-square&logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?style=flat-square&logo=ruff&logoColor=black)
![uv](https://img.shields.io/badge/package_manager-uv-DE5FE9?style=flat-square)
![Arquitectura](https://img.shields.io/badge/arquitectura-hexagonal-6f42c1?style=flat-square)
![Estado](https://img.shields.io/badge/estado-en_desarrollo-yellow?style=flat-square)
![Licencia](https://img.shields.io/badge/uso-interno_Colsubsidio-lightgrey?style=flat-square)

**Bot RPA** que automatiza SAP GUI para migrar cuentas transitorias (locale CO/ES).

Construido con **Python 3.11** y **Arquitectura Hexagonal** (Puertos y Adaptadores)
para garantizar mantenibilidad, testabilidad y bajo acoplamiento entre la lógica
de negocio y los detalles técnicos (SAP, base de datos, correo electrónico).

---

## Información relevante

- **Autor:** Andres Felipe Silva ([AND3SIL4](https://github.com/AND3SIL4)) — Responsable Automatización RPA
- **Organización:** Colsubsidio — equipo de automatización de procesos RPA
- **Soporte:** contactar al líder del equipo para dudas o consultas técnicas
- **Licencia:** Uso interno — Colsubsidio. Todos los derechos reservados. (ver [`LICENSE`](./LICENSE))
- **Lenguaje:** Python >= 3.11
- **Base de datos:** SQL Server vía ODBC Driver 17
- **Correo:** Exchange Web Services (EWS) con OAuth2
- **Gestor de paquetes:** uv
- **Linter/Formatter:** Ruff (`ruff check .` / `ruff format .`)

---

## Stack tecnológico

| Componente         | Tecnología                                       |
| ------------------ | ------------------------------------------------ |
| Lenguaje           | Python >= 3.11                                   |
| Framework RPA      | SAP GUI Scripting (pendiente de implementar)     |
| Base de datos      | SQL Server via ODBC Driver 17                    |
| Correo             | Exchange Web Services (EWS) con OAuth2           |
| Configuración      | `.env` + `pydantic-settings`                     |
| Logging            | Personalizado con captura de pantalla en errores |
| Pruebas            | pytest 8+                                        |
| Linter/Formatter   | Ruff                                             |
| Gestor de paquetes | uv                                               |

---

## Estructura del proyecto

```
app/
├── main.py                      # Punto de entrada
├── aplicacion/                  # Orquestación
│   ├── arranque.py              # Contenedor DI (bootstrap)
│   ├── contexto.py              # ContextoApp (dataclass)
│   ├── tuberia.py               # Orquestador de User Stories
│   ├── funciones/
│   │   └── parametros_config.py # Carga configuración desde BD
│   ├── historias_usuario/
│   │   └── us00_configuracion_entorno.py  # US00: crear carpetas
│   └── notificaciones/
│       ├── servicio_notificacion.py       # Servicio de correo
│       ├── mensajes.py                    # Renderizador Jinja2
│       └── plantilla.html                 # Plantilla HTML email
├── dominio/                     # Lógica de negocio pura
│   ├── configuracion.py         # Settings (pydantic)
│   ├── entidades/
│   │   ├── base_datos.py        # ModeloBaseDatos
│   │   └── correo.py           # Correo + ConfigRemitenteCorreo
│   └── puertos/
│       ├── base_datos.py        # PuertoBaseDatos + CursorBaseDatos
│       ├── correo.py           # RemitenteCorreo
│       └── historias_usuario/
│           └── us_base.py       # HistoriaUsuario
├── infraestructura/             # Implementaciones I/O
│   ├── base_datos/
│   │   └── servidor_sql.py     # PuertoBaseDatos (pyodbc)
│   └── correo/
│       └── servicio_ews.py     # RemitenteCorreoEWS (exchangelib)
└── libreria/                    # Cross-cutting
    ├── excepciones.py           # Jerarquía ErrorRpa
    ├── configuracion_logging.py # LoggerCaptura
    └── reintentos.py            # Decorador @reintentar

tests/
└── pruebas_unitarias/
    ├── conftest.py              # Fixtures compartidos
    ├── test_parametros_config.py    # ConfiguracionApp + ConexionBasedatos
    ├── test_entidades_dominio.py    # Entidades de dominio
    ├── test_reintentos.py           # Decorador @reintentar
    ├── test_tuberia.py              # Orquestador Tuberia
    └── test_notificaciones.py       # ServicioNotificacion + plantilla
```

---

## Configuración

Crear un archivo `.env` en la raíz del proyecto con las siguientes variables:

```ini
# Base de datos SQL Server
DATABASE__IP=192.168.x.x
DATABASE__USUARIO=rpa_user
DATABASE__CONTRASENA=********
DATABASE__BASE_DATO=RPA_QA
DATABASE__ESQUEMA=mig_cuentas_transitorias

# Logs
LOGS__CARPETA_RAIZ=C:\Ruta\a\logs
LOGS__MENSAJE_INICIO="Proceso iniciado correctamente"
LOGS__MENSAJE_FINAL="Proceso terminado correctamente"

# Correo EWS (Exchange)
EWS__ID_CLIENTE=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EWS__ID_TENANT=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EWS__USUARIO=correo@dominio.com
EWS__SECRETO=********
EWS__SERVIDOR=outlook.office365.com
```

El archivo `.env` está incluido en `.gitignore` para evitar commits accidentales de credenciales.

---

## Agregar un nuevo parámetro de configuración

Los parámetros operativos del bot se almacenan en la tabla `parametros` de SQL Server.
El tipo de cada parámetro se declara **exclusivamente** en el modelo `ConfiguracionApp`
(`app/dominio/configuracion.py`). La base de datos solo guarda `nombre` y `valor` como texto.

> **Importante:** el nombre del campo en `ConfiguracionApp` debe coincidir **exactamente**
> (mismas mayúsculas/minúsculas) con el valor de la columna `nombre` en la tabla `parametros`.
> Pydantic no infiere ni normaliza nombres — si no coinciden, el campo se reporta como
> `Field required` aunque el parámetro exista en la base de datos.

Para agregar un nuevo parámetro solo hay que:

1. **Añadir el campo a `ConfiguracionApp`** en `app/dominio/configuracion.py`,
   usando el mismo nombre exacto que tendrá en la tabla:
   ```python
   class ConfiguracionApp(BaseModel):
       # ... campos existentes ...
       MiNuevoParametro: str  # o int, bool, list[str], etc.
   ```
   - `bool`: acepta `true/1/si/sí/yes` y `false/0/no`
   - `list[str]`: acepta valores separados por pipe `|`
   - El resto lo convierte pydantic automáticamente (`"42"` → `42`)

2. **Insertar la fila en la tabla `parametros`**, con el `nombre` idéntico al campo:
   ```sql
   INSERT INTO mig_cuentas_transitorias.parametros (nombre, valor, descripcion)
   VALUES ('MiNuevoParametro', 'valor_deseado', 'Descripción opcional');
   ```

3. **Acceder al nuevo campo** desde cualquier historia de usuario o servicio que
   tenga acceso a `ConfiguracionApp`:
   ```python
   config = obtener_base_datos_config()  # ConfiguracionApp
   print(config.MiNuevoParametro)
   ```

No se necesita modificar ninguna consulta SQL, ni tocar `parametros_config.py`.
El `model_validator` `_normalizar_valores_crudos` recorrerá automáticamente
todos los campos del modelo y aplicará las conversiones de tipo necesarias.

---

## Uso

```powershell
# Ejecutar el bot
uv run python -m app.main

# Ejecutar con modo debug en logging
$env:LOG_LEVEL="DEBUG"; uv run python -m app.main
```

El bot ejecuta secuencialmente las historias de usuario registradas en `main.py`,
notificando por correo el inicio, cada error y la finalización del proceso.

### Ejecutar una historia de usuario de forma unitaria

Para ejecutar una historia de usuario individual durante las pruebas locales,
agrega temporalmente el siguiente bloque al archivo de la historia:

```python
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion(
        [ConsolidarReporteBase.codigo_hu], id_ticket=16
    )
    ConsolidarReporteBase(contexto_app).ejecutar()
```

---

## Pruebas

```powershell
# Ejecutar todas las pruebas (63 tests)
uv run pytest

# Con detalle
uv run pytest tests -v

# Filtrar por nombre
uv run pytest -k "test_int"

# Ver cobertura (requiere pytest-cov)
uv run pytest --cov=app
```

---

## Arquitectura Hexagonal

### Principios aplicados

| Principio                     | Cómo se aplica                                                                                             |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| **Dominio puro**              | `app/dominio/` no importa nada de infraestructura ni librerías externas (solo stdlib y puertos)            |
| **Puertos (interfaces)**      | ABCs en `app/dominio/puertos/` definen contratos (`PuertoBaseDatos`, `RemitenteCorreo`, `HistoriaUsuario`) |
| **Adaptadores**               | `app/infraestructura/` implementa los puertos (`ServidorSQL`, `RemitenteCorreoEWS`)                        |
| **Inversión de dependencias** | `arranque.py` construye el grafo e inyecta adaptadores en los casos de uso                                 |
| **Cursor genérico**           | `CursorBaseDatos` (Protocol) abstrae el cursor de pyodbc; el dominio nunca conoce el driver concreto        |

### Flujo de ejecución

```
main.py
  └─ arranque()          → construye Configuracion, ServidorSQL, RemitenteCorreoEWS, etc.
       └─ ContextoApp    → dataclass con todas las dependencias
  └─ Tuberia.ejecutar()  → itera las HistoriasUsuario:
       ├─ notifica inicio
       ├─ ConfiguracionEntorno.ejecutar() → crea carpetas
       ├─ ... (futuras historias)
       └─ notifica fin o error
```

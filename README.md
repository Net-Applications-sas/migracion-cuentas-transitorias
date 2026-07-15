# migracion-rpa-cuentas-transitorias

**Bot RPA** que automatiza SAP GUI para migrar cuentas transitorias (locale CO/ES).

Construido con **Python 3.11** y **Arquitectura Hexagonal** (Puertos y Adaptadores)
para garantizar mantenibilidad, testabilidad y bajo acoplamiento entre la lógica
de negocio y los detalles técnicos (SAP, base de datos, correo electrónico).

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

## Requisitos previos

1. **Python** >= 3.11 instalado.
2. **uv** — gestor de paquetes. Instalar con:
   ```powershell
   pip install uv
   ```
   o seguir [guía oficial](https://docs.astral.sh/uv/).
3. **ODBC Driver 17 for SQL Server** instalado.
4. Archivo **`.env`** en la raíz del proyecto (ver sección Configuración).

---

## Instalación

```powershell
# Clonar el repositorio
git clone <url-del-repo>
cd migracion-rpa-cuentas-transitorias

# Sincronizar dependencias
uv sync

# Verificar instalación
uv run pytest tests --quiet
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

Para agregar un nuevo parámetro solo hay que:

1. **Añadir el campo a `ConfiguracionApp`** en `app/dominio/configuracion.py`:
   ```python
   class ConfiguracionApp(BaseModel):
       # ... campos existentes ...
       MI_NUEVO_PARAMETRO: str  # o int, bool, list[str], etc.
   ```
   - `bool`: acepta `true/1/si/sí/yes` y `false/0/no`
   - `list[str]`: acepta valores separados por pipe `|`
   - El resto lo convierte pydantic automáticamente (`"42"` → `42`)

2. **Insertar la fila en la tabla `parametros`**:
   ```sql
   INSERT INTO mig_cuentas_transitorias.parametros (nombre, valor, descripcion)
   VALUES ('MI_NUEVO_PARAMETRO', 'valor_deseado', 'Descripción opcional');
   ```

3. **Acceder al nuevo campo** desde cualquier historia de usuario o servicio que
   tenga acceso a `ConfiguracionApp`:
   ```python
   config = obtener_base_datos_config()  # ConfiguracionApp
   print(config.MI_NUEVO_PARAMETRO)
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

### Distribución de pruebas

| Categoría                          | Archivo                     | Tests  |
| ---------------------------------- | --------------------------- | ------ |
| ConfiguracionApp + ConexionBasedatos | `test_parametros_config.py` | 27     |
| Entidades de dominio               | `test_entidades_dominio.py` | 11     |
| Decorador @reintentar              | `test_reintentos.py`        | 7      |
| Orquestador Tuberia                | `test_tuberia.py`           | 7      |
| Notificaciones                     | `test_notificaciones.py`    | 11     |
| **Total**                          |                             | **63** |

---

## Linter y Formateo

```powershell
# Verificar lint
ruff check .

# Auto-corregir lint
ruff check . --fix

# Formatear código
ruff format .
```

---

## Arquitectura Hexagonal

### Principios aplicados

| Principio                     | Cómo se aplica                                                                                             |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Dominio puro**              | `app/dominio/` no importa nada de infraestructura ni librerías externas (solo stdlib y puertos)            |
| **Puertos (interfaces)**      | ABCs en `app/dominio/puertos/` definen contratos (`PuertoBaseDatos`, `RemitenteCorreo`, `HistoriaUsuario`) |
| **Adaptadores**               | `app/infraestructura/` implementa los puertos (`ServidorSQL`, `RemitenteCorreoEWS`)                        |
| **Inversión de dependencias** | `arranque.py` construye el grafo e inyecta adaptadores en los casos de uso                                 |
| **Cursor genérico**           | `CursorBaseDatos` (Protocol) abstrae el cursor de pyodbc; el dominio nunca conoce el driver concreto       |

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

---

## Estado del proyecto

- ✅ Arquitectura hexagonal implementada
- ✅ Puertos y adaptadores para BD y correo
- ✅ Sistema de logging con captura de pantalla
- ✅ Tubería de User Stories
- ✅ 63 pruebas unitarias
- ✅ Plantilla HTML para notificaciones
- ⏳ **Pendiente**: Adaptador SAP GUI (función principal del bot)
- ⏳ **Pendiente**: Consultas SQL parametrizadas
- ⏳ **Pendiente**: Separar responsabilidades en `ConexionBasedatos`

---

## Autor

**Andres Felipe Silva ([AND3SIL4](https://GITHUB.COM/AND3SIL4)) Responsable Automatización RPA** — Colsubsidio

Proyecto mantenido por el equipo de automatización de procesos RPA.
Para soporte o consultas técnicas, contactar al líder del equipo.

---

## Licencia

Uso interno — Colsubsidio. Todos los derechos reservados.

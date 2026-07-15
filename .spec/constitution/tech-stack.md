# Tech Stack

Este documento describe el stack tecnológico oficial del proyecto y las convenciones asociadas.

---

# Lenguaje

## Python

- Versión oficial: **Python 3.11**
- Todo el código nuevo debe ser compatible con Python 3.11.
- Aprovechar las características modernas del lenguaje (type hints, dataclasses, pathlib, etc.).

---

# Arquitectura

El proyecto utiliza **Arquitectura Hexagonal (Ports & Adapters)**.

## Capas

### Domain

Ubicación

```
app/domain/
```

Responsabilidades

- Entidades
- Value Objects
- Interfaces (Ports)
- Validadores
- Reglas de negocio

Restricciones

- No realizar I/O.
- No importar adaptadores.
- No depender de librerías externas de infraestructura.

---

### Application

Ubicación

```
app/application/
```

Responsabilidades

- Casos de uso
- Orquestación
- Coordinación entre puertos

Restricciones

- No acceder directamente a SQL Server.
- No conocer detalles de SAP.
- No implementar lógica de infraestructura.

---

### Adapters

Ubicación

```
app/adapters/
```

Responsabilidades

Implementar los puertos definidos por el dominio.

Incluye:

- SQL Server
- SAP GUI
- Email
- Otros sistemas externos

---

### Shared Libraries

Ubicación

```
app/lib/
```

Responsabilidades

Componentes reutilizables como:

- Logging
- Excepciones
- Retry
- Utilidades comunes

---

# Gestión de dependencias

El proyecto utiliza **uv** como gestor de paquetes. No utilizar pip para instalar nuevas dependencias. Agregar dependencias de producción

```bash
uv add <package>
```

Agregar dependencias de desarrollo

```bash
uv add --dev <package>
```

---

# Base de datos

Motor

- Microsoft SQL Server

Conectividad

- pyodbc
- ODBC Driver 17

Esquema

```
mig_cuentas_transitorias
```

Tabla principal de configuración

```
parametros
```

Columnas

- nombre
- valor

Toda interacción con la base de datos debe realizarse mediante un Repository. Nunca ejecutar consultas SQL desde los Use Cases.

---

# Configuración

La configuración se administra mediante:

- pydantic-settings
- archivo `.env`

Las variables utilizan doble guion bajo como separador.

Ejemplos

```
DATABASE__IP
DATABASE__PORT
DATABASE__DATABASE

LOGS__ROOT_FOLDER
```

No acceder directamente a variables de entorno desde el Dominio.

---

# Logging

El proyecto utiliza un sistema de logging personalizado.

Características

- Rotación diaria.
- Creación automática del archivo.
- Captura automática de pantalla al registrar errores.
- Formato consistente en todos los módulos.

Nombre del log

```
LOG_<COMPUTERNAME>_<USERNAME>_YYYYMMDD.log
```

Nunca utilizar

```python
print(...)
```

Siempre utilizar el logger del proyecto.

---

# SAP GUI

La integración con SAP utiliza

- pywin32
- COM Automation

Adaptador principal

```
SapGuiAdapter
```

Requisitos

- SAP GUI instalado.
- SAP GUI Scripting habilitado en cliente.
- SAP GUI Scripting habilitado en servidor.

El proyecto debe incluir un Fake SAP para pruebas.

```
app/adapters/sap/fake_sap.py
```

Siempre utilizar el Fake SAP para pruebas automatizadas cuando no sea necesario conectarse a un sistema SAP real.

---

# Email

El proyecto dispone de un adaptador para envío de correos.

Toda integración debe realizarse mediante un Gateway o Adapter.

Nunca enviar correos directamente desde un Use Case.

---

# Testing

Framework

- pytest

Comandos principales

Ejecutar todas las pruebas

```bash
make test
```

Pruebas unitarias

```bash
uv run pytest tests/unit/
```

No existe actualmente:

- conftest.py
- pytest.ini
- pyproject.toml con configuración específica de pytest

La detección de pruebas utiliza las convenciones estándar de pytest.

---

# Calidad de código

Lint

- Ruff

Formato

- Ruff Format

Configuración

- Estilo Black
- 88 columnas
- Comillas dobles

Comandos

```bash
ruff check .

ruff format . --check
```

---

# Ejecución

Ejecutar la aplicación

```bash
uv run python -m app.main
```

---

# Dependencias principales

| Tecnología        | Propósito               |
| ----------------- | ----------------------- |
| Python 3.11       | Lenguaje principal      |
| uv                | Gestión de dependencias |
| pyodbc            | Acceso a SQL Server     |
| pydantic-settings | Configuración           |
| pywin32           | Automatización SAP GUI  |
| pyautogui         | Capturas automáticas    |
| pytest            | Testing                 |
| Ruff              | Lint y formateo         |

---

# Decisiones arquitectónicas

Se consideran decisiones oficiales del proyecto:

- Arquitectura Hexagonal.
- Separación mediante Ports & Adapters.
- SQL Server como almacenamiento de configuración.
- Configuración mediante pydantic-settings.
- uv como gestor de paquetes.
- Ruff como herramienta oficial de linting y formateo.
- Logging centralizado mediante la librería del proyecto.
- Automatización SAP mediante COM y pywin32.

Estas decisiones no deben modificarse sin una justificación arquitectónica.

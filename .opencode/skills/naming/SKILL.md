# Naming

Esta skill define las convenciones oficiales para nombrar elementos del proyecto.

El objetivo es que cualquier desarrollador pueda comprender el propósito de un nombre de archivo, una clase, función o variable únicamente leyendo su nombre.

---

# Principios

- Los nombres deben expresar intención.
- Preferir nombres descriptivos sobre nombres cortos.
- Evitar abreviaturas, salvo aquellas ampliamente aceptadas (DTO, API, SQL, UUID, URL, JSON, CSV, etc.).
- Utilizar un único idioma en todo el proyecto.
- El proyecto utiliza **español** para todo el código fuente.

---

# Clases

Todas las clases utilizan PascalCase.

Correcto:

- ClienteRepositorio
- GenerarReporteCasoUso
- ProcesarResultado

Incorrecto:

- clienteRepositorio
- cliente_repositorio

---

# Interfaces / Protocols

Las interfaces representan una capacidad, no una implementación. No utilizar prefijos como I.

Correcto:

- ConfiguracionRepositorio
- EmailGateway
- Logger
- FileStorage

Incorrecto:

- IConfigurationRepository
- IEmailGateway
- ILogger

---

# Implementaciones

Las implementaciones deben indicar claramente la tecnología utilizada.

Ejemplos:

- SqlServerConfigurationRepository
- PyodbcDatabaseConnection
- EwsEmailGateway
- LocalFileStorage
- AzureBlobStorage

---

# User Stories

Todos los casos de uso o historias de usuario terminan con `CasoUso`

Ejemplos:

- GenerarDocumentoCasoUso
- EnviarEmailCasoUso
- CargarConfiguracionCasoUso
- ProcesarPagoCasoUso

---

# Funciones

Todas las funciones dentro de la capa de `application` terminan con `Funcion`

Ejemplos:

- GenerarRegistrosFuncion
- EnviarNotificacionFuncion
- CargarDatosFuncion

---

# Puerto

Los puertos o repositorios representan acceso al dominio. Siempre terminan en `Repositorio`

Ejemplos:

- ClienteRepositorio
- FacturaRepositorio
- ConfiguracionRepositorio

---

# Gateways

Toda integración con servicios o adaptadores externos termina en `Gateway`

Ejemplos:

- EmailGateway
- SapGateway
- OracleGateway
- ExchangeGateway

---

# Builders

Los objetos que construyen estructuras complejas terminan en `Builder`

Ejemplos:

- ConsultaBuilder
- ReporteBuilder
- PagoBuilder

---

# Entidades

Las entidades utilizan únicamente el nombre del concepto del dominio.

Correcto:

- Cliente
- Factura
- Orden

Incorrecto:

- ClienteEntidad
- FacturaEntidad

---

# Enumeraciones

Terminan con `Enum`

Ejemplos:

- EstadoProcesadoEnum
- AmbienteEnum
- NivelLogEnum

---

# Excepciones

Siempre terminan en `Error` o `Exception` según la jerarquía utilizada.

Ejemplos:

- ConfigurationError
- DatabaseConnectionError
- EmailException

---

# Variables

Utilizar snake_case.

Correcto:

- customer_name
- output_folder
- process_status

Incorrecto:

- CustomerName
- customerName
- cust_name

---

# Variables booleanas

Comenzar con `es`, `tiene`, `puede`, `debe`

Ejemplos:

- es_valido
- tiene_registros

---

# Constantes

Utilizar MAYÚSCULAS con guiones bajos.

Ejemplos:

- DEFAULT_TIMEOUT
- MAX_RETRIES

---

# Archivos

Utilizar snake_case y siempre un nombre claro sobre lo que pretende hacer el código dentro del archivo.

Ejemplos:

- configuracion_repositorio.py
- generar_reporte_caso_uso.py

---

# Consistencia

Un mismo concepto debe tener siempre el mismo nombre en todo el proyecto. Si se utiliza `Configuracion` no utilizar posteriormente `Settings`, `Config`, `Cfg` para representar exactamente el mismo concepto.

La consistencia tiene prioridad sobre la preferencia personal.

---

# Regla de oro

Si es necesario leer la implementación para entender qué hace una clase o función, probablemente su nombre no es suficientemente descriptivo.

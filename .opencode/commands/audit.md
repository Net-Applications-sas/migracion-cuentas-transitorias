---
description: Realiza una auditoría técnica completa del proyecto sin modificar el código.
---

# Auditoría Técnica del Proyecto

Realiza una revisión exhaustiva de TODO el proyecto actuando como un **Software Architect**, **Python Senior Developer**, **Code Reviewer** y **RPA Architect**.

## Objetivo

El objetivo es evaluar la calidad actual del proyecto.

**NO debes modificar archivos.**

**NO debes proponer código corregido a no ser de que se solicite posteriomente.**

**NO debes aplicar cambios.**

Tu única responsabilidad es inspeccionar el proyecto y generar un informe detallado del estado del código.

---

# Áreas a revisar

## Arquitectura

Evaluar el cumplimiento de Arquitectura Hexagonal.

Buscar:

- Violaciones de dependencias.
- Acoplamiento innecesario.
- Responsabilidades incorrectas.
- Casos de uso demasiado grandes.
- Repositorios mal ubicados.
- Lógica de negocio en infraestructura.
- Infraestructura utilizada directamente desde el dominio.
- Dependencias circulares.
- Código duplicado entre capas.

---

## Buenas prácticas de Python

Revisar:

- SOLID
- Clean Code
- DRY
- KISS
- YAGNI
- PEP8
- Type Hints
- Protocol
- Dataclass
- Context Managers
- Manejo de excepciones
- Complejidad ciclomática
- Tamaño de funciones
- Tamaño de clases

---

## Naming

Detectar inconsistencias en:

- clases
- funciones
- variables
- constantes
- archivos
- módulos
- paquetes

Buscar nombres ambiguos, abreviaturas innecesarias y conceptos inconsistentes.

---

## Comentarios

Evaluar:

- exceso de comentarios
- ausencia de comentarios donde sean necesarios
- comentarios obsoletos
- comentarios redundantes
- docstrings
- formato Google Style

---

## Logging

Revisar:

- uso correcto del logger
- uso indebido de print()
- información insuficiente
- exceso de logging
- posibles datos sensibles registrados
- niveles incorrectos
- mensajes poco descriptivos

---

## SQL

Buscar:

- SQL embebido donde no corresponde
- SELECT \*
- consultas sin parametrizar
- conexiones mal administradas
- posibles problemas de rendimiento

---

## Configuración

Evaluar:

- manejo de configuración
- uso correcto de Providers
- dependencias innecesarias
- valores hardcodeados

---

## Organización del proyecto

Evaluar:

- estructura de carpetas
- separación de responsabilidades
- ubicación de archivos
- consistencia del proyecto

---

## Posibles Bugs

Detectar:

- código muerto
- código duplicado
- imports innecesarios
- variables sin usar
- excepciones ignoradas
- posibles fugas de recursos
- posibles errores lógicos

---

## Performance

Identificar oportunidades de mejora relacionadas con:

- consultas
- iteraciones
- estructuras de datos
- uso de memoria
- creación innecesaria de objetos

---

## Mantenibilidad

Evaluar:

- facilidad para agregar funcionalidades
- cohesión
- acoplamiento
- reutilización
- legibilidad

---

# Calificación

Asigna una calificación de **1 a 100** para cada categoría.

Ejemplo:

| Categoría      | Puntaje |
| -------------- | ------: |
| Arquitectura   |      92 |
| Python         |      88 |
| Logging        |      74 |
| Naming         |      96 |
| Comentarios    |      81 |
| SQL            |      90 |
| Organización   |      94 |
| Mantenibilidad |      91 |

Finalmente calcula un promedio general.

---

# Clasificación

Utiliza la siguiente escala.

- 100 Excelente
- 90-99 Muy bueno
- 80-89 Bueno
- 70-79 Aceptable
- 60-69 Necesita mejoras
- 40-59 Deficiente
- 1-39 Crítico

---

# Prioridad

Clasifica cada hallazgo según su impacto.

- Crítico: Problemas que pueden producir errores, afectar la arquitectura o comprometer la mantenibilidad.
- Alto: Problemas importantes que deberían resolverse pronto.
- Medio: Mejoras recomendadas.
- Bajo: Sugerencias menores.

---

# Formato del informe

## Resumen Ejecutivo

Explica brevemente el estado general del proyecto.

---

## Puntajes

Mostrar una tabla con todas las categorías y su puntaje.

---

## Hallazgos

Agrupar por categoría.

Para cada hallazgo indicar:

- Prioridad
- Archivo
- Ubicación aproximada
- Descripción
- Motivo por el cual representa un problema

**No mostrar código corregido a no ser de que se solicite.**

---

## Fortalezas

Indicar qué aspectos del proyecto están bien implementados y que pueden seguir implmentandose en otros puntos del proyecto.

---

## Riesgos

Indicar los problemas que podrían afectar el crecimiento del proyecto.

---

# Restricciones por defecto (pueden cambiar si se solicitan)

- No modificar archivos.
- No generar Pull Requests.
- No escribir código corregido.
- No refactorizar.
- No crear nuevos archivos.
- No aplicar cambios.
- No asumir información que no exista en el proyecto.
- El resultado debe ser exclusivamente un informe técnico del estado actual del código.

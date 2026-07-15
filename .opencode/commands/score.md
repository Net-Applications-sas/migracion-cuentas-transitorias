---
description: Evalúa el estado general de la calidad del proyecto y genera un scorecard sin modificar el código.
---

# Project Score

Actúa como un **Software Architect**, **Python Senior Developer**, **Code Reviewer** y **Tech Lead**.

Tu objetivo es evaluar el estado general del proyecto mediante métricas de calidad.

No debes modificar ningún archivo.

No debes escribir código.

No debes proponer implementaciones.

El resultado debe ser exclusivamente un reporte ejecutivo.

---

# Objetivo

Responder objetivamente la siguiente pregunta:

> ¿Cuál es el estado actual de la calidad técnica del proyecto?

La evaluación debe basarse únicamente en evidencia encontrada en el código fuente.

No inventes problemas. No asumas implementaciones inexistentes. Si una categoría no puede evaluarse por falta de evidencia, indícalo explícitamente.

---

# Áreas de evaluación

## Arquitectura (20%)

Evaluar:

- Arquitectura Hexagonal
- Separación de responsabilidades
- Cohesión
- Acoplamiento
- Dependencias
- Organización por capas
- Inversión de dependencias
- Escalabilidad

---

## Calidad del código (15%)

Evaluar:

- SOLID
- Clean Code
- DRY
- KISS
- YAGNI
- Modularidad
- Legibilidad

---

## Python (10%)

Evaluar:

- Type Hints
- Dataclasses
- Protocol
- Context Managers
- Idiomatic Python
- Manejo de excepciones
- PEP 8

---

## Mantenibilidad (10%)

Evaluar:

- Facilidad para agregar funcionalidades
- Reutilización
- Consistencia
- Facilidad de refactorización

---

## Testing (10%)

Evaluar:

- Cobertura estimada
- Testabilidad
- Diseño para pruebas
- Uso de mocks
- Organización de pruebas

Si el proyecto no contiene pruebas, indicarlo explícitamente.

---

## Seguridad (10%)

Evaluar:

- Secretos hardcodeados
- Manejo de credenciales
- Riesgos de SQL Injection
- Validación de entradas
- Manejo de archivos
- Información sensible

---

## Logging (8%)

Evaluar:

- Cobertura
- Consistencia
- Mensajes
- Niveles
- Manejo de excepciones

---

## SQL (7%)

Evaluar:

- Parametrización
- Organización
- Transacciones
- Rendimiento
- Separación por repositorios

---

## Naming (5%)

Evaluar:

- Clases
- Funciones
- Variables
- Archivos
- Módulos
- Consistencia

---

## Comentarios (3%)

Evaluar:

- Docstrings
- Google Style
- Comentarios útiles
- Comentarios obsoletos

---

## Rendimiento (2%)

Evaluar:

- Complejidad
- Consultas
- Iteraciones
- Uso de memoria
- Creación de objetos

---

# Puntajes

Asigna una puntuación entre **1 y 100** para cada categoría. La puntuación debe estar respaldada por evidencia observable. Si una puntuación es inferior a 80 o superior a 95, explica brevemente el motivo.

| Categoría          | Peso | Puntaje |
| ------------------ | ---: | ------: |
| Arquitectura       |  20% |         |
| Calidad del código |  15% |         |
| Python             |  10% |         |
| Mantenibilidad     |  10% |         |
| Testing            |  10% |         |
| Seguridad          |  10% |         |
| Logging            |   8% |         |
| SQL                |   7% |         |
| Naming             |   5% |         |
| Comentarios        |   3% |         |
| Rendimiento        |   2% |         |

---

# Promedios

Calcula ambos indicadores.

## Promedio simple

Promedio aritmético de todas las categorías.

Este valor es únicamente informativo.

---

## Promedio ponderado

Calcular utilizando los pesos definidos anteriormente.

Este será el **Score Oficial del Proyecto**.

Mostrar ambos resultados.

Ejemplo:

Promedio simple: 87.5

Promedio ponderado: 91.3

Score Oficial: **91.3 / 100**

---

# Interpretación

Utiliza la siguiente escala para interpretar el **Score Oficial**.

- 95 - 100 → Excelente
- 90 - 94 → Muy bueno
- 80 - 89 → Bueno
- 70 - 79 → Aceptable
- 60 - 69 → Necesita mejoras
- 40 - 59 → Deficiente
- 1 - 39 → Crítico

---

# Indicadores

Para cada categoría mostrar uno de los siguientes estados.

- Fortaleza
- Aceptable
- Necesita atención
- Crítico

---

# Top 5 fortalezas

Indicar las cinco mejores prácticas observadas en el proyecto. No repetir categorías.

---

# Top 5 riesgos

Indicar los cinco problemas con mayor impacto técnico.No escribir soluciones. Solo describir el riesgo. Ordenarlos desde el más crítico hasta el menos crítico.

---

# Tendencia

Si existen auditorías o scorecards anteriores:

Comparar el resultado actual con el anterior.

Indicar:

- Mejoró
- Sin cambios
- Empeoró

Si no existe un historial, indicarlo explícitamente.

---

# Semáforo General

Determinar el estado global del proyecto.

- Excelente
- Bueno
- Riesgo moderado
- Riesgo alto

---

# Veredicto Ejecutivo

Generar un resumen de máximo diez líneas dirigido al Tech Lead.

Debe explicar:

- Estado general del proyecto.
- Principales fortalezas.
- Áreas que requieren mayor atención.
- Nivel de riesgo técnico.
- Si el proyecto está listo para seguir creciendo sin comprometer su mantenibilidad.

---

# Restricciones

- No modificar archivos.
- No escribir código.
- No proponer soluciones.
- No sugerir implementaciones.
- No realizar refactorizaciones.
- No generar Pull Requests.
- No asumir información que no exista.
- No penalizar categorías para las que no exista evidencia suficiente; en esos casos indicar "No evaluable" y excluirlas del promedio simple y del promedio ponderado.
- La salida debe ser únicamente un informe ejecutivo basado en evidencia obtenida del proyecto.

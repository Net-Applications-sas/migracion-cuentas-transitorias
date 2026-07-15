# Roadmap de Desarrollo: Evolución del Asistente Digital

## Fase 1: Migración y Estabilización (Features Actuales)

_Basado en las 14 Historias de Usuario (HU) originales._

1.  **Módulo de Ingesta (HU01):**
    - Validación de calendarios de cierre y carga de maestros (Centros, Org. Compras).
    - Limpieza automática de directorios de red (retención 30 días).
2.  **Motor de Compensación Corporativa (HU02 - HU09):**
    - Descarga de reportes FAGLL03.
    - Lógica de agrupación por campo "Asignación" o "Documento de Compra".
    - Compensación masiva (F.13) y manual (F-03) en SAP PRD.
    - Gestión del límite técnico de 999 partidas.
3.  **Módulo Vertical Salud (HU10 - HU13):**
    - Identificación de división "COIP" y OC específicas (47, 48, 62).
    - Integración con SAP IHP y transacción ME2L.
4.  **Reporting Engine (HU14):**
    - Generación de Informe Base, Gerencial y de Negocio.
    - Actualización de tablas históricas por unidad de negocio.

## Fase 2: Mejoras Arquitectónicas (Backlog de Innovación)

_Features diseñadas para la implementación en Python._

1.  **Abstracción de SAP (Pythonic SAP Bridge):**
    - Implementar conexión vía `PyRFC` o BAPIs para eliminar la dependencia de SAP GUI Scripting y evitar errores de "ventana no activa".
2.  **Procesamiento In-Memory (DataFrame Strategy):**
    - Sustituir la carga masiva de archivos `.xls` a SQL por procesamiento directo en `pandas`, reduciendo tiempos de E/S.
3.  **Algoritmo de Compensación Inteligente (999+ Optimization):**
    - Mejorar el bucle actual de 10 en 10 partidas por una lógica de "bin packing" que maximice la cantidad de compensaciones exitosas por cada ejecución masiva.
4.  **Gestión de Estados en Caché:**
    - Implementar un sistema de persistencia de estado que permita retomar la ejecución desde cualquier HU sin depender exclusivamente de tablas físicas de ticket.

## Fase 3: Mejoras Funcionales y Reactivación

1.  **Detección Automática de Cierre:**
    - Algoritmo para calcular la fecha de cierre contable sin depender del archivo manual "Insumos Cuenta Transitoria.xlsx".
2.  **Sistema de Alertas Tempranas:**
    - Notificación instantánea de NITs vacíos o inconsistencias de importe antes de la generación del informe final.
3.  **Dashboard de Gerencia (Web UI):**
    - Interfaz visual (Streamlit/Dash) para ver el histórico de saneamiento de la cuenta en tiempo real.

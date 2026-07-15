# Misión del Proyecto: Asistente Digital de Cuenta Transitoria (Python Edition)

## 1. El Propósito (¿Para qué?)

El objetivo fundamental es realizar la **conciliación técnica y contable de la Cuenta Transitoria (2380040100)**. Actuamos como el mecanismo de control que asegura que lo facturado por los proveedores coincida exactamente con las órdenes de compra generadas por la caja.

Nuestra misión es mitigar riesgos financieros críticos:

- **Saneamiento Contable:** Eliminar distorsiones del efectivo que han llegado a los $67.037 millones.
- **Cumplimiento Tributario:** Evitar moras en pagos de impuestos (RETE IVA/FUENTE) y sanciones del 10% sobre el valor de las OC
- **Eficiencia Operativa:** Automatizar 14 Historias de Usuario que actualmente consumen tiempo crítico de la operación diaria (12:00 AM a 5:00 AM).

## 2. El Producto (¿Qué construimos?)

Construimos un motor RPA de conciliación de alto desempeño basado en **Python**, que reemplaza la fragilidad, errores humanos, tiempo de demora de la interfaz visual, etc. Por un procesamiento de datos robusto.

Este asistente:

1. **Orquesta** el flujo de datos entre SAP (PRD/IHP) y SQL Server.
2. **Ejecuta** reglas de negocio complejas incluyendo cruzes de archivos para compensar partidas abiertas de forma masiva y detallada.
3. **Informa** proactivamente a la gerencia, áreas de negocio y personal interesado sobre el estado real de la deuda con proveedores, además de otras notificaciones durante su ejecucion.

## 3. Visión Técnica Modernizada

Esta versión busca:

- **Desacoplamiento:** Separar la lógica de negocio del acceso a los datos (SAP).
- **Integridad:** Asegurar que cada compensación sume exactamente CERO antes de tocar el libro contable.
- **Resiliencia:** Manejar excepciones técnicas (como ventanas inactivas de SAP) mediante reintentos inteligentes en puntos estrategícos y logs detallados.
- **Contexto Actual**: Actualmente no se ejecutan las 14 hitorias de usuario destinadas inicialmente, solo se ejecutan en promedio 4 es decir aprox 28% de lo necesario. Todo el sistema esta construido en Automation Anywhere, el objetivo es migrarlo enteramente a Python.

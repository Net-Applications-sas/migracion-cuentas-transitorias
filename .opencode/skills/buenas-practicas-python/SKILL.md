# Buenas prácticas de Python

## Tipado

Todo código nuevo debe utilizar type hints.

Evitar Any siempre que sea posible, se puede usar dataclass cuando sea necesario
también cuando sea necesario se puede usar BaseModel de `pydantic` para realizar
validaciones adicionales.

Para definir los puerto se debe usar las clases abstractas.

## Imports

Orden debe seguir el estandard dictado por ruff

1. Librerías estándar
2. Librerías externas
3. Proyecto

## Funciones

- Una única responsabilidad.
- Máximo 40 líneas recomendadas.
- Máximo dos niveles de indentación.

## Clases

Las clases deben representar conceptos del dominio.

Evitar clases utilitarias gigantes.

## Excepciones

Nunca utilizar

except:

Siempre

except Exception as exc:

Registrar el error.

Relanzar cuando corresponda.

## Colecciones

Preferir

dict
set
tuple

antes que estructuras personalizadas innecesarias.

## pathlib

Usar Path.

No usar os.path salvo necesidad específica.

## Context Manager

Todo recurso debe abrirse mediante

with

si es posible.

## Enumeraciones

Usar Enum para constantes de negocio.

## Constantes

Toda constante reutilizable debe declararse una única vez.

## Nombres

- Variables: `snake_case`
- Clases: `PascalCase`
- Constantes: `UPPER_CASE`

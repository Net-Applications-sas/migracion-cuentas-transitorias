# Comentarios

El código debe ser autoexplicativo.

Los comentarios complementan el código.

Nunca explican código obvio.

Incorrecto

```txt
i += 1 # Incrementa i
```

Correcto

```txt
# El contador representa la cantidad de registros procesados correctamente.
```

## Docstrings

Todas las funciones públicas deben tener docstrings.

Formato Google.

Ejemplo

def process(...):
"""
Procesa los registros obtenidos desde SQL Server.

    Args:
        ...

    Returns:
        ...

    Raises:
        ...
    """

## Explicar

- decisiones
- reglas de negocio
- algoritmos
- limitaciones
- motivos

No explicar sintaxis.

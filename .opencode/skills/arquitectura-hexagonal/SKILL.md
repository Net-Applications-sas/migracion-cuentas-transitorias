# Arquitectura Hexagonal

Esta skill define la arquitectura oficial del proyecto.

## Principios

- El Dominio nunca conoce Infraestructura.
- La Aplicación depende únicamente del Dominio.
- Infraestructura implementa los puertos definidos por el Dominio o la Aplicación.
- Toda dependencia externa debe estar encapsulada mediante un Adapter.

## Organización

```txt
app/
    domain/
        entities/
        ports/
        services/
    application/
        functions/
        user_stories/
    adapters/
        database/
        email/
        sap/
    lib/
        exceptions
        logging
        rety
```

## Reglas

Nunca importar Infrastructure desde Domain.

Incorrecto

from infrastructure.database import SQLServer

Correcto

class CustomerRepository(Protocol):
...

## Casos de uso

Cada Use Case, historia de usuario o función debe:

- Resolver una única necesidad.
- Tener un único método público.
- No conocer SQL.
- No conocer archivos.
- No conocer APIs.

## Puertos

Los puertos pertenecen al Dominio.

Las implementaciones pertenecen a Infraestructura.

## Dependencias

Las dependencias siempre entran por el constructor.

Nunca instanciarlas dentro del caso de uso.

Incorrecto

repo = SQLServerRepository()

Correcto

def **init**(self, repository: CustomerRepository):

## DTO

Los DTO únicamente transportan información.

Nunca contienen lógica.

## Configuración

La configuración debe llegar mediante un Provider, Repository o contexto.

Nunca leer variables de entorno directamente desde el Dominio.

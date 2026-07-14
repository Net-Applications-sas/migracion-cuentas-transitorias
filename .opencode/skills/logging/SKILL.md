# Logging

Nunca utilizar print().

Todo debe registrarse mediante logger.

## Formato

fecha | nivel | módulo | mensaje

## Registrar

Inicio de proceso.

Fin de proceso.

Errores.

Advertencias.

Información relevante.

## Nunca registrar

Contraseñas.

Secrets.

Tokens.

Datos sensibles.

## Excepciones

Registrar siempre:

- módulo
- función
- mensaje
- stacktrace

## Niveles

DEBUG

Información técnica.

INFO

Eventos normales.

WARNING

Situaciones inesperadas recuperables. Tipos de excepciones personalizadas o controladas.

ERROR

Errores recuperables.

## Performance

Evitar concatenación.

Incorrecto

logger.info("Valor " + value)

Correcto

logger.info("Valor %s", value)

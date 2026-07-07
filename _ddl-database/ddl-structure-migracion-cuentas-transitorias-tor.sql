-- Configuracion y estructura de schema
CREATE SCHEMA mig_cuentas_transitorias;
DROP SCHEMA mig_cuentas_transitorias;

-- Configuracion y estructura de tablas 
CREATE TABLE RPA_QA.mig_cuentas_transitorias.parametros (
	nombre nvarchar(100) COLLATE SQL_Latin1_General_CP1_CI_AS NOT NULL,
	valor nvarchar(MAX) COLLATE SQL_Latin1_General_CP1_CI_AS NOT NULL,
	descripcion nvarchar(500) COLLATE SQL_Latin1_General_CP1_CI_AS NULL
);


SELECT nombre, valor
FROM mig_cuentas_transitorias.parametros ;
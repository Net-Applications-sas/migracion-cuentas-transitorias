-- Configuracion y estructura de schema
CREATE SCHEMA mig_cuentas_transitorias;
DROP SCHEMA mig_cuentas_transitorias;
DROP SCHEMA migracion_cuentas_transitorias;
DROP TABLE mig_cuentas_transitorias.parametros;


-- Configuracion y estructura de tablas 
CREATE TABLE RPA_QA.mig_cuentas_transitorias.parametros (
	nombre NVARCHAR(100) NOT NULL,
	valor NVARCHAR(4000) NOT NULL,
	tipo_dato NVARCHAR(100) NOT NULL DEFAULT 'STRING',
	descripcion NVARCHAR(500) NULL,
	-- Agregar los constraints a la tabla de parametros
	CONSTRAINT pk_parametros PRIMARY KEY (nombre),
	CONSTRAINT chk_tipo_dato CHECK (
		tipo_dato IN('STRING', 'INT', 'BOOLEAN', 'LIST')
	)
);

CREATE TABLE RPA_QA.mig_cuentas_transitorias.correos(
    correo   NVARCHAR(254) NOT NULL,
    negocio NVARCHAR(50) NOT NULL,
    nombre   NVARCHAR(100) NOT NULL,
    -- Agregar los contraints tabla correos
    CONSTRAINT pk_correos PRIMARY KEY CLUSTERED (correo),
    CONSTRAINT UQ_Correos_Negocio_DIV_Correo 
    	UNIQUE (correo, nombre)
);


-- Aplicar las sentencias de selecting en la base de datos
SELECT nombre, valor
FROM mig_cuentas_transitorias.parametros ;
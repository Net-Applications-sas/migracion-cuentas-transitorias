-- CREACIÓN Y CONFIGURACIÓN DE ESQUEMA Y TABLAS BASE
CREATE SCHEMA mig_cuentas_transitorias;
DROP SCHEMA mig_cuentas_transitorias;
DROP SCHEMA migracion_cuentas_transitorias;
DROP TABLE mig_cuentas_transitorias.parametros;


-- CREACIÓN Y CONFIGURACIÓN DE ESTRUCTURA DE TABLAS
-- Creación de tabla parametros de configuración
CREATE TABLE RPA_QA.mig_cuentas_transitorias.parametros (
	nombre 					NVARCHAR(100) NOT NULL,
	valor 					NVARCHAR(4000) NOT NULL,
	descripcion 			NVARCHAR(500) NULL,
	-- Agregar los constraints a la tabla de parametros
	CONSTRAINT pk_parametros PRIMARY KEY (nombre),
	CONSTRAINT chk_tipo_dato CHECK (
		tipo_dato IN('STRING', 'INT', 'BOOLEAN', 'LIST')
	)
);

-- Tabla para indicar los correos para realizar notificaciones
CREATE TABLE RPA_QA.mig_cuentas_transitorias.correos(
    correo					NVARCHAR(254) NOT NULL,
    negocio 				NVARCHAR(50) NOT NULL,
    nombre   				NVARCHAR(100) NOT NULL,
    tipo_notificacion 		VARCHAR(2) NOT NULL DEFAULT 'TO'
    -- Agregar los contraints tabla correos
    CONSTRAINT pk_correos PRIMARY KEY CLUSTERED (correo),
    CONSTRAINT uq_correo UNIQUE (correo, nombre), -- Todos los correos deben ser unicos
    CONSTRAINT chk_tipo_notificacion CHECK (tipo_notificacion IN ('TO', 'CC'))
);

-- Tabla de control: obtiene y hace tracking del estado de la ejecución actual para cada HU
CREATE TABLE RPA_QA.mig_cuentas_transitorias.control_hu (
    codigo_hu 				VARCHAR(50)PRIMARY KEY,
    fecha_creacion 			DATETIME NOT NULL DEFAULT GETDATE(),
    fecha_modificacion 		DATETIME NULL, -- Se actualiza automaticamente con un trigger
    estado_actual 			INT NOT NULL DEFAULT 0, -- Representa la ejecución actual (1=completado, 0=pendiente/error)
    estado_ejecucion		INT NOT NULL DEFAULT 1, -- Necesario para validar si hay que ejecutar (1=activo, 0=inactivo)
    reintentos 				INT NULL,
    observaciones 			VARCHAR(500) NULL,
    -- Agregar constraints
    CONSTRAINT chk_estado_actual CHECK (estado_actual IN (1, 0)),
    CONSTRAINT chk_estado_ejecucion CHECK (estado_ejecucion IN (1, 0))
);

-- 2) Business table: the actual report/ticket data being processed
--- TODO: pendiente validar componente de uso de esta tabla
CREATE TABLE RPA_QA.mig_cuentas_transitorias.ticket_insumo (
	id_ticket 				INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
	codigo_hu 				VARCHAR(50)NOT NULL, -- Relacionada con la tabla de control de hu
	fecha_insercion 		DATETIME DEFAULT GETDATE(),
	fecha_modificacion 		DATETIME NULL, -- Se genera un trigger para actualizacion automatica
	fecha_fin 				DATETIME NULL,
	maquina 				VARCHAR(100) NOT NULL,
	estado 					INT NOT NULL,
	observaciones 			VARCHAR(100) NOT NULL,
	cantidad_reintentos 	INT DEFAULT 1,
	id_tabla            	VARCHAR(50) NULL,
    origen              	VARCHAR(50) NULL,
    numero_pedido        	VARCHAR(50) NULL,
    punto_venta          	VARCHAR(50) NULL,
    codigo              	VARCHAR(50) NULL,
    nombre_punto         	VARCHAR(100) NULL,
    tipo_movimiento      	VARCHAR(50) NULL,
    fecha               	DATETIME NULL,
    planilla            	VARCHAR(50) NULL,
    cliente             	VARCHAR(100) NULL,
    saldo_anterior 			DECIMAL(18,2) NULL,
    valor_total		        DECIMAL(18,2) NULL,
    total_ingresos       	DECIMAL(18,2) NULL,
    saldo_final          	DECIMAL(18,2) NULL,
    estado_movimiento	    VARCHAR(50) NULL,   -- renombrado desde Estado1
    detalles_movimiento 	VARCHAR(500) NULL, -- renombrado desde Observacion
    fecha_coleccion    		DATETIME NULL,
    ciudad              	VARCHAR(100) NULL,
	
	-- Adición de constraints
	CONSTRAINT fk_codigo_hu FOREIGN KEY(codigo_hu)
		REFERENCES RPA_QA.mig_cuentas_transitorias.control_hu(codigo_hu)
);

-- CREACIÓN DE PROCEDIMIENTOS ALMACENADOS Y TRIGGERS
CREATE TRIGGER tr_actualizar_ticket_insumo
ON RPA_QA.mig_cuentas_transitorias.ticket_insumo
AFTER UPDATE
AS 
BEGIN
	SET NOCOUNT ON;
	
	UPDATE tabla
	SET fecha_modificacion = GETDATE()
	FROM RPA_QA.mig_cuentas_transitorias.ticket_insumo AS tabla
	INNER JOIN inserted AS i
		ON i.id_ticket = tabla.id_ticket
END

CREATE TRIGGER tr_actualizar_control_hu
ON RPA_QA.mig_cuentas_transitorias.control_hu
AFTER UPDATE
AS
BEGIN
	SET NOCOUNT ON;

	UPDATE tabla
	SET fecha_modificacion = GETDATE()
	FROM RPA_QA.mig_cuentas_transitorias.control_hu AS tabla
	INNER JOIN inserted AS i
		ON i.codigo_hu = tabla.codigo_hu
END;

-- Aplicar las sentencias de selecting en la base de datos
SELECT nombre, valor
FROM mig_cuentas_transitorias.parametros ;


EXEC sp_rename 'RPA_QA.mig_cuentas_transitorias.control_hu.cod_hu' , 'codigo_hu', 'COLUMN';
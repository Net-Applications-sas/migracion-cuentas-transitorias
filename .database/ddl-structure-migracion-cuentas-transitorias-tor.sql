/**************************************************************************************************
 Script      	: ddl-structure-migracion-cuenta-transitoria.sql
 Descripción 	: Configura la estructura inicial en las tablas necesarias en la db para el proceso
 				  de migración cuenta transitorial.

 Autor       	: Andrés Felipe Silva
 Fecha       	: 10/07/2026
 Versión     	: 2.0.0

 Base de datos 	: CuentaTransitoriaMig
 Requisito     	: NA 

 Historial de cambios
 --------------------------------------------------------------------------------------------------
 Versión | Fecha      | Autor       | Descripción
 --------|------------|-------------|-----------------------------------------------
 0.0.1   | 03/08/2026 | AND3SIL4	| Creación componentes basicos base de datos.
 2.0.0   | 29/12/2026 | RPA       | Inclusión de columnas tipo_reporte en ticket_insumo y control_hu y actualización del constraint chk_tipo_reporte.
**************************************************************************************************/
DECLARE @EsquemaDB VARCHAR;
SET @EsquemaDB = "RPA_QA.CuentaTransitoria"


-- CREACIÓN Y CONFIGURACIÓN DE ESQUEMA Y TABLAS BASE
CREATE SCHEMA CuentaTransitoriaMig;

-- CREACIÓN Y CONFIGURACIÓN DE ESTRUCTURA DE TABLAS
-- Creación de tabla parametros de configuración
CREATE TABLE RPA_QA.CuentaTransitoriaMig.parametros (
	nombre 					NVARCHAR(100) NOT NULL PRIMARY KEY,
	valor 					NVARCHAR(4000) NOT NULL,
	descripcion 			NVARCHAR(500) NULL,
);

-- Tabla para indicar los correos para realizar notificaciones
CREATE TABLE RPA_QA.CuentaTransitoriaMig.correos(
    correo					NVARCHAR(254) NOT NULL PRIMARY KEY,
    negocio 				NVARCHAR(50) NOT NULL,
    nombre   				NVARCHAR(100) NOT NULL,
    tipo_notificacion		NVARCHAR(2) NOT NULL DEFAULT 'TO'
    -- Agregar los contraints tabla correos
    CONSTRAINT chk_tipo_notificacion CHECK(tipo_notificacion IN ('CC', 'TO'))
);

-- Tabla negocio: ticket insumo; lleva el control de las ejecución y contexto
CREATE TABLE RPA_QA.CuentaTransitoriaMig.ticket_insumo (
	id_ticket 				INT IDENTITY(1, 1) NOT NULL PRIMARY KEY, -- Incrementa de 1 en 1
	fecha_creacion	 		DATETIME DEFAULT GETDATE(), -- Valor por defecto, no necesita inicialización manual
	fecha_modificacion 		DATETIME NULL, -- Se genera un trigger para actualizacion automatica
	estado 					BIT NOT NULL DEFAULT 0, -- 0=ticket abierto, 1=ticket cerrado
	maquina 				VARCHAR(100) NOT NULL, -- Unico parametro necesario para generar nuevo registro
	observaciones 			VARCHAR(100) NULL,
	fecha_reporte           DATETIME NULL,
	marca_programacion  	DATETIME NULL, -- Formato: yyyy-MM-dd HH:mm:ss
	tipo_reporte 			VARCHAR(20) NOT NULL DEFAULT 'BASE', -- Tipo de reporte: BASE, CIERRE o EXTEMPORANEO
);

-- Tabla de control: obtiene y hace tracking del estado de la ejecución actual para cada HU
CREATE TABLE RPA_QA.CuentaTransitoriaMig.control_hu (
    codigo_hu 				NVARCHAR(50), -- Siempre en mayúscula
    id_ticket 				INT NOT NULL,
    fecha_creacion 			DATETIME DEFAULT GETDATE(),
    fecha_modificacion 		DATETIME NULL, -- Se actualiza automaticamente con un trigger
    estado 					BIT NOT NULL DEFAULT 0, -- 0=No exitoso, 1=Exitoso
    contexto				NVARCHAR(MAX) NULL, -- Contexto varía según historia de usuario
    tipo_reporte 			VARCHAR(20) NULL, -- Tipo de reporte: BASE, CIERRE o EXTEMPORANEO
    
    -- Agregar constraints tabla control hu
    CONSTRAINT pk_codigo_hu_id_ticket PRIMARY KEY(codigo_hu, id_ticket),
    CONSTRAINT fk_idticket FOREIGN KEY(id_ticket) 
    	REFERENCES RPA_QA.CuentaTransitoriaMig.ticket_insumo(id_ticket)
    	ON DELETE CASCADE,
    CONSTRAINT chk_contexto_hu CHECK(contexto IS NULL OR ISJSON(contexto) = 1),
    CONSTRAINT chk_tipo_reporte_control_hu 
    	CHECK(tipo_reporte IS NULL OR tipo_reporte IN('BASE', 'CIERRE', 'EXTEMPORANEO'))
);


-- Tabla de calendario cierre para ejecución del bot
CREATE TABLE RPA_QA.CuentaTransitoriaMig.calendario_cierre (
    meses NVARCHAR(11) NOT NULL,
    fecha_limite_radicacion DATE NOT NULL,
    fecha_procesamiento_1 DATE NOT NULL,
    fecha_procesamiento_2 DATE NOT NULL,
    fecha_procesamiento_3 DATE NULL,
    fecha_procesamiento_bot DATE NULL,
    fecha_liquidacion_impuestos_1 DATE NOT NULL,
    fecha_liquidacion_impuestos_2 DATE NOT NULL,
    informe_extemporaneo NVARCHAR(10) NULL
);

-- Tabla para almacenar la información de los nit
CREATE TABLE RPA_QA.CuentaTransitoriaMig.nit(
	documento_compras VARCHAR(100) PRIMARY KEY, 
	nit VARCHAR(300) NOT NULL,
	organizacion_compras VARCHAR(300) NOT NULL
);

-- Tabla para almacenar la información de razón social
CREATE TABLE RPA_QA.CuentaTransitoriaMig.razon_social(
	nit VARCHAR(300) PRIMARY KEY,
	razon_social VARCHAR(MAX) NOT NULL, 
);

-- Tabla para almacenar la denomicación de compras
CREATE TABLE RPA_QA.CuentaTransitoriaMig.denominacion_compras(
	organizacion_compras VARCHAR(300) PRIMARY KEY,
	denominacion_compras VARCHAR(MAX) NOT NULL, 
);

-- Tabla para almacenar la denomicación de compras
CREATE TABLE RPA_QA.CuentaTransitoriaMig.logistico_compras(
	documento_compras VARCHAR(300) NOT NULL,
	logistico_compras VARCHAR(300) NOT NULL,
	-- Agregar constraints
	CONSTRAINT pk_doc_compras_log_compras PRIMARY KEY (documento_compras, logistico_compras)
);

-- Tabla para almacenar información del punto de recibido
CREATE TABLE RPA_QA.CuentaTransitoriaMig.punto_recibo(
	logistico_compras VARCHAR(300) PRIMARY KEY,
	punto_recibo VARCHAR(MAX) NOT NULL, 
);

-- Crear tabla temporal para hacer el join evitando restricción de cantidad de paramétros
CREATE TABLE RPA_QA.CuentaTransitoriaMig.tmp_argumentos(
	argumento VARCHAR(MAX) NOT NULL
);

CREATE TABLE RPA_QA.CuentaTransitoriaMig.usuario_creacion(
	documento_compras VARCHAR(300) PRIMARY KEY,
	usuario_creacion VARCHAR(300) NOT NULL,
);

-- CREACIÓN DE PROCEDIMIENTOS ALMACENADOS Y TRIGGERS
CREATE TRIGGER trg_actualizar_ticket_insumo
ON RPA_QA.CuentaTransitoriaMig.ticket_insumo
AFTER UPDATE
AS 
BEGIN
	SET NOCOUNT ON;
	
	UPDATE tabla
	SET fecha_modificacion = GETDATE()
	FROM RPA_QA.CuentaTransitoriaMig.ticket_insumo AS tabla
	INNER JOIN inserted AS i
		ON i.id_ticket = tabla.id_ticket
END;

CREATE TRIGGER trg_actualizar_control_hu
ON RPA_QA.CuentaTransitoriaMig.control_hu
AFTER UPDATE
AS
BEGIN
	SET NOCOUNT ON;

	UPDATE tabla
	SET fecha_modificacion = GETDATE()
	FROM RPA_QA.CuentaTransitoriaMig.control_hu AS tabla
	INNER JOIN inserted AS i
		ON i.codigo_hu = tabla.codigo_hu
END;
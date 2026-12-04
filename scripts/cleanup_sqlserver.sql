-- ============================================================
-- LIMPIEZA DE DATOS EN SQL SERVER: POZOS, INVENTARIO Y RES-REC
-- Base: mapeo_inventario (orden topologico inverso: hijos -> padres)
-- Conserva intactos: archivos_pivot_*, poligonos_kmz_*, pa_pozos y app_config
-- ============================================================

USE [mapeo_inventario];
GO

SET NOCOUNT ON;

DECLARE @dry_run BIT = 0;                 -- 1 = solo consulta conteos (NO borra), 0 = EJECUTA borrado
DECLARE @confirm NVARCHAR(30) = N'CONFIRMO_BORRADO';

-- 1. Conteos previos (DRY-RUN)
SELECT 'ANTES' AS fase, t.name AS tabla, SUM(p.rows) AS filas
FROM sys.tables t
JOIN sys.partitions p ON t.object_id = p.object_id AND p.index_id IN (0, 1)
WHERE t.name IN (
    'inventarios_pozos',
    'inventarios_poligonos_libros',
    'inventarios_libros',
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_curvas',
    'agrupa_pozos_volumenes_tecnicos',
    'agrupa_pozos_volumenes_resumen',
    'agrupa_pozos_archivos',
    'resrec_balances',
    'auditoria_promocion_lotes',
    'lotes_carga_maestros'
)
GROUP BY t.name
ORDER BY t.name;

IF @dry_run = 0 AND @confirm = N'CONFIRMO_BORRADO'
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Nivel 1: Tablas hoja de Inventario, Agrupa Pozos y RES-REC
        DELETE FROM dbo.inventarios_pozos;
        DELETE FROM dbo.inventarios_poligonos_libros;
        DELETE FROM dbo.agrupa_pozos_curvas_meses;
        DELETE FROM dbo.agrupa_pozos_volumenes_tecnicos;
        DELETE FROM dbo.agrupa_pozos_volumenes_resumen;
        DELETE FROM dbo.agrupa_pozos_archivos;
        DELETE FROM dbo.resrec_balances;

        -- Nivel 2: Cabeceras de Inventario, Pozos Tipo y Auditoria
        DELETE FROM dbo.inventarios_libros;
        DELETE FROM dbo.agrupa_pozos_curvas;
        DELETE FROM dbo.auditoria_promocion_lotes;

        -- Nivel 3: Lotes padres (INVENTARIO, POZOS_TIPO, TECNICOS, RESREC)
        DELETE FROM dbo.lotes_carga_maestros;

        -- Reiniciar IDENTITY en tablas limpiadas
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.inventarios_pozos'))
            DBCC CHECKIDENT ('dbo.inventarios_pozos', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.inventarios_libros'))
            DBCC CHECKIDENT ('dbo.inventarios_libros', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.agrupa_pozos_curvas'))
            DBCC CHECKIDENT ('dbo.agrupa_pozos_curvas', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.agrupa_pozos_volumenes_tecnicos'))
            DBCC CHECKIDENT ('dbo.agrupa_pozos_volumenes_tecnicos', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.agrupa_pozos_volumenes_resumen'))
            DBCC CHECKIDENT ('dbo.agrupa_pozos_volumenes_resumen', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.agrupa_pozos_archivos'))
            DBCC CHECKIDENT ('dbo.agrupa_pozos_archivos', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.resrec_balances'))
            DBCC CHECKIDENT ('dbo.resrec_balances', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.auditoria_promocion_lotes'))
            DBCC CHECKIDENT ('dbo.auditoria_promocion_lotes', RESEED, 0) WITH NO_INFOMSGS;
        IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.lotes_carga_maestros'))
            DBCC CHECKIDENT ('dbo.lotes_carga_maestros', RESEED, 0) WITH NO_INFOMSGS;

        COMMIT TRANSACTION;
        PRINT 'OK: Limpieza de Pozos, Inventario, RES-REC y lotes completada.';
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END
ELSE
BEGIN
    PRINT 'DRY-RUN activo o confirmacion invalida: no se borraron datos.';
END

-- 2. Conteos posteriores
SELECT 'DESPUES' AS fase, t.name AS tabla, SUM(p.rows) AS filas
FROM sys.tables t
JOIN sys.partitions p ON t.object_id = p.object_id AND p.index_id IN (0, 1)
WHERE t.name IN (
    'inventarios_pozos',
    'inventarios_poligonos_libros',
    'inventarios_libros',
    'agrupa_pozos_curvas_meses',
    'agrupa_pozos_curvas',
    'agrupa_pozos_volumenes_tecnicos',
    'agrupa_pozos_volumenes_resumen',
    'agrupa_pozos_archivos',
    'resrec_balances',
    'auditoria_promocion_lotes',
    'lotes_carga_maestros'
)
GROUP BY t.name
ORDER BY t.name;
GO

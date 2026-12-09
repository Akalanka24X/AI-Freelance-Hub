
USE AI_Freelance_Hub;
GO

-- 1. List all database tables
SELECT
    TABLE_NAME AS TableName
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
AND TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

-- 2. Count database tables
SELECT COUNT(*) AS TotalTables
FROM sys.tables
WHERE is_ms_shipped = 0;

-- 3. Count primary key constraints
SELECT COUNT(*) AS TotalPrimaryKeys
FROM sys.key_constraints
WHERE type = 'PK';

-- 4. Count foreign key constraints
SELECT COUNT(*) AS TotalForeignKeys
FROM sys.foreign_keys;

-- 5. Inspect check constraints
SELECT
    OBJECT_NAME(parent_object_id) AS TableName,
    name AS ConstraintName,
    definition AS ConstraintDefinition
FROM sys.check_constraints
ORDER BY TableName, ConstraintName;

-- 6. Inspect default constraints
SELECT
    OBJECT_NAME(parent_object_id) AS TableName,
    name AS ConstraintName,
    definition AS DefaultValue
FROM sys.default_constraints
ORDER BY TableName, ConstraintName;
GO

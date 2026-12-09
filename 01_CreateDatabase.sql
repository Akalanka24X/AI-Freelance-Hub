
/*
 Project: AI Freelance Hub
 object 1: Database Creation
 Database: SQL Server Express
*/

USE master;
GO

IF DB_ID(N'AI_Freelance_Hub') IS NULL
BEGIN
    CREATE DATABASE AI_Freelance_Hub;
    PRINT 'AI_Freelance_Hub database created successfully.';
END
ELSE
BEGIN
    PRINT 'AI_Freelance_Hub database already exists.';
END;
GO

USE AI_Freelance_Hub;
GO

SELECT
    DB_NAME() AS DatabaseName,
    GETDATE() AS VerificationTime;
GO

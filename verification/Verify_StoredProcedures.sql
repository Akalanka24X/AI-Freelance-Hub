
USE AI_Freelance_Hub;
GO

-- Test 1: Create a project using the stored procedure

DECLARE @TestClientID INT;
DECLARE @NewProjectID INT;

SELECT
    @TestClientID = c.ClientID
FROM dbo.Client c
INNER JOIN dbo.UserAccount u
    ON u.UserID = c.ClientID
WHERE u.Email = N'client01@aifreelance.test'
  AND u.AccountStatus = N'Active';

BEGIN TRANSACTION;

EXEC dbo.usp_CreateProject
    @ClientID = @TestClientID,
    @ProjectTitle = N'Stored Procedure Test Project',
    @ProjectDescription = N'Temporary project created to test the project registration procedure.',
    @BudgetMin = 20000,
    @BudgetMax = 40000,
    @Deadline = '2027-03-30',
    @CurrencyCode = 'LKR',
    @Publish = 0,
    @NewProjectID = @NewProjectID OUTPUT;

SELECT
    @NewProjectID AS GeneratedProjectID,
    ProjectTitle,
    ProjectStatus,
    CurrencyCode
FROM dbo.Project
WHERE ProjectID = @NewProjectID;

ROLLBACK TRANSACTION;

-- Confirm the temporary project was removed

SELECT
    COUNT(*) AS RemainingTestProjects
FROM dbo.Project
WHERE ProjectTitle = N'Stored Procedure Test Project';
GO


-- Test 2: Search freelancers by mandatory project skills

DECLARE @SearchProjectID INT;

SELECT
    @SearchProjectID = ProjectID
FROM dbo.Project
WHERE ProjectTitle = N'Financial Fraud Detection System';

EXEC dbo.usp_GetFreelancersByProjectSkills
    @ProjectID = @SearchProjectID,
    @OnlyAvailable = 1;
GO


-- Verify stored procedure objects

SELECT
    name AS ProcedureName,
    type_desc AS ObjectType
FROM sys.procedures
WHERE name IN
(
    N'usp_CreateProject',
    N'usp_GetFreelancersByProjectSkills'
)
ORDER BY name;
GO

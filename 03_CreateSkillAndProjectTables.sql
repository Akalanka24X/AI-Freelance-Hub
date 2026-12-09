
/*
PROJECT: AI FREELANCE HUB
Object 3: SKILL AND PROJECT TABLES
DATABASE: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO


-- TABLE 6: FreelancerSkill

IF OBJECT_ID(N'dbo.FreelancerSkill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.FreelancerSkill
    (
        FreelancerID INT NOT NULL,
        SkillID INT NOT NULL,

        ProficiencyLevel NVARCHAR(20) NOT NULL,
        YearsExperience TINYINT NULL,

        AddedAt DATETIME2(0) NOT NULL
            CONSTRAINT DF_FreelancerSkill_AddedAt
            DEFAULT (SYSUTCDATETIME()),

        CONSTRAINT PK_FreelancerSkill
            PRIMARY KEY (FreelancerID, SkillID),

        CONSTRAINT FK_FreelancerSkill_Freelancer
            FOREIGN KEY (FreelancerID)
            REFERENCES dbo.Freelancer(FreelancerID),

        CONSTRAINT FK_FreelancerSkill_AISkill
            FOREIGN KEY (SkillID)
            REFERENCES dbo.AISkill(SkillID),

        CONSTRAINT CK_FreelancerSkill_Proficiency
            CHECK (ProficiencyLevel IN
                (N'Beginner', N'Intermediate',
                 N'Advanced', N'Expert')),

        CONSTRAINT CK_FreelancerSkill_Experience
            CHECK (YearsExperience IS NULL
                OR YearsExperience <= 60)
    );

    PRINT 'FreelancerSkill created.';
END;
GO

-- TABLE 7: FreelancerService

IF OBJECT_ID(N'dbo.FreelancerService', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.FreelancerService
    (
        FreelancerID INT NOT NULL,
        ServiceID INT NOT NULL,

        StartingPrice DECIMAL(12,2) NULL,
        CustomDescription NVARCHAR(500) NULL,

        IsActive BIT NOT NULL
            CONSTRAINT DF_FreelancerService_IsActive
            DEFAULT (1),

        CreatedAt DATETIME2(0) NOT NULL
            CONSTRAINT DF_FreelancerService_CreatedAt
            DEFAULT (SYSUTCDATETIME()),

        CONSTRAINT PK_FreelancerService
            PRIMARY KEY (FreelancerID, ServiceID),

        CONSTRAINT FK_FreelancerService_Freelancer
            FOREIGN KEY (FreelancerID)
            REFERENCES dbo.Freelancer(FreelancerID),

        CONSTRAINT FK_FreelancerService_AIService
            FOREIGN KEY (ServiceID)
            REFERENCES dbo.AIService(ServiceID),

        CONSTRAINT CK_FreelancerService_Price
            CHECK (StartingPrice IS NULL
                OR StartingPrice >= 0)
    );

    PRINT 'FreelancerService created.';
END;
GO

-- TABLE 8: Project

IF OBJECT_ID(N'dbo.Project', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Project
    (
        ProjectID INT IDENTITY(1,1) NOT NULL,
        ClientID INT NOT NULL,

        ProjectTitle NVARCHAR(150) NOT NULL,
        ProjectDescription NVARCHAR(MAX) NOT NULL,

        BudgetMin DECIMAL(12,2) NULL,
        BudgetMax DECIMAL(12,2) NULL,

        CurrencyCode CHAR(3) NOT NULL
            CONSTRAINT DF_Project_CurrencyCode
            DEFAULT ('LKR'),

        Deadline DATE NULL,

        ProjectStatus NVARCHAR(20) NOT NULL
            CONSTRAINT DF_Project_ProjectStatus
            DEFAULT (N'Draft'),

        CreatedAt DATETIME2(0) NOT NULL
            CONSTRAINT DF_Project_CreatedAt
            DEFAULT (SYSUTCDATETIME()),

        PublishedAt DATETIME2(0) NULL,

        CONSTRAINT PK_Project
            PRIMARY KEY (ProjectID),

        CONSTRAINT FK_Project_Client
            FOREIGN KEY (ClientID)
            REFERENCES dbo.Client(ClientID),

        CONSTRAINT CK_Project_BudgetMin
            CHECK (BudgetMin IS NULL OR BudgetMin >= 0),

        CONSTRAINT CK_Project_BudgetMax
            CHECK (BudgetMax IS NULL OR BudgetMax >= 0),

        CONSTRAINT CK_Project_BudgetRange
            CHECK (
                BudgetMin IS NULL
                OR BudgetMax IS NULL
                OR BudgetMax >= BudgetMin
            ),

        CONSTRAINT CK_Project_Currency
            CHECK (CurrencyCode = 'LKR'),

        CONSTRAINT CK_Project_Status
            CHECK (ProjectStatus IN
                (N'Draft', N'Open', N'InProgress',
                 N'Completed', N'Cancelled',
                 N'Closed', N'OnHold')),

        CONSTRAINT CK_Project_Title
            CHECK (LEN(LTRIM(RTRIM(ProjectTitle))) > 0)
    );

    PRINT 'Project created.';
END;
GO


-- TABLE 9: ProjectService

IF OBJECT_ID(N'dbo.ProjectService', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ProjectService
    (
        ProjectID INT NOT NULL,
        ServiceID INT NOT NULL,

        IsPrimary BIT NOT NULL
            CONSTRAINT DF_ProjectService_IsPrimary
            DEFAULT (0),

        CONSTRAINT PK_ProjectService
            PRIMARY KEY (ProjectID, ServiceID),

        CONSTRAINT FK_ProjectService_Project
            FOREIGN KEY (ProjectID)
            REFERENCES dbo.Project(ProjectID),

        CONSTRAINT FK_ProjectService_AIService
            FOREIGN KEY (ServiceID)
            REFERENCES dbo.AIService(ServiceID)
    );

    PRINT 'ProjectService created.';
END;
GO

-- Only one primary service per project
IF NOT EXISTS
(
    SELECT 1
    FROM sys.indexes
    WHERE name = N'UX_ProjectService_OnePrimary'
      AND object_id = OBJECT_ID(N'dbo.ProjectService')
)
BEGIN
    CREATE UNIQUE INDEX UX_ProjectService_OnePrimary
    ON dbo.ProjectService(ProjectID)
    WHERE IsPrimary = 1;

    PRINT 'Primary service index created.';
END;
GO


-- TABLE 10: ProjectRequirement

IF OBJECT_ID(N'dbo.ProjectRequirement', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ProjectRequirement
    (
        RequirementID INT IDENTITY(1,1) NOT NULL,
        ProjectID INT NOT NULL,

        RequirementDescription NVARCHAR(1000) NOT NULL,
        RequirementType NVARCHAR(30) NOT NULL,

        IsMandatory BIT NOT NULL
            CONSTRAINT DF_ProjectRequirement_IsMandatory
            DEFAULT (1),

        CONSTRAINT PK_ProjectRequirement
            PRIMARY KEY (RequirementID),

        CONSTRAINT FK_ProjectRequirement_Project
            FOREIGN KEY (ProjectID)
            REFERENCES dbo.Project(ProjectID),

        CONSTRAINT CK_ProjectRequirement_Type
            CHECK (RequirementType IN
                (N'Functional', N'Technical',
                 N'Deliverable', N'Other'))
    );

    PRINT 'ProjectRequirement created.';
END;
GO


-- TABLE 11: ProjectRequiredSkill

IF OBJECT_ID(N'dbo.ProjectRequiredSkill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ProjectRequiredSkill
    (
        ProjectID INT NOT NULL,
        SkillID INT NOT NULL,

        MinimumProficiency NVARCHAR(20) NULL,

        IsMandatory BIT NOT NULL
            CONSTRAINT DF_ProjectRequiredSkill_IsMandatory
            DEFAULT (1),

        CONSTRAINT PK_ProjectRequiredSkill
            PRIMARY KEY (ProjectID, SkillID),

        CONSTRAINT FK_ProjectRequiredSkill_Project
            FOREIGN KEY (ProjectID)
            REFERENCES dbo.Project(ProjectID),

        CONSTRAINT FK_ProjectRequiredSkill_AISkill
            FOREIGN KEY (SkillID)
            REFERENCES dbo.AISkill(SkillID),

        CONSTRAINT CK_ProjectRequiredSkill_Proficiency
            CHECK (
                MinimumProficiency IS NULL
                OR MinimumProficiency IN
                (N'Beginner', N'Intermediate',
                 N'Advanced', N'Expert')
            )
    );

    PRINT 'ProjectRequiredSkill created.';
END;
GO


-- VERIFICATION

SELECT
    TABLE_NAME AS CreatedTable
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
AND TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

SELECT
    COUNT(*) AS TotalTables
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
AND TABLE_TYPE = 'BASE TABLE';
GO

PRINT 'Milestone 3 verification completed.';
GO

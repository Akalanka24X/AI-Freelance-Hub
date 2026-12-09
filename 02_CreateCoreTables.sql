
/*
PROJECT: AI FREELANCE HUB
Object 2: CORE TABLE CREATION
DATABASE: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO


-- TABLE 1: UserAccount

IF OBJECT_ID(N'dbo.UserAccount', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserAccount
    (
        UserID INT IDENTITY(1,1) NOT NULL,

        FullName NVARCHAR(120) NOT NULL,
        Email NVARCHAR(254) NOT NULL,
        PasswordHash NVARCHAR(255) NOT NULL,

        Role NVARCHAR(20) NOT NULL,

        AccountStatus NVARCHAR(20) NOT NULL
            CONSTRAINT DF_UserAccount_AccountStatus
            DEFAULT (N'Active'),

        CreatedAt DATETIME2(0) NOT NULL
            CONSTRAINT DF_UserAccount_CreatedAt
            DEFAULT (SYSUTCDATETIME()),

        LastLoginAt DATETIME2(0) NULL,

        CONSTRAINT PK_UserAccount
            PRIMARY KEY (UserID),

        CONSTRAINT UQ_UserAccount_Email
            UNIQUE (Email),

        CONSTRAINT CK_UserAccount_FullName
            CHECK (LEN(LTRIM(RTRIM(FullName))) > 0),

        CONSTRAINT CK_UserAccount_PasswordHash
            CHECK (LEN(PasswordHash) > 0),

        CONSTRAINT CK_UserAccount_Role
            CHECK (Role IN
                (N'Freelancer', N'Client',
                 N'Administrator', N'Manager')),

        CONSTRAINT CK_UserAccount_AccountStatus
            CHECK (AccountStatus IN
                (N'Active', N'Suspended', N'Inactive'))
    );

    PRINT 'UserAccount table created.';
END;
GO


-- TABLE 2: Freelancer

IF OBJECT_ID(N'dbo.Freelancer', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Freelancer
    (
        FreelancerID INT NOT NULL,

        ProfessionalTitle NVARCHAR(120) NOT NULL,
        Bio NVARCHAR(1000) NULL,

        HourlyRate DECIMAL(12,2) NULL,

        YearsExperience TINYINT NOT NULL
            CONSTRAINT DF_Freelancer_YearsExperience
            DEFAULT (0),

        PortfolioURL NVARCHAR(500) NULL,
        Location NVARCHAR(120) NULL,

        AvailabilityStatus NVARCHAR(20) NOT NULL
            CONSTRAINT DF_Freelancer_AvailabilityStatus
            DEFAULT (N'Available'),

        CONSTRAINT PK_Freelancer
            PRIMARY KEY (FreelancerID),

        CONSTRAINT FK_Freelancer_UserAccount
            FOREIGN KEY (FreelancerID)
            REFERENCES dbo.UserAccount(UserID),

        CONSTRAINT CK_Freelancer_HourlyRate
            CHECK (HourlyRate IS NULL OR HourlyRate >= 0),

        CONSTRAINT CK_Freelancer_YearsExperience
            CHECK (YearsExperience <= 60),

        CONSTRAINT CK_Freelancer_Availability
            CHECK (AvailabilityStatus IN
                (N'Available', N'Busy', N'Unavailable')),

        CONSTRAINT CK_Freelancer_Title
            CHECK (LEN(LTRIM(RTRIM(ProfessionalTitle))) > 0)
    );

    PRINT 'Freelancer table created.';
END;
GO


-- TABLE 3: Client

IF OBJECT_ID(N'dbo.Client', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Client
    (
        ClientID INT NOT NULL,

        ClientType NVARCHAR(20) NOT NULL,

        OrganizationName NVARCHAR(150) NULL,
        ContactPhone NVARCHAR(30) NULL,
        WebsiteURL NVARCHAR(500) NULL,
        BillingAddress NVARCHAR(300) NULL,

        CONSTRAINT PK_Client
            PRIMARY KEY (ClientID),

        CONSTRAINT FK_Client_UserAccount
            FOREIGN KEY (ClientID)
            REFERENCES dbo.UserAccount(UserID),

        CONSTRAINT CK_Client_ClientType
            CHECK (ClientType IN
                (N'Individual', N'Organization')),

        CONSTRAINT CK_Client_OrganizationName
            CHECK (
                ClientType <> N'Organization'
                OR (
                    OrganizationName IS NOT NULL
                    AND LEN(LTRIM(RTRIM(OrganizationName))) > 0
                )
            )
    );

    PRINT 'Client table created.';
END;
GO


-- TABLE 4: AISkill

IF OBJECT_ID(N'dbo.AISkill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AISkill
    (
        SkillID INT IDENTITY(1,1) NOT NULL,

        SkillName NVARCHAR(100) NOT NULL,
        SkillDescription NVARCHAR(500) NULL,
        SkillCategory NVARCHAR(80) NOT NULL,

        IsActive BIT NOT NULL
            CONSTRAINT DF_AISkill_IsActive
            DEFAULT (1),

        CreatedAt DATETIME2(0) NOT NULL
            CONSTRAINT DF_AISkill_CreatedAt
            DEFAULT (SYSUTCDATETIME()),

        CONSTRAINT PK_AISkill
            PRIMARY KEY (SkillID),

        CONSTRAINT UQ_AISkill_SkillName
            UNIQUE (SkillName),

        CONSTRAINT CK_AISkill_SkillName
            CHECK (LEN(LTRIM(RTRIM(SkillName))) > 0),

        CONSTRAINT CK_AISkill_Category
            CHECK (LEN(LTRIM(RTRIM(SkillCategory))) > 0)
    );

    PRINT 'AISkill table created.';
END;
GO


-- TABLE 5: AIService

IF OBJECT_ID(N'dbo.AIService', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AIService
    (
        ServiceID INT IDENTITY(1,1) NOT NULL,

        ServiceName NVARCHAR(120) NOT NULL,
        ServiceDescription NVARCHAR(500) NULL,
        ServiceCategory NVARCHAR(80) NOT NULL,

        IsActive BIT NOT NULL
            CONSTRAINT DF_AIService_IsActive
            DEFAULT (1),

        CONSTRAINT PK_AIService
            PRIMARY KEY (ServiceID),

        CONSTRAINT UQ_AIService_ServiceName
            UNIQUE (ServiceName),

        CONSTRAINT CK_AIService_ServiceName
            CHECK (LEN(LTRIM(RTRIM(ServiceName))) > 0),

        CONSTRAINT CK_AIService_Category
            CHECK (LEN(LTRIM(RTRIM(ServiceCategory))) > 0)
    );

    PRINT 'AIService table created.';
END;
GO


-- VERIFICATION

SELECT
    TABLE_NAME AS CreatedTable
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
AND TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;
GO

PRINT 'Core database table verification completed.';
GO

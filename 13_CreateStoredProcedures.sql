
/*
Project: AI Freelance Hub
Milestone 13: Stored Procedures
Database: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO

-- Procedure 1: Create a new project

CREATE OR ALTER PROCEDURE dbo.usp_CreateProject
    @ClientID INT,
    @ProjectTitle NVARCHAR(150),
    @ProjectDescription NVARCHAR(MAX),
    @BudgetMin DECIMAL(12,2) = NULL,
    @BudgetMax DECIMAL(12,2) = NULL,
    @Deadline DATE = NULL,
    @CurrencyCode CHAR(3) = 'LKR',
    @Publish BIT = 0,
    @NewProjectID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    SET @NewProjectID = NULL;

    BEGIN TRY
        BEGIN TRANSACTION;

        -- Validate the client account

        IF NOT EXISTS
        (
            SELECT 1
            FROM dbo.Client c
            INNER JOIN dbo.UserAccount u
                ON u.UserID = c.ClientID
            WHERE c.ClientID = @ClientID
              AND u.Role = N'Client'
              AND u.AccountStatus = N'Active'
        )
        BEGIN
            THROW 51201, 'Invalid or inactive client account.', 1;
        END;

        -- Validate project details

        IF @ProjectTitle IS NULL
           OR LEN(LTRIM(RTRIM(@ProjectTitle))) = 0
        BEGIN
            THROW 51202, 'Project title is required.', 1;
        END;

        IF @ProjectDescription IS NULL
           OR LEN(LTRIM(RTRIM(@ProjectDescription))) = 0
        BEGIN
            THROW 51203, 'Project description is required.', 1;
        END;

        -- Validate budget values

        IF @BudgetMin < 0 OR @BudgetMax < 0
        BEGIN
            THROW 51204, 'Project budget cannot be negative.', 1;
        END;

        IF @BudgetMin IS NOT NULL
           AND @BudgetMax IS NOT NULL
           AND @BudgetMax < @BudgetMin
        BEGIN
            THROW 51205, 'Maximum budget cannot be lower than minimum budget.', 1;
        END;

        -- Validate supported currency

        IF @CurrencyCode IS NULL
           OR @CurrencyCode <> 'LKR'
        BEGIN
            THROW 51206, 'Only LKR currency is currently supported.', 1;
        END;

        -- Create project

        INSERT INTO dbo.Project
        (
            ClientID,
            ProjectTitle,
            ProjectDescription,
            BudgetMin,
            BudgetMax,
            CurrencyCode,
            Deadline,
            ProjectStatus,
            PublishedAt
        )
        VALUES
        (
            @ClientID,
            @ProjectTitle,
            @ProjectDescription,
            @BudgetMin,
            @BudgetMax,
            @CurrencyCode,
            @Deadline,
            CASE
                WHEN @Publish = 1 THEN N'Open'
                ELSE N'Draft'
            END,
            CASE
                WHEN @Publish = 1 THEN SYSUTCDATETIME()
                ELSE NULL
            END
        );

        SET @NewProjectID = CONVERT(INT, SCOPE_IDENTITY());

        COMMIT TRANSACTION;

        -- Return the newly created project

        SELECT
            ProjectID,
            ClientID,
            ProjectTitle,
            BudgetMin,
            BudgetMax,
            CurrencyCode,
            ProjectStatus,
            CreatedAt,
            PublishedAt
        FROM dbo.Project
        WHERE ProjectID = @NewProjectID;

    END TRY
    BEGIN CATCH

        IF XACT_STATE() <> 0
            ROLLBACK TRANSACTION;

        SET @NewProjectID = NULL;

        THROW;

    END CATCH;
END;
GO


-- Procedure 2: Find freelancers by project requirements

CREATE OR ALTER PROCEDURE dbo.usp_GetFreelancersByProjectSkills
    @ProjectID INT,
    @OnlyAvailable BIT = 1
AS
BEGIN
    SET NOCOUNT ON;

    -- Validate project

    IF NOT EXISTS
    (
        SELECT 1
        FROM dbo.Project
        WHERE ProjectID = @ProjectID
    )
    BEGIN
        THROW 51207, 'Project does not exist.', 1;
    END;

    -- At least one mandatory skill is required

    IF NOT EXISTS
    (
        SELECT 1
        FROM dbo.ProjectRequiredSkill
        WHERE ProjectID = @ProjectID
          AND IsMandatory = 1
    )
    BEGIN
        THROW 51208, 'Project has no mandatory skill requirements.', 1;
    END;

    ;WITH RequiredSkills AS
    (
        SELECT
            SkillID,

            CASE MinimumProficiency
                WHEN N'Beginner' THEN 1
                WHEN N'Intermediate' THEN 2
                WHEN N'Advanced' THEN 3
                WHEN N'Expert' THEN 4
                ELSE NULL
            END AS MinimumRank

        FROM dbo.ProjectRequiredSkill
        WHERE ProjectID = @ProjectID
          AND IsMandatory = 1
    ),

    RequiredSkillCount AS
    (
        SELECT COUNT(*) AS TotalRequiredSkills
        FROM RequiredSkills
    )

    SELECT
        f.FreelancerID,
        u.FullName AS FreelancerName,
        u.Email AS FreelancerEmail,
        f.ProfessionalTitle,
        f.Location,
        f.HourlyRate,
        f.AvailabilityStatus,

        COUNT(DISTINCT rs.SkillID) AS MatchedMandatorySkills,

        MAX(rc.TotalRequiredSkills) AS RequiredMandatorySkills,

        dbo.fn_GetFreelancerAverageRating(f.FreelancerID)
            AS AverageRating

    FROM dbo.Freelancer f

    INNER JOIN dbo.UserAccount u
        ON u.UserID = f.FreelancerID

    CROSS JOIN RequiredSkillCount rc

    LEFT JOIN dbo.FreelancerSkill fs
        ON fs.FreelancerID = f.FreelancerID

    LEFT JOIN RequiredSkills rs
        ON rs.SkillID = fs.SkillID

       AND
       (
           rs.MinimumRank IS NULL

           OR
           CASE fs.ProficiencyLevel
               WHEN N'Beginner' THEN 1
               WHEN N'Intermediate' THEN 2
               WHEN N'Advanced' THEN 3
               WHEN N'Expert' THEN 4
               ELSE 0
           END >= rs.MinimumRank
       )

    WHERE u.AccountStatus = N'Active'

      AND
      (
          @OnlyAvailable = 0
          OR f.AvailabilityStatus = N'Available'
      )

    GROUP BY
        f.FreelancerID,
        u.FullName,
        u.Email,
        f.ProfessionalTitle,
        f.Location,
        f.HourlyRate,
        f.AvailabilityStatus

    HAVING
        COUNT(DISTINCT rs.SkillID) =
        MAX(rc.TotalRequiredSkills)

    ORDER BY
        CASE
            WHEN dbo.fn_GetFreelancerAverageRating(f.FreelancerID)
                 IS NULL THEN 1
            ELSE 0
        END,
        AverageRating DESC,
        u.FullName;

END;
GO


-- Verify stored procedures

SELECT
    name AS ProcedureName,
    create_date AS CreatedDate,
    modify_date AS ModifiedDate
FROM sys.procedures
WHERE name IN
(
    N'usp_CreateProject',
    N'usp_GetFreelancersByProjectSkills'
)
ORDER BY name;
GO


/*
PROJECT: AI FREELANCE HUB
Object 4: TRANSACTION AND ACTIVITY TABLES
DATABASE: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO

SET XACT_ABORT ON;

BEGIN TRY

    BEGIN TRANSACTION;

    -- TABLE 12: PROPOSAL

    IF OBJECT_ID(N'dbo.Proposal', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.Proposal
        (
            ProposalID INT IDENTITY(1,1) NOT NULL,
            ProjectID INT NOT NULL,
            FreelancerID INT NOT NULL,

            CoverLetter NVARCHAR(2000) NOT NULL,
            ProposedAmount DECIMAL(12,2) NOT NULL,
            EstimatedDurationDays INT NOT NULL,

            ProposalStatus NVARCHAR(20) NOT NULL
                CONSTRAINT DF_Proposal_Status
                DEFAULT (N'Pending'),

            SubmittedAt DATETIME2(0) NOT NULL
                CONSTRAINT DF_Proposal_SubmittedAt
                DEFAULT (SYSUTCDATETIME()),

            UpdatedAt DATETIME2(0) NULL,

            CONSTRAINT PK_Proposal
                PRIMARY KEY (ProposalID),

            CONSTRAINT FK_Proposal_Project
                FOREIGN KEY (ProjectID)
                REFERENCES dbo.Project(ProjectID),

            CONSTRAINT FK_Proposal_Freelancer
                FOREIGN KEY (FreelancerID)
                REFERENCES dbo.Freelancer(FreelancerID),

            CONSTRAINT UQ_Proposal_Project_Freelancer
                UNIQUE (ProjectID, FreelancerID),

            CONSTRAINT CK_Proposal_Amount
                CHECK (ProposedAmount > 0),

            CONSTRAINT CK_Proposal_Duration
                CHECK (EstimatedDurationDays > 0),

            CONSTRAINT CK_Proposal_Status
                CHECK (ProposalStatus IN
                    (N'Pending', N'Accepted',
                     N'Rejected', N'Withdrawn')),

            CONSTRAINT CK_Proposal_CoverLetter
                CHECK (LEN(LTRIM(RTRIM(CoverLetter))) > 0)
        );

        PRINT 'Proposal table created.';
    END;

    -- One accepted proposal per project
    IF NOT EXISTS
    (
        SELECT 1
        FROM sys.indexes
        WHERE name = N'UX_Proposal_OneAcceptedPerProject'
          AND object_id = OBJECT_ID(N'dbo.Proposal')
    )
    BEGIN
        CREATE UNIQUE INDEX UX_Proposal_OneAcceptedPerProject
        ON dbo.Proposal(ProjectID)
        WHERE ProposalStatus = N'Accepted';

        PRINT 'Accepted proposal index created.';
    END;


    -- TABLE 13: ASSIGNMENT

    IF OBJECT_ID(N'dbo.Assignment', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.Assignment
        (
            AssignmentID INT IDENTITY(1,1) NOT NULL,
            ProposalID INT NOT NULL,

            AgreedAmount DECIMAL(12,2) NOT NULL,

            StartDate DATE NULL,
            ExpectedEndDate DATE NULL,
            ActualEndDate DATE NULL,

            AssignmentStatus NVARCHAR(20) NOT NULL
                CONSTRAINT DF_Assignment_Status
                DEFAULT (N'Active'),

            CreatedAt DATETIME2(0) NOT NULL
                CONSTRAINT DF_Assignment_CreatedAt
                DEFAULT (SYSUTCDATETIME()),

            CONSTRAINT PK_Assignment
                PRIMARY KEY (AssignmentID),

            CONSTRAINT FK_Assignment_Proposal
                FOREIGN KEY (ProposalID)
                REFERENCES dbo.Proposal(ProposalID),

            CONSTRAINT UQ_Assignment_Proposal
                UNIQUE (ProposalID),

            CONSTRAINT CK_Assignment_Amount
                CHECK (AgreedAmount > 0),

            CONSTRAINT CK_Assignment_Status
                CHECK (AssignmentStatus IN
                    (N'Active', N'OnHold',
                     N'Completed', N'Cancelled')),

            CONSTRAINT CK_Assignment_ExpectedDate
                CHECK (
                    StartDate IS NULL
                    OR ExpectedEndDate IS NULL
                    OR ExpectedEndDate >= StartDate
                ),

            CONSTRAINT CK_Assignment_ActualDate
                CHECK (
                    StartDate IS NULL
                    OR ActualEndDate IS NULL
                    OR ActualEndDate >= StartDate
                )
        );

        PRINT 'Assignment table created.';
    END;


    -- TABLE 14: PROJECT UPDATE

    IF OBJECT_ID(N'dbo.ProjectUpdate', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.ProjectUpdate
        (
            UpdateID INT IDENTITY(1,1) NOT NULL,
            AssignmentID INT NOT NULL,
            UpdatedByUserID INT NOT NULL,

            UpdateTitle NVARCHAR(150) NOT NULL,
            UpdateDescription NVARCHAR(1000) NOT NULL,

            ProgressPercentage TINYINT NOT NULL,

            UpdateDate DATETIME2(0) NOT NULL
                CONSTRAINT DF_ProjectUpdate_Date
                DEFAULT (SYSUTCDATETIME()),

            CONSTRAINT PK_ProjectUpdate
                PRIMARY KEY (UpdateID),

            CONSTRAINT FK_ProjectUpdate_Assignment
                FOREIGN KEY (AssignmentID)
                REFERENCES dbo.Assignment(AssignmentID),

            CONSTRAINT FK_ProjectUpdate_UserAccount
                FOREIGN KEY (UpdatedByUserID)
                REFERENCES dbo.UserAccount(UserID),

            CONSTRAINT CK_ProjectUpdate_Progress
                CHECK (ProgressPercentage BETWEEN 0 AND 100),

            CONSTRAINT CK_ProjectUpdate_Title
                CHECK (LEN(LTRIM(RTRIM(UpdateTitle))) > 0)
        );

        PRINT 'ProjectUpdate table created.';
    END;


    -- TABLE 15: PAYMENT

    IF OBJECT_ID(N'dbo.Payment', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.Payment
        (
            PaymentID INT IDENTITY(1,1) NOT NULL,
            AssignmentID INT NOT NULL,

            Amount DECIMAL(12,2) NOT NULL,

            PaymentDate DATETIME2(0) NOT NULL
                CONSTRAINT DF_Payment_Date
                DEFAULT (SYSUTCDATETIME()),

            PaymentMethod NVARCHAR(30) NOT NULL,

            PaymentStatus NVARCHAR(20) NOT NULL
                CONSTRAINT DF_Payment_Status
                DEFAULT (N'Pending'),

            TransactionReference NVARCHAR(100) NULL,
            Notes NVARCHAR(500) NULL,

            CONSTRAINT PK_Payment
                PRIMARY KEY (PaymentID),

            CONSTRAINT FK_Payment_Assignment
                FOREIGN KEY (AssignmentID)
                REFERENCES dbo.Assignment(AssignmentID),

            CONSTRAINT CK_Payment_Amount
                CHECK (Amount > 0),

            CONSTRAINT CK_Payment_Method
                CHECK (PaymentMethod IN
                    (N'BankTransfer', N'Card',
                     N'Cash', N'PayPal', N'Other')),

            CONSTRAINT CK_Payment_Status
                CHECK (PaymentStatus IN
                    (N'Pending', N'Completed',
                     N'Failed', N'Refunded'))
        );

        PRINT 'Payment table created.';
    END;

    -- Unique references when a reference is provided
    IF NOT EXISTS
    (
        SELECT 1
        FROM sys.indexes
        WHERE name = N'UX_Payment_TransactionReference'
          AND object_id = OBJECT_ID(N'dbo.Payment')
    )
    BEGIN
        CREATE UNIQUE INDEX UX_Payment_TransactionReference
        ON dbo.Payment(TransactionReference)
        WHERE TransactionReference IS NOT NULL;

        PRINT 'Payment transaction index created.';
    END;


    -- TABLE 16: REVIEW

    IF OBJECT_ID(N'dbo.Review', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.Review
        (
            ReviewID INT IDENTITY(1,1) NOT NULL,
            AssignmentID INT NOT NULL,

            ReviewerUserID INT NOT NULL,
            RevieweeUserID INT NOT NULL,

            Rating TINYINT NOT NULL,
            Comment NVARCHAR(1000) NULL,

            CreatedAt DATETIME2(0) NOT NULL
                CONSTRAINT DF_Review_CreatedAt
                DEFAULT (SYSUTCDATETIME()),

            CONSTRAINT PK_Review
                PRIMARY KEY (ReviewID),

            CONSTRAINT FK_Review_Assignment
                FOREIGN KEY (AssignmentID)
                REFERENCES dbo.Assignment(AssignmentID),

            CONSTRAINT FK_Review_Reviewer
                FOREIGN KEY (ReviewerUserID)
                REFERENCES dbo.UserAccount(UserID),

            CONSTRAINT FK_Review_Reviewee
                FOREIGN KEY (RevieweeUserID)
                REFERENCES dbo.UserAccount(UserID),

            CONSTRAINT UQ_Review_Assignment_Reviewer
                UNIQUE (AssignmentID, ReviewerUserID),

            CONSTRAINT CK_Review_Rating
                CHECK (Rating BETWEEN 1 AND 5),

            CONSTRAINT CK_Review_DifferentUsers
                CHECK (ReviewerUserID <> RevieweeUserID)
        );

        PRINT 'Review table created.';
    END;


    -- TABLE 17: DISPUTE

    IF OBJECT_ID(N'dbo.Dispute', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.Dispute
        (
            DisputeID INT IDENTITY(1,1) NOT NULL,
            AssignmentID INT NOT NULL,

            RaisedByUserID INT NOT NULL,
            ResolvedByUserID INT NULL,

            Subject NVARCHAR(150) NOT NULL,
            Description NVARCHAR(2000) NOT NULL,

            DisputeStatus NVARCHAR(20) NOT NULL
                CONSTRAINT DF_Dispute_Status
                DEFAULT (N'Open'),

            Resolution NVARCHAR(2000) NULL,

            CreatedAt DATETIME2(0) NOT NULL
                CONSTRAINT DF_Dispute_CreatedAt
                DEFAULT (SYSUTCDATETIME()),

            ResolvedAt DATETIME2(0) NULL,

            CONSTRAINT PK_Dispute
                PRIMARY KEY (DisputeID),

            CONSTRAINT FK_Dispute_Assignment
                FOREIGN KEY (AssignmentID)
                REFERENCES dbo.Assignment(AssignmentID),

            CONSTRAINT FK_Dispute_RaisedBy
                FOREIGN KEY (RaisedByUserID)
                REFERENCES dbo.UserAccount(UserID),

            CONSTRAINT FK_Dispute_ResolvedBy
                FOREIGN KEY (ResolvedByUserID)
                REFERENCES dbo.UserAccount(UserID),

            CONSTRAINT CK_Dispute_Status
                CHECK (DisputeStatus IN
                    (N'Open', N'UnderReview',
                     N'Resolved', N'Rejected', N'Closed')),

            CONSTRAINT CK_Dispute_Resolution
                CHECK
                (
                    (
                        DisputeStatus IN
                        (N'Resolved', N'Rejected', N'Closed')
                        AND ResolvedByUserID IS NOT NULL
                        AND Resolution IS NOT NULL
                        AND LEN(LTRIM(RTRIM(Resolution))) > 0
                        AND ResolvedAt IS NOT NULL
                        AND ResolvedAt >= CreatedAt
                    )
                    OR
                    (
                        DisputeStatus IN (N'Open', N'UnderReview')
                        AND ResolvedAt IS NULL
                    )
                )
        );

        PRINT 'Dispute table created.';
    END;


    COMMIT TRANSACTION;

    PRINT 'Milestone 4 completed successfully.';

END TRY

BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT 'An error occurred. Database changes were rolled back.';
    THROW;

END CATCH;
GO


-- FINAL VERIFICATION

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

SELECT
    COUNT(*) AS TotalForeignKeys
FROM sys.foreign_keys;
GO

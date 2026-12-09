
/*
PROJECT: AI FREELANCE HUB
MILESTONE 10: ADVANCED SQL - TRIGGERS
DATABASE: AI_Freelance_Hub
TRIGGERS: 2
*/

USE AI_Freelance_Hub;
GO


-- TRIGGER 1: AUTOMATIC PROJECT STATUS UPDATE

CREATE OR ALTER TRIGGER dbo.trg_Assignment_SyncProjectStatus
ON dbo.Assignment
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- An assignment must originate from an
    -- accepted proposal.

    IF EXISTS
    (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Proposal p
            ON p.ProposalID = i.ProposalID
        WHERE p.ProposalStatus <> N'Accepted'
    )
    BEGIN
        ;THROW 51001,
        'An assignment can only be created from an accepted proposal.',
        1;
    END;

    -- Do not reduce an assignment fee below
    -- its existing completed payment total.

    IF EXISTS
    (
        SELECT 1
        FROM inserted i
        CROSS APPLY
        (
            SELECT SUM(Amount) AS TotalCompleted
            FROM dbo.Payment pay
            WHERE pay.AssignmentID = i.AssignmentID
              AND pay.PaymentStatus = N'Completed'
        ) paymentTotal
        WHERE ISNULL(paymentTotal.TotalCompleted, 0)
              > i.AgreedAmount
    )
    BEGIN
        ;THROW 51002,
        'Agreed assignment amount cannot be less than completed payments.',
        1;
    END;

    -- Identify projects affected by the assignment changes.

    DECLARE @AffectedProjects TABLE
    (
        ProjectID INT PRIMARY KEY
    );

    INSERT INTO @AffectedProjects(ProjectID)
    SELECT DISTINCT p.ProjectID
    FROM inserted i
    INNER JOIN dbo.Proposal p
        ON p.ProposalID = i.ProposalID;

    -- Automatically synchronize project status.

    UPDATE project
    SET ProjectStatus =
        CASE

            WHEN EXISTS
            (
                SELECT 1
                FROM dbo.Assignment a
                INNER JOIN dbo.Proposal p
                    ON p.ProposalID = a.ProposalID
                WHERE p.ProjectID = project.ProjectID
                  AND a.AssignmentStatus = N'Active'
            )
            THEN N'InProgress'

            WHEN EXISTS
            (
                SELECT 1
                FROM dbo.Assignment a
                INNER JOIN dbo.Proposal p
                    ON p.ProposalID = a.ProposalID
                WHERE p.ProjectID = project.ProjectID
                  AND a.AssignmentStatus = N'OnHold'
            )
            THEN N'OnHold'

            WHEN EXISTS
            (
                SELECT 1
                FROM dbo.Assignment a
                INNER JOIN dbo.Proposal p
                    ON p.ProposalID = a.ProposalID
                WHERE p.ProjectID = project.ProjectID
                  AND a.AssignmentStatus = N'Completed'
            )
            THEN N'Completed'

            WHEN EXISTS
            (
                SELECT 1
                FROM dbo.Assignment a
                INNER JOIN dbo.Proposal p
                    ON p.ProposalID = a.ProposalID
                WHERE p.ProjectID = project.ProjectID
                  AND a.AssignmentStatus = N'Cancelled'
            )
            THEN N'Cancelled'

            ELSE project.ProjectStatus

        END

    FROM dbo.Project project
    INNER JOIN @AffectedProjects affected
        ON affected.ProjectID = project.ProjectID;

END;
GO


-- TRIGGER 2: PREVENT COMPLETED PAYMENT OVERPAYMENT

CREATE OR ALTER TRIGGER dbo.trg_Payment_ValidateCompletedAmount
ON dbo.Payment
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- Collect all affected assignments.
    -- This supports multi-row INSERT, UPDATE and DELETE.

    DECLARE @AffectedAssignments TABLE
    (
        AssignmentID INT PRIMARY KEY
    );

    INSERT INTO @AffectedAssignments(AssignmentID)

    SELECT AssignmentID
    FROM inserted

    UNION

    SELECT AssignmentID
    FROM deleted;


    -- Check completed payment totals against
    -- the agreed assignment amount.

    IF EXISTS
    (
        SELECT 1
        FROM @AffectedAssignments affected

        INNER JOIN dbo.Assignment a
            ON a.AssignmentID = affected.AssignmentID

        CROSS APPLY
        (
            SELECT
                SUM
                (
                    CASE
                        WHEN pay.PaymentStatus = N'Completed'
                        THEN pay.Amount
                        ELSE 0
                    END
                ) AS TotalCompleted
            FROM dbo.Payment pay
            WHERE pay.AssignmentID = a.AssignmentID
        ) paymentTotal

        WHERE ISNULL(paymentTotal.TotalCompleted, 0)
              > a.AgreedAmount
    )
    BEGIN
        ;THROW 51003,
        'Completed payments cannot exceed the agreed assignment amount.',
        1;
    END;

END;
GO


-- VERIFICATION: CHECK CREATED TRIGGERS

SELECT
    name AS TriggerName,
    OBJECT_NAME(parent_id) AS AttachedTable,
    is_disabled AS IsDisabled,
    create_date AS CreatedDate
FROM sys.triggers
WHERE name IN
(
    N'trg_Assignment_SyncProjectStatus',
    N'trg_Payment_ValidateCompletedAmount'
)
ORDER BY name;
GO

PRINT 'Trigger creation and verification script completed.';
GO

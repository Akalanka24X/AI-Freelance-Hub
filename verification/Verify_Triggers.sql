
/*
PROJECT: AI FREELANCE HUB
MILESTONE 10.2: TRIGGER FUNCTIONALITY TESTING
DATABASE: AI_Freelance_Hub

IMPORTANT:
All test transactions are rolled back.
Existing sample data will be preserved.
*/

USE AI_Freelance_Hub;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;


-- TEST 1: AUTOMATIC PROJECT STATUS UPDATE

PRINT 'TEST 1: Assignment status synchronization';

DECLARE @TestAssignmentID INT;
DECLARE @TestProjectID INT;
DECLARE @ActualProjectStatus NVARCHAR(20);

SELECT TOP (1)
    @TestAssignmentID = a.AssignmentID,
    @TestProjectID = p.ProjectID
FROM dbo.Assignment a
INNER JOIN dbo.Proposal pr
    ON pr.ProposalID = a.ProposalID
INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID
WHERE a.AssignmentStatus = N'Active'
ORDER BY a.AssignmentID;

IF @TestAssignmentID IS NULL
    THROW 51100, 'No active assignment available for testing.', 1;

BEGIN TRY

    BEGIN TRANSACTION;

    UPDATE dbo.Assignment
    SET AssignmentStatus = N'OnHold'
    WHERE AssignmentID = @TestAssignmentID;

    SELECT
        @ActualProjectStatus = ProjectStatus
    FROM dbo.Project
    WHERE ProjectID = @TestProjectID;

    IF @ActualProjectStatus <> N'OnHold'
        THROW 51101, 'TEST 1 FAILED: Project status was not updated.', 1;

    ROLLBACK TRANSACTION;

    PRINT 'PASS: Project status automatically changed to OnHold.';

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    THROW;

END CATCH;


-- Confirm original status restored

SELECT
    ProjectID,
    ProjectStatus AS StatusAfterRollback
FROM dbo.Project
WHERE ProjectID = @TestProjectID;


-- TEST 2: REJECT ASSIGNMENT FROM REJECTED PROPOSAL

PRINT 'TEST 2: Reject assignment from rejected proposal';

DECLARE @RejectedProposalID INT;
DECLARE @RejectedAmount DECIMAL(12,2);
DECLARE @RejectedAssignmentBlocked BIT = 0;

SELECT TOP (1)
    @RejectedProposalID = ProposalID,
    @RejectedAmount = ProposedAmount
FROM dbo.Proposal
WHERE ProposalStatus = N'Rejected'
AND NOT EXISTS
(
    SELECT 1
    FROM dbo.Assignment a
    WHERE a.ProposalID = dbo.Proposal.ProposalID
);

IF @RejectedProposalID IS NULL
    THROW 51102, 'No rejected proposal available for testing.', 1;

BEGIN TRY

    BEGIN TRANSACTION;

    INSERT INTO dbo.Assignment
    (
        ProposalID,
        AgreedAmount
    )
    VALUES
    (
        @RejectedProposalID,
        @RejectedAmount
    );

    ROLLBACK TRANSACTION;

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    IF ERROR_NUMBER() = 51001
        SET @RejectedAssignmentBlocked = 1;
    ELSE
        THROW;

END CATCH;

IF @RejectedAssignmentBlocked = 1
    PRINT 'PASS: Assignment from rejected proposal was blocked.';
ELSE
    THROW 51103, 'TEST 2 FAILED: Rejected proposal was accepted.', 1;


-- FIND AN ASSIGNMENT WITH AVAILABLE PAYMENT BALANCE

DECLARE @PaymentAssignmentID INT;
DECLARE @AgreedAmount DECIMAL(12,2);
DECLARE @CompletedAmount DECIMAL(12,2);

SELECT TOP (1)
    @PaymentAssignmentID = a.AssignmentID,
    @AgreedAmount = a.AgreedAmount,
    @CompletedAmount = ISNULL(t.TotalCompleted, 0)
FROM dbo.Assignment a
OUTER APPLY
(
    SELECT SUM(p.Amount) AS TotalCompleted
    FROM dbo.Payment p
    WHERE p.AssignmentID = a.AssignmentID
      AND p.PaymentStatus = N'Completed'
) t
WHERE a.AssignmentStatus = N'Active'
AND ISNULL(t.TotalCompleted, 0) + 1000 <= a.AgreedAmount
ORDER BY a.AssignmentID;

IF @PaymentAssignmentID IS NULL
    THROW 51104, 'No assignment with available payment balance found.', 1;


-- TEST 3: ALLOW A VALID COMPLETED PAYMENT

PRINT 'TEST 3: Allow valid completed payment';

BEGIN TRY

    BEGIN TRANSACTION;

    INSERT INTO dbo.Payment
    (
        AssignmentID,
        Amount,
        PaymentMethod,
        PaymentStatus,
        TransactionReference,
        Notes
    )
    VALUES
    (
        @PaymentAssignmentID,
        1000.00,
        N'Other',
        N'Completed',
        N'TRIGGER-ALLOW-' +
            CONVERT(NVARCHAR(36), NEWID()),
        N'Temporary trigger verification record'
    );

    PRINT 'PASS: Valid completed payment was accepted.';

    ROLLBACK TRANSACTION;

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    THROW;

END CATCH;


-- TEST 4: BLOCK AN EXCESSIVE COMPLETED PAYMENT

PRINT 'TEST 4: Prevent payment exceeding assignment fee';

DECLARE @OverpaymentBlocked BIT = 0;

DECLARE @ExcessAmount DECIMAL(12,2);

SET @ExcessAmount =
    @AgreedAmount - @CompletedAmount + 1.00;

BEGIN TRY

    BEGIN TRANSACTION;

    INSERT INTO dbo.Payment
    (
        AssignmentID,
        Amount,
        PaymentMethod,
        PaymentStatus,
        TransactionReference,
        Notes
    )
    VALUES
    (
        @PaymentAssignmentID,
        @ExcessAmount,
        N'Other',
        N'Completed',
        N'TRIGGER-OVERPAY-' +
            CONVERT(NVARCHAR(36), NEWID()),
        N'Temporary overpayment verification record'
    );

    ROLLBACK TRANSACTION;

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    IF ERROR_NUMBER() = 51003
        SET @OverpaymentBlocked = 1;
    ELSE
        THROW;

END CATCH;

IF @OverpaymentBlocked = 1
    PRINT 'PASS: Excessive completed payment was rejected.';
ELSE
    THROW 51105, 'TEST 4 FAILED: Excessive payment was accepted.', 1;


-- FINAL TRIGGER STATUS


SELECT
    name AS TriggerName,
    OBJECT_NAME(parent_id) AS AttachedTable,
    is_disabled AS IsDisabled
FROM sys.triggers
WHERE name IN
(
    N'trg_Assignment_SyncProjectStatus',
    N'trg_Payment_ValidateCompletedAmount'
)
ORDER BY name;

PRINT 'TRIGGER FUNCTIONALITY TESTING COMPLETED.';
GO

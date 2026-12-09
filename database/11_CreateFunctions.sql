
/*
PROJECT: AI FREELANCE HUB
MILESTONE 11: USER-DEFINED FUNCTIONS
DATABASE: AI_Freelance_Hub

FUNCTIONS:
1. fn_GetOutstandingAmount
2. fn_GetFreelancerAverageRating
*/

USE AI_Freelance_Hub;
GO


-- FUNCTION 1: CALCULATE OUTSTANDING AMOUNT

CREATE OR ALTER FUNCTION dbo.fn_GetOutstandingAmount
(
    @AssignmentID INT
)
RETURNS DECIMAL(12,2)
AS
BEGIN

    DECLARE @AgreedAmount DECIMAL(12,2);
    DECLARE @CompletedPayments DECIMAL(12,2);

    -- Retrieve the agreed assignment amount

    SELECT
        @AgreedAmount = AgreedAmount
    FROM dbo.Assignment
    WHERE AssignmentID = @AssignmentID;

    -- Return NULL if assignment does not exist

    IF @AgreedAmount IS NULL
        RETURN NULL;

    -- Calculate total completed payments

    SELECT
        @CompletedPayments = ISNULL(SUM(Amount), 0)
    FROM dbo.Payment
    WHERE AssignmentID = @AssignmentID
      AND PaymentStatus = N'Completed';

    -- Prevent negative outstanding amounts

    IF @CompletedPayments >= @AgreedAmount
        RETURN 0.00;

    -- Calculate remaining amount

    RETURN @AgreedAmount - @CompletedPayments;

END;
GO


PRINT 'Function 1 created successfully.';
GO


-- FUNCTION 2: CALCULATE FREELANCER AVERAGE RATING

CREATE OR ALTER FUNCTION dbo.fn_GetFreelancerAverageRating
(
    @FreelancerID INT
)
RETURNS DECIMAL(4,2)
AS
BEGIN

    DECLARE @AverageRating DECIMAL(4,2);

    -- Ensure the freelancer exists

    IF NOT EXISTS
    (
        SELECT 1
        FROM dbo.Freelancer
        WHERE FreelancerID = @FreelancerID
    )
        RETURN NULL;

    -- Calculate average rating received

    SELECT
        @AverageRating =
            CAST(AVG(CAST(Rating AS DECIMAL(5,2))) AS DECIMAL(4,2))
    FROM dbo.Review
    WHERE RevieweeUserID = @FreelancerID;

    -- NULL indicates no reviews received

    RETURN @AverageRating;

END;
GO


PRINT 'Function 2 created successfully.';
GO


-- VERIFY CREATED FUNCTIONS

SELECT
    name AS FunctionName,
    type_desc AS FunctionType,
    create_date AS CreatedDate
FROM sys.objects
WHERE object_id IN
(
    OBJECT_ID(N'dbo.fn_GetOutstandingAmount'),
    OBJECT_ID(N'dbo.fn_GetFreelancerAverageRating')
)
ORDER BY name;
GO

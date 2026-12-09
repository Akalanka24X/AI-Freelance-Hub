
USE AI_Freelance_Hub;
GO

SELECT
    name AS IndexName,
    OBJECT_NAME(object_id) AS TableName,
    is_unique AS IsUnique,
    filter_definition AS FilterCondition
FROM sys.indexes
WHERE name IN
(
    N'UX_Proposal_OneAcceptedPerProject',
    N'UX_Payment_TransactionReference'
);
GO

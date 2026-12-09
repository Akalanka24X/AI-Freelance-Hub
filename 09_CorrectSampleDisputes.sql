
USE AI_Freelance_Hub;
GO

-- Remove resolver assignment from unresolved disputes

UPDATE dbo.Dispute
SET ResolvedByUserID = NULL
WHERE DisputeStatus IN (N'Open', N'UnderReview');

-- Verify dispute records

SELECT
    DisputeStatus,
    COUNT(*) AS TotalDisputes,
    SUM(
        CASE
            WHEN DisputeStatus IN (N'Open', N'UnderReview')
                 AND ResolvedByUserID IS NULL
                THEN 1
            WHEN DisputeStatus IN (N'Resolved', N'Rejected', N'Closed')
                 AND ResolvedByUserID IS NOT NULL
                 AND ResolvedAt IS NOT NULL
                THEN 1
            ELSE 0
        END
    ) AS ValidDisputes
FROM dbo.Dispute
GROUP BY DisputeStatus
ORDER BY DisputeStatus;
GO

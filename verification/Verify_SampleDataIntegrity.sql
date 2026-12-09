
/*
PROJECT: AI FREELANCE HUB
Object 9: SAMPLE DATA INTEGRITY TESTING
PURPOSE: VERIFY RECORD COUNTS AND BUSINESS RULES
*/

USE AI_Freelance_Hub;
GO

-- 1. VERIFY RECORD COUNTS IN ALL 17 TABLES

CREATE TABLE #TableCounts
(
    TableName NVARCHAR(100),
    RecordCount BIGINT
);

INSERT INTO #TableCounts
SELECT N'UserAccount', COUNT_BIG(*) FROM dbo.UserAccount
UNION ALL
SELECT N'Freelancer', COUNT_BIG(*) FROM dbo.Freelancer
UNION ALL
SELECT N'Client', COUNT_BIG(*) FROM dbo.Client
UNION ALL
SELECT N'AISkill', COUNT_BIG(*) FROM dbo.AISkill
UNION ALL
SELECT N'FreelancerSkill', COUNT_BIG(*) FROM dbo.FreelancerSkill
UNION ALL
SELECT N'AIService', COUNT_BIG(*) FROM dbo.AIService
UNION ALL
SELECT N'FreelancerService', COUNT_BIG(*) FROM dbo.FreelancerService
UNION ALL
SELECT N'Project', COUNT_BIG(*) FROM dbo.Project
UNION ALL
SELECT N'ProjectService', COUNT_BIG(*) FROM dbo.ProjectService
UNION ALL
SELECT N'ProjectRequirement', COUNT_BIG(*) FROM dbo.ProjectRequirement
UNION ALL
SELECT N'ProjectRequiredSkill', COUNT_BIG(*) FROM dbo.ProjectRequiredSkill
UNION ALL
SELECT N'Proposal', COUNT_BIG(*) FROM dbo.Proposal
UNION ALL
SELECT N'Assignment', COUNT_BIG(*) FROM dbo.Assignment
UNION ALL
SELECT N'ProjectUpdate', COUNT_BIG(*) FROM dbo.ProjectUpdate
UNION ALL
SELECT N'Payment', COUNT_BIG(*) FROM dbo.Payment
UNION ALL
SELECT N'Review', COUNT_BIG(*) FROM dbo.Review
UNION ALL
SELECT N'Dispute', COUNT_BIG(*) FROM dbo.Dispute;

SELECT
    TableName,
    RecordCount,
    CASE
        WHEN RecordCount >= 10 THEN N'PASS'
        ELSE N'FAIL'
    END AS VerificationStatus
FROM #TableCounts
ORDER BY TableName;

-- Total sample records

SELECT
    SUM(RecordCount) AS TotalSampleRecords
FROM #TableCounts;


-- 2. VERIFY DATABASE BUSINESS RULES

SELECT
    N'Tables with fewer than 10 records' AS TestName,
    COUNT_BIG(*) AS IssueCount
FROM #TableCounts
WHERE RecordCount < 10

UNION ALL

-- Only one proposal can be accepted per project

SELECT
    N'Multiple accepted proposals per project',
    COUNT_BIG(*)
FROM
(
    SELECT ProjectID
    FROM dbo.Proposal
    WHERE ProposalStatus = N'Accepted'
    GROUP BY ProjectID
    HAVING COUNT(*) > 1
) AS A

UNION ALL

-- Assignments must originate from accepted proposals

SELECT
    N'Assignments from non-accepted proposals',
    COUNT_BIG(*)
FROM dbo.Assignment a
INNER JOIN dbo.Proposal p
    ON p.ProposalID = a.ProposalID
WHERE p.ProposalStatus <> N'Accepted'

UNION ALL

-- Every accepted proposal should have an assignment

SELECT
    N'Accepted proposals without assignments',
    COUNT_BIG(*)
FROM dbo.Proposal p
LEFT JOIN dbo.Assignment a
    ON a.ProposalID = p.ProposalID
WHERE p.ProposalStatus = N'Accepted'
AND a.AssignmentID IS NULL

UNION ALL

-- One assignment per project

SELECT
    N'Projects with multiple assignments',
    COUNT_BIG(*)
FROM
(
    SELECT p.ProjectID
    FROM dbo.Project p
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID
    GROUP BY p.ProjectID
    HAVING COUNT(*) > 1
) AS B

UNION ALL

-- Completed payments cannot exceed agreed amount

SELECT
    N'Assignments with excessive completed payments',
    COUNT_BIG(*)
FROM dbo.Assignment a
INNER JOIN dbo.Payment p
    ON p.AssignmentID = a.AssignmentID
GROUP BY a.AssignmentID, a.AgreedAmount
HAVING SUM(
    CASE WHEN p.PaymentStatus = N'Completed'
         THEN p.Amount ELSE 0 END
) > a.AgreedAmount

UNION ALL

-- Reviews must involve actual assignment participants
-- and completed assignments

SELECT
    N'Invalid review participants or assignment status',
    COUNT_BIG(*)
FROM dbo.Review r
INNER JOIN dbo.Assignment a
    ON a.AssignmentID = r.AssignmentID
INNER JOIN dbo.Proposal pr
    ON pr.ProposalID = a.ProposalID
INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID
WHERE
    a.AssignmentStatus <> N'Completed'
    OR NOT
    (
        (r.ReviewerUserID = p.ClientID
         AND r.RevieweeUserID = pr.FreelancerID)
        OR
        (r.ReviewerUserID = pr.FreelancerID
         AND r.RevieweeUserID = p.ClientID)
    )

UNION ALL

-- Progress update authors must be project participants

SELECT
    N'Invalid project update authors',
    COUNT_BIG(*)
FROM dbo.ProjectUpdate pu
INNER JOIN dbo.Assignment a
    ON a.AssignmentID = pu.AssignmentID
INNER JOIN dbo.Proposal pr
    ON pr.ProposalID = a.ProposalID
INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID
WHERE pu.UpdatedByUserID NOT IN
      (p.ClientID, pr.FreelancerID)

UNION ALL

-- Dispute raisers must be project participants

SELECT
    N'Invalid dispute raisers',
    COUNT_BIG(*)
FROM dbo.Dispute d
INNER JOIN dbo.Assignment a
    ON a.AssignmentID = d.AssignmentID
INNER JOIN dbo.Proposal pr
    ON pr.ProposalID = a.ProposalID
INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID
WHERE d.RaisedByUserID NOT IN
      (p.ClientID, pr.FreelancerID)

UNION ALL

-- Only administrators can resolve disputes

SELECT
    N'Invalid dispute resolvers',
    COUNT_BIG(*)
FROM dbo.Dispute d
LEFT JOIN dbo.UserAccount u
    ON u.UserID = d.ResolvedByUserID
WHERE d.ResolvedByUserID IS NOT NULL
AND (u.UserID IS NULL OR u.Role <> N'Administrator')

UNION ALL

-- Unresolved disputes must not have resolution details

SELECT
    N'Unresolved disputes with resolver or resolved date',
    COUNT_BIG(*)
FROM dbo.Dispute
WHERE DisputeStatus IN (N'Open', N'UnderReview')
AND
(
    ResolvedByUserID IS NOT NULL
    OR ResolvedAt IS NOT NULL
)

UNION ALL

-- Resolved disputes require complete resolution information

SELECT
    N'Resolved disputes missing resolution information',
    COUNT_BIG(*)
FROM dbo.Dispute
WHERE DisputeStatus IN (N'Resolved', N'Rejected', N'Closed')
AND
(
    ResolvedByUserID IS NULL
    OR ResolvedAt IS NULL
    OR Resolution IS NULL
    OR LEN(LTRIM(RTRIM(Resolution))) = 0
);

GO

-- 3. VERIFY FOREIGN KEY AND CHECK CONSTRAINT STATUS

SELECT
    N'Foreign keys disabled or untrusted' AS TestName,
    COUNT(*) AS IssueCount
FROM sys.foreign_keys
WHERE is_disabled = 1 OR is_not_trusted = 1

UNION ALL

SELECT
    N'CHECK constraints disabled or untrusted',
    COUNT(*)
FROM sys.check_constraints
WHERE is_disabled = 1 OR is_not_trusted = 1;


-- 4. VERIFY ALL DATABASE CONSTRAINTS

DBCC CHECKCONSTRAINTS
WITH ALL_CONSTRAINTS, ALL_ERRORMSGS;

GO

-- 5. CLEAN UP TEMPORARY TABLE

DROP TABLE #TableCounts;
GO

PRINT 'DATABASE INTEGRITY VERIFICATION COMPLETED.';
GO

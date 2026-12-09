
USE AI_Freelance_Hub;
GO

-- ================================================
-- TEST 1: OUTSTANDING PAYMENT CALCULATION
-- ================================================

SELECT
    a.AssignmentID,
    p.ProjectTitle,
    a.AgreedAmount,

    ISNULL(
        (
            SELECT SUM(pay.Amount)
            FROM dbo.Payment pay
            WHERE pay.AssignmentID = a.AssignmentID
            AND pay.PaymentStatus = N'Completed'
        ), 0
    ) AS TotalCompletedPayments,

    dbo.fn_GetOutstandingAmount(a.AssignmentID)
        AS OutstandingAmount

FROM dbo.Assignment a
INNER JOIN dbo.Proposal pr
    ON pr.ProposalID = a.ProposalID
INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID
ORDER BY a.AssignmentID;
GO


-- ================================================
-- TEST 2: FREELANCER AVERAGE RATINGS
-- ================================================

SELECT
    f.FreelancerID,
    u.FullName AS FreelancerName,

    dbo.fn_GetFreelancerAverageRating(f.FreelancerID)
        AS AverageRating,

    COUNT(r.ReviewID) AS TotalReviews

FROM dbo.Freelancer f

INNER JOIN dbo.UserAccount u
    ON u.UserID = f.FreelancerID

LEFT JOIN dbo.Review r
    ON r.RevieweeUserID = f.FreelancerID

GROUP BY
    f.FreelancerID,
    u.FullName

ORDER BY f.FreelancerID;
GO

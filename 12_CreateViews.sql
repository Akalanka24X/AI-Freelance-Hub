
/*
PROJECT: AI FREELANCE HUB
MILESTONE 12: DATABASE VIEWS
DATABASE: AI_Freelance_Hub

VIEWS:
1. vw_FreelancerProjectSummary
2. vw_ClientProjectPaymentSummary
*/

USE AI_Freelance_Hub;
GO


-- VIEW 1: FREELANCER PROJECT SUMMARY

CREATE OR ALTER VIEW dbo.vw_FreelancerProjectSummary
AS

WITH CompletedPaymentTotals AS
(
    SELECT
        AssignmentID,
        SUM(Amount) AS TotalCompletedPayments
    FROM dbo.Payment
    WHERE PaymentStatus = N'Completed'
    GROUP BY AssignmentID
)

SELECT

    -- Freelancer information
    f.FreelancerID,
    freelancerUser.FullName AS FreelancerName,
    freelancerUser.Email AS FreelancerEmail,
    f.ProfessionalTitle,
    f.AvailabilityStatus,

    -- Project information
    p.ProjectID,
    p.ProjectTitle,
    clientUser.FullName AS ClientName,
    p.ProjectStatus,

    -- Proposal information
    pr.ProposalID,
    pr.ProposedAmount,
    pr.ProposalStatus,
    pr.SubmittedAt,

    -- Assignment information
    a.AssignmentID,
    a.AgreedAmount,
    a.AssignmentStatus,

    -- Financial information
    ISNULL(
        payment.TotalCompletedPayments,
        CAST(0 AS DECIMAL(12,2))
    ) AS TotalCompletedPayments,

    dbo.fn_GetOutstandingAmount(a.AssignmentID)
        AS OutstandingAmount,

    -- Freelancer rating
    dbo.fn_GetFreelancerAverageRating(f.FreelancerID)
        AS AverageRating

FROM dbo.Proposal pr

INNER JOIN dbo.Freelancer f
    ON f.FreelancerID = pr.FreelancerID

INNER JOIN dbo.UserAccount freelancerUser
    ON freelancerUser.UserID = f.FreelancerID

INNER JOIN dbo.Project p
    ON p.ProjectID = pr.ProjectID

INNER JOIN dbo.Client c
    ON c.ClientID = p.ClientID

INNER JOIN dbo.UserAccount clientUser
    ON clientUser.UserID = c.ClientID

LEFT JOIN dbo.Assignment a
    ON a.ProposalID = pr.ProposalID

LEFT JOIN CompletedPaymentTotals payment
    ON payment.AssignmentID = a.AssignmentID;
GO


-- VIEW 2: CLIENT PROJECT AND PAYMENT SUMMARY

CREATE OR ALTER VIEW dbo.vw_ClientProjectPaymentSummary
AS

WITH ProposalSummary AS
(
    SELECT
        ProjectID,

        COUNT(*) AS TotalProposals,

        SUM(CASE
            WHEN ProposalStatus = N'Accepted'
            THEN 1 ELSE 0
        END) AS AcceptedProposals,

        SUM(CASE
            WHEN ProposalStatus = N'Rejected'
            THEN 1 ELSE 0
        END) AS RejectedProposals,

        SUM(CASE
            WHEN ProposalStatus = N'Pending'
            THEN 1 ELSE 0
        END) AS PendingProposals

    FROM dbo.Proposal
    GROUP BY ProjectID
),

PaymentSummary AS
(
    SELECT
        AssignmentID,

        SUM(CASE
            WHEN PaymentStatus = N'Completed'
            THEN Amount ELSE 0
        END) AS CompletedPayments,

        SUM(CASE
            WHEN PaymentStatus = N'Pending'
            THEN Amount ELSE 0
        END) AS PendingPayments

    FROM dbo.Payment
    GROUP BY AssignmentID
)

SELECT

    -- Client information
    c.ClientID,
    clientUser.FullName AS ClientName,
    clientUser.Email AS ClientEmail,
    c.ClientType,
    c.OrganizationName,

    -- Project information
    p.ProjectID,
    p.ProjectTitle,
    p.ProjectStatus,
    p.BudgetMin,
    p.BudgetMax,
    p.CurrencyCode,
    p.Deadline,
    p.PublishedAt,

    -- Proposal statistics
    ISNULL(ps.TotalProposals, 0)
        AS TotalProposals,

    ISNULL(ps.AcceptedProposals, 0)
        AS AcceptedProposals,

    ISNULL(ps.RejectedProposals, 0)
        AS RejectedProposals,

    ISNULL(ps.PendingProposals, 0)
        AS PendingProposals,

    -- Selected freelancer
    acceptedProposal.ProposalID AS AcceptedProposalID,
    freelancerUser.FullName AS SelectedFreelancer,

    -- Assignment information
    a.AssignmentID,
    a.AssignmentStatus,
    a.AgreedAmount,

    -- Payment information
    ISNULL(
        pay.CompletedPayments,
        CAST(0 AS DECIMAL(12,2))
    ) AS TotalCompletedPayments,

    ISNULL(
        pay.PendingPayments,
        CAST(0 AS DECIMAL(12,2))
    ) AS TotalPendingPayments,

    -- Remaining amount
    CASE
        WHEN a.AssignmentID IS NOT NULL
        THEN dbo.fn_GetOutstandingAmount(a.AssignmentID)
        ELSE NULL
    END AS OutstandingAmount

FROM dbo.Project p

INNER JOIN dbo.Client c
    ON c.ClientID = p.ClientID

INNER JOIN dbo.UserAccount clientUser
    ON clientUser.UserID = c.ClientID

LEFT JOIN ProposalSummary ps
    ON ps.ProjectID = p.ProjectID

LEFT JOIN dbo.Proposal acceptedProposal
    ON acceptedProposal.ProjectID = p.ProjectID
   AND acceptedProposal.ProposalStatus = N'Accepted'

LEFT JOIN dbo.UserAccount freelancerUser
    ON freelancerUser.UserID = acceptedProposal.FreelancerID

LEFT JOIN dbo.Assignment a
    ON a.ProposalID = acceptedProposal.ProposalID

LEFT JOIN PaymentSummary pay
    ON pay.AssignmentID = a.AssignmentID;
GO


PRINT 'Both database views created or updated successfully.';
GO


-- VERIFY CREATED VIEWS

SELECT
    name AS ViewName,
    type_desc AS ObjectType,
    create_date AS CreatedDate
FROM sys.views
WHERE name IN
(
    N'vw_FreelancerProjectSummary',
    N'vw_ClientProjectPaymentSummary'
)
ORDER BY name;
GO

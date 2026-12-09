USE AI_Freelance_Hub;
GO

SELECT
    'vw_FreelancerProjectSummary' AS ViewName,
    COUNT(*) AS TotalRecords
FROM dbo.vw_FreelancerProjectSummary

UNION ALL

SELECT
    'vw_ClientProjectPaymentSummary',
    COUNT(*)
FROM dbo.vw_ClientProjectPaymentSummary;
GO
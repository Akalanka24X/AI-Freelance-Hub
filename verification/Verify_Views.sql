
USE AI_Freelance_Hub;
GO

-- TEST 1: FREELANCER PROJECT SUMMARY

SELECT *
FROM dbo.vw_FreelancerProjectSummary
ORDER BY FreelancerID, ProjectID;
GO

-- Count freelancer proposal records

SELECT
    COUNT(*) AS TotalFreelancerProjectRecords
FROM dbo.vw_FreelancerProjectSummary;
GO


-- TEST 2: CLIENT PROJECT PAYMENT SUMMARY

SELECT *
FROM dbo.vw_ClientProjectPaymentSummary
ORDER BY ProjectID;
GO

-- Count client project records

SELECT
    COUNT(*) AS TotalClientProjectRecords
FROM dbo.vw_ClientProjectPaymentSummary;
GO


-- TEST 3: VERIFY VIEW OBJECTS

SELECT
    name AS ViewName,
    OBJECTPROPERTYEX(object_id, 'IsView') AS IsView
FROM sys.views
WHERE name IN
(
    N'vw_FreelancerProjectSummary',
    N'vw_ClientProjectPaymentSummary'
);
GO

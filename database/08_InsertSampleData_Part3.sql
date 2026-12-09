
/*
PROJECT: AI FREELANCE HUB
Object 8: SAMPLE DATA PART 3
PROPOSALS, ASSIGNMENTS, UPDATES, PAYMENTS,
REVIEWS AND DISPUTES
DATABASE: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO

SET XACT_ABORT ON;

BEGIN TRY

    BEGIN TRANSACTION;

    -- 1. PROPOSALS (20 RECORDS)

    DECLARE @ProposalData TABLE
    (
        ProjectTitle NVARCHAR(150),
        FreelancerEmail NVARCHAR(254),
        CoverLetter NVARCHAR(2000),
        ProposedAmount DECIMAL(12,2),
        DurationDays INT,
        ProposalStatus NVARCHAR(20)
    );

    INSERT INTO @ProposalData VALUES

    (N'Customer Support AI Chatbot',
     N'freelancer07@aifreelance.test',
     N'I can develop an intelligent conversational assistant using generative AI and Python.',
     100000, 25, N'Accepted'),

    (N'Customer Support AI Chatbot',
     N'freelancer02@aifreelance.test',
     N'I can develop the Python backend and integrate chatbot functionality.',
     110000, 30, N'Rejected'),

    (N'Sales Forecasting System',
     N'freelancer01@aifreelance.test',
     N'I have experience developing predictive models using Python and machine learning.',
     130000, 30, N'Accepted'),

    (N'Sales Forecasting System',
     N'freelancer08@aifreelance.test',
     N'I can develop a forecasting model and analyse historical sales information.',
     140000, 35, N'Rejected'),

    (N'Smart Document Classification',
     N'freelancer04@aifreelance.test',
     N'I specialize in NLP solutions and automated document processing.',
     115000, 28, N'Accepted'),

    (N'Smart Document Classification',
     N'freelancer03@aifreelance.test',
     N'I can develop a deep learning-based document classification prototype.',
     120000, 32, N'Rejected'),

    (N'Product Recommendation Engine',
     N'freelancer08@aifreelance.test',
     N'I can build a personalized recommendation system using machine learning.',
     150000, 32, N'Accepted'),

    (N'Product Recommendation Engine',
     N'freelancer01@aifreelance.test',
     N'I can develop a predictive recommendation solution using customer data.',
     160000, 35, N'Rejected'),

    (N'Medical Image Classification Prototype',
     N'freelancer05@aifreelance.test',
     N'I have computer vision experience and can build an image classification prototype.',
     180000, 35, N'Accepted'),

    (N'Medical Image Classification Prototype',
     N'freelancer03@aifreelance.test',
     N'I can develop and evaluate a neural network-based image classification model.',
     190000, 40, N'Rejected'),

    (N'AI Learning Assistant',
     N'freelancer07@aifreelance.test',
     N'I can build a generative AI learning assistant with an interactive interface.',
     125000, 30, N'Accepted'),

    (N'AI Learning Assistant',
     N'freelancer10@aifreelance.test',
     N'I can develop an AI-supported educational automation solution.',
     130000, 35, N'Rejected'),

    (N'Energy Consumption Forecasting',
     N'freelancer06@aifreelance.test',
     N'I can analyse historical energy data and develop forecasting reports.',
     110000, 25, N'Accepted'),

    (N'Energy Consumption Forecasting',
     N'freelancer02@aifreelance.test',
     N'I can develop a Python forecasting application with database integration.',
     115000, 30, N'Rejected'),

    (N'Financial Fraud Detection System',
     N'freelancer01@aifreelance.test',
     N'I can implement machine learning models for suspicious transaction detection.',
     200000, 40, N'Accepted'),

    (N'Financial Fraud Detection System',
     N'freelancer08@aifreelance.test',
     N'I can analyse financial datasets and develop anomaly detection models.',
     210000, 45, N'Rejected'),

    (N'Sinhala English Sentiment Analysis',
     N'freelancer04@aifreelance.test',
     N'I can develop NLP models for Sinhala and English sentiment classification.',
     90000, 28, N'Accepted'),

    (N'Sinhala English Sentiment Analysis',
     N'freelancer07@aifreelance.test',
     N'I can integrate language processing and generative AI capabilities.',
     95000, 32, N'Rejected'),

    (N'Intelligent Invoice Data Extraction',
     N'freelancer02@aifreelance.test',
     N'I can build a Python-based document data extraction and processing application.',
     100000, 25, N'Accepted'),

    (N'Intelligent Invoice Data Extraction',
     N'freelancer06@aifreelance.test',
     N'I can develop an invoice analysis and business reporting solution.',
     105000, 30, N'Rejected');


    INSERT INTO dbo.Proposal
    (
        ProjectID,
        FreelancerID,
        CoverLetter,
        ProposedAmount,
        EstimatedDurationDays,
        ProposalStatus
    )
    SELECT
        p.ProjectID,
        u.UserID,
        v.CoverLetter,
        v.ProposedAmount,
        v.DurationDays,
        v.ProposalStatus
    FROM @ProposalData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.FreelancerEmail
       AND u.Role = N'Freelancer'
    INNER JOIN dbo.Freelancer f
        ON f.FreelancerID = u.UserID
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Proposal existing
        WHERE existing.ProjectID = p.ProjectID
          AND existing.FreelancerID = u.UserID
    );

    PRINT 'Proposal records processed.';


    -- 2. ASSIGNMENTS (10 RECORDS)
    -- Five completed and five active

    DECLARE @AssignmentData TABLE
    (
        ProjectTitle NVARCHAR(150),
        StartDate DATE,
        ExpectedEndDate DATE,
        ActualEndDate DATE NULL,
        AssignmentStatus NVARCHAR(20)
    );

    INSERT INTO @AssignmentData VALUES

    (N'Customer Support AI Chatbot',
     '2026-11-20', '2026-12-02', '2026-12-01', N'Completed'),

    (N'Sales Forecasting System',
     '2026-11-21', '2026-12-03', '2026-12-02', N'Completed'),

    (N'Smart Document Classification',
     '2026-11-22', '2026-12-05', '2026-12-04', N'Completed'),

    (N'Product Recommendation Engine',
     '2026-11-23', '2026-12-07', '2026-12-03', N'Completed'),

    (N'Medical Image Classification Prototype',
     '2026-11-24', '2026-12-08', '2026-12-04', N'Completed'),

    (N'AI Learning Assistant',
     '2026-12-02', '2027-01-10', NULL, N'Active'),

    (N'Energy Consumption Forecasting',
     '2026-12-02', '2027-01-15', NULL, N'Active'),

    (N'Financial Fraud Detection System',
     '2026-12-03', '2027-02-01', NULL, N'Active'),

    (N'Sinhala English Sentiment Analysis',
     '2026-12-03', '2027-02-05', NULL, N'Active'),

    (N'Intelligent Invoice Data Extraction',
     '2026-12-04', '2027-02-10', NULL, N'Active');


    INSERT INTO dbo.Assignment
    (
        ProposalID,
        AgreedAmount,
        StartDate,
        ExpectedEndDate,
        ActualEndDate,
        AssignmentStatus
    )
    SELECT
        pr.ProposalID,
        pr.ProposedAmount,
        v.StartDate,
        v.ExpectedEndDate,
        v.ActualEndDate,
        v.AssignmentStatus
    FROM @AssignmentData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Assignment a
        WHERE a.ProposalID = pr.ProposalID
    );

    PRINT 'Assignment records processed.';


    -- 3. PROJECT STATUS UPDATES
    -- Five completed and five in progress

    UPDATE p
    SET ProjectStatus =
        CASE
            WHEN a.AssignmentStatus = N'Completed'
                THEN N'Completed'
            ELSE N'InProgress'
        END
    FROM dbo.Project p
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID;

    PRINT 'Project statuses synchronized with assignments.';


    -- 4. PROJECT UPDATES (20 RECORDS)
    -- Two updates per assignment

    DECLARE @UpdateData TABLE
    (
        ProjectTitle NVARCHAR(150),
        UserEmail NVARCHAR(254),
        UpdateTitle NVARCHAR(150),
        UpdateDescription NVARCHAR(1000),
        ProgressPercentage TINYINT,
        UpdateDate DATETIME2(0)
    );

    INSERT INTO @UpdateData VALUES

    -- Completed project 1
    (N'Customer Support AI Chatbot',
     N'freelancer07@aifreelance.test',
     N'Chatbot development completed',
     N'Conversational AI functionality has been implemented and tested.',
     70, '2026-11-27T10:00:00'),

    (N'Customer Support AI Chatbot',
     N'client01@aifreelance.test',
     N'Final chatbot verification',
     N'Client reviewed the final demonstration and confirmed completion.',
     100, '2026-12-01T14:00:00'),

    -- Completed project 2
    (N'Sales Forecasting System',
     N'freelancer01@aifreelance.test',
     N'Forecast model implementation',
     N'Machine learning forecasting model has been developed.',
     65, '2026-11-28T10:00:00'),

    (N'Sales Forecasting System',
     N'client02@aifreelance.test',
     N'Forecast validation completed',
     N'Forecast outputs have been reviewed and accepted.',
     100, '2026-12-02T14:00:00'),

    -- Completed project 3
    (N'Smart Document Classification',
     N'freelancer04@aifreelance.test',
     N'NLP processing implementation',
     N'Document text processing and classification features completed.',
     75, '2026-11-29T10:00:00'),

    (N'Smart Document Classification',
     N'client03@aifreelance.test',
     N'Classification prototype approved',
     N'The client approved the completed prototype.',
     100, '2026-12-04T14:00:00'),

    -- Completed project 4
    (N'Product Recommendation Engine',
     N'freelancer08@aifreelance.test',
     N'Recommendation model development',
     N'The recommendation model has been trained and evaluated.',
     80, '2026-11-29T11:00:00'),

    (N'Product Recommendation Engine',
     N'client04@aifreelance.test',
     N'Recommendation engine completed',
     N'Personalized product recommendations were demonstrated.',
     100, '2026-12-03T15:00:00'),

    -- Completed project 5
    (N'Medical Image Classification Prototype',
     N'freelancer05@aifreelance.test',
     N'Image classification development',
     N'Computer vision model implementation completed.',
     70, '2026-11-30T09:00:00'),

    (N'Medical Image Classification Prototype',
     N'client05@aifreelance.test',
     N'Prototype testing completed',
     N'The demonstration and evaluation results were reviewed.',
     100, '2026-12-04T16:00:00'),

    -- Active project 6
    (N'AI Learning Assistant',
     N'freelancer07@aifreelance.test',
     N'AI assistant initial development',
     N'Initial conversational functionality is being developed.',
     25, '2026-12-03T10:00:00'),

    (N'AI Learning Assistant',
     N'client06@aifreelance.test',
     N'Learning material review',
     N'Client reviewed the initial assistant workflow.',
     45, '2026-12-04T14:00:00'),

    -- Active project 7
    (N'Energy Consumption Forecasting',
     N'freelancer06@aifreelance.test',
     N'Historical data analysis',
     N'Historical energy data has been collected and analysed.',
     30, '2026-12-03T09:30:00'),

    (N'Energy Consumption Forecasting',
     N'client07@aifreelance.test',
     N'Forecasting requirements review',
     N'Client reviewed the initial forecasting approach.',
     50, '2026-12-04T15:00:00'),

    -- Active project 8
    (N'Financial Fraud Detection System',
     N'freelancer01@aifreelance.test',
     N'Transaction data preparation',
     N'Initial transaction data preparation and analysis completed.',
     20, '2026-12-03T10:30:00'),

    (N'Financial Fraud Detection System',
     N'client08@aifreelance.test',
     N'Fraud detection model planning',
     N'Client reviewed the proposed detection methodology.',
     40, '2026-12-04T15:30:00'),

    -- Active project 9
    (N'Sinhala English Sentiment Analysis',
     N'freelancer04@aifreelance.test',
     N'Multilingual text processing',
     N'Sinhala and English sample data is being prepared.',
     25, '2026-12-03T11:00:00'),

    (N'Sinhala English Sentiment Analysis',
     N'client09@aifreelance.test',
     N'Sentiment category review',
     N'Initial sentiment categories were reviewed.',
     50, '2026-12-04T16:00:00'),

    -- Active project 10
    (N'Intelligent Invoice Data Extraction',
     N'freelancer02@aifreelance.test',
     N'Invoice extraction development',
     N'Initial invoice processing and field extraction are in progress.',
     20, '2026-12-04T09:00:00'),

    (N'Intelligent Invoice Data Extraction',
     N'client10@aifreelance.test',
     N'Invoice field validation',
     N'Client reviewed the required invoice data fields.',
     35, '2026-12-04T16:30:00');


    INSERT INTO dbo.ProjectUpdate
    (
        AssignmentID,
        UpdatedByUserID,
        UpdateTitle,
        UpdateDescription,
        ProgressPercentage,
        UpdateDate
    )
    SELECT
        a.AssignmentID,
        u.UserID,
        v.UpdateTitle,
        v.UpdateDescription,
        v.ProgressPercentage,
        v.UpdateDate
    FROM @UpdateData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.UserEmail
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.ProjectUpdate pu
        WHERE pu.AssignmentID = a.AssignmentID
          AND pu.UpdateTitle = v.UpdateTitle
    );

    PRINT 'ProjectUpdate records processed.';


    -- 5. PAYMENTS (20 RECORDS)
    -- Five completed assignments have two completed
    -- instalments each.
    -- Five active assignments have one completed
    -- and one pending instalment each.

    DECLARE @PaymentData TABLE
    (
        ProjectTitle NVARCHAR(150),
        Amount DECIMAL(12,2),
        PaymentMethod NVARCHAR(30),
        PaymentStatus NVARCHAR(20),
        TransactionReference NVARCHAR(100),
        PaymentDate DATETIME2(0),
        Notes NVARCHAR(500)
    );

    INSERT INTO @PaymentData VALUES

    -- Project 1: total 100,000
    (N'Customer Support AI Chatbot', 40000, N'BankTransfer',
     N'Completed', N'AIH-TXN-001-A', '2026-11-28T10:00:00',
     N'First completed instalment.'),

    (N'Customer Support AI Chatbot', 60000, N'BankTransfer',
     N'Completed', N'AIH-TXN-001-B', '2026-12-01T10:00:00',
     N'Final completed instalment.'),

    -- Project 2: total 130,000
    (N'Sales Forecasting System', 52000, N'Card',
     N'Completed', N'AIH-TXN-002-A', '2026-11-29T10:00:00',
     N'First completed instalment.'),

    (N'Sales Forecasting System', 78000, N'Card',
     N'Completed', N'AIH-TXN-002-B', '2026-12-02T10:00:00',
     N'Final completed instalment.'),

    -- Project 3: total 115,000
    (N'Smart Document Classification', 46000, N'BankTransfer',
     N'Completed', N'AIH-TXN-003-A', '2026-11-30T10:00:00',
     N'First completed instalment.'),

    (N'Smart Document Classification', 69000, N'BankTransfer',
     N'Completed', N'AIH-TXN-003-B', '2026-12-04T10:00:00',
     N'Final completed instalment.'),

    -- Project 4: total 150,000
    (N'Product Recommendation Engine', 60000, N'PayPal',
     N'Completed', N'AIH-TXN-004-A', '2026-11-29T11:00:00',
     N'First completed instalment.'),

    (N'Product Recommendation Engine', 90000, N'PayPal',
     N'Completed', N'AIH-TXN-004-B', '2026-12-03T11:00:00',
     N'Final completed instalment.'),

    -- Project 5: total 180,000
    (N'Medical Image Classification Prototype', 72000, N'BankTransfer',
     N'Completed', N'AIH-TXN-005-A', '2026-11-30T12:00:00',
     N'First completed instalment.'),

    (N'Medical Image Classification Prototype', 108000, N'BankTransfer',
     N'Completed', N'AIH-TXN-005-B', '2026-12-04T12:00:00',
     N'Final completed instalment.'),

    -- Project 6: total 125,000; partial payments
    (N'AI Learning Assistant', 37500, N'Card',
     N'Completed', N'AIH-TXN-006-A', '2026-12-03T10:00:00',
     N'Initial completed instalment.'),

    (N'AI Learning Assistant', 25000, N'Card',
     N'Pending', N'AIH-TXN-006-B', '2026-12-04T10:00:00',
     N'Second instalment awaiting confirmation.'),

    -- Project 7: total 110,000
    (N'Energy Consumption Forecasting', 33000, N'BankTransfer',
     N'Completed', N'AIH-TXN-007-A', '2026-12-03T11:00:00',
     N'Initial completed instalment.'),

    (N'Energy Consumption Forecasting', 22000, N'BankTransfer',
     N'Pending', N'AIH-TXN-007-B', '2026-12-04T11:00:00',
     N'Second instalment awaiting confirmation.'),

    -- Project 8: total 200,000
    (N'Financial Fraud Detection System', 60000, N'Card',
     N'Completed', N'AIH-TXN-008-A', '2026-12-04T09:00:00',
     N'Initial completed instalment.'),

    (N'Financial Fraud Detection System', 40000, N'Card',
     N'Pending', N'AIH-TXN-008-B', '2026-12-04T14:00:00',
     N'Second instalment awaiting confirmation.'),

    -- Project 9: total 90,000
    (N'Sinhala English Sentiment Analysis', 27000, N'PayPal',
     N'Completed', N'AIH-TXN-009-A', '2026-12-04T10:00:00',
     N'Initial completed instalment.'),

    (N'Sinhala English Sentiment Analysis', 18000, N'PayPal',
     N'Pending', N'AIH-TXN-009-B', '2026-12-04T15:00:00',
     N'Second instalment awaiting confirmation.'),

    -- Project 10: total 100,000
    (N'Intelligent Invoice Data Extraction', 30000, N'BankTransfer',
     N'Completed', N'AIH-TXN-010-A', '2026-12-04T11:00:00',
     N'Initial completed instalment.'),

    (N'Intelligent Invoice Data Extraction', 20000, N'BankTransfer',
     N'Pending', N'AIH-TXN-010-B', '2026-12-04T16:00:00',
     N'Second instalment awaiting confirmation.');


    INSERT INTO dbo.Payment
    (
        AssignmentID,
        Amount,
        PaymentDate,
        PaymentMethod,
        PaymentStatus,
        TransactionReference,
        Notes
    )
    SELECT
        a.AssignmentID,
        v.Amount,
        v.PaymentDate,
        v.PaymentMethod,
        v.PaymentStatus,
        v.TransactionReference,
        v.Notes
    FROM @PaymentData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Payment existing
        WHERE existing.TransactionReference = v.TransactionReference
    );

    PRINT 'Payment records processed.';


    -- 6. REVIEWS (10 RECORDS)
    -- Two reviews for each completed assignment

    DECLARE @ReviewData TABLE
    (
        ProjectTitle NVARCHAR(150),
        ReviewerEmail NVARCHAR(254),
        RevieweeEmail NVARCHAR(254),
        Rating TINYINT,
        Comment NVARCHAR(1000)
    );

    INSERT INTO @ReviewData VALUES

    -- Project 1
    (N'Customer Support AI Chatbot',
     N'client01@aifreelance.test',
     N'freelancer07@aifreelance.test', 5,
     N'Excellent chatbot development and clear communication.'),

    (N'Customer Support AI Chatbot',
     N'freelancer07@aifreelance.test',
     N'client01@aifreelance.test', 5,
     N'Client provided clear requirements and timely feedback.'),

    -- Project 2
    (N'Sales Forecasting System',
     N'client02@aifreelance.test',
     N'freelancer01@aifreelance.test', 5,
     N'Professional forecasting solution with useful results.'),

    (N'Sales Forecasting System',
     N'freelancer01@aifreelance.test',
     N'client02@aifreelance.test', 4,
     N'Good communication throughout the project.'),

    -- Project 3
    (N'Smart Document Classification',
     N'client03@aifreelance.test',
     N'freelancer04@aifreelance.test', 5,
     N'The NLP prototype met the agreed requirements.'),

    (N'Smart Document Classification',
     N'freelancer04@aifreelance.test',
     N'client03@aifreelance.test', 5,
     N'Client feedback helped complete the work successfully.'),

    -- Project 4
    (N'Product Recommendation Engine',
     N'client04@aifreelance.test',
     N'freelancer08@aifreelance.test', 4,
     N'Good recommendation model and project delivery.'),

    (N'Product Recommendation Engine',
     N'freelancer08@aifreelance.test',
     N'client04@aifreelance.test', 5,
     N'Clear project scope and helpful communication.'),

    -- Project 5
    (N'Medical Image Classification Prototype',
     N'client05@aifreelance.test',
     N'freelancer05@aifreelance.test', 5,
     N'The image classification demonstration was successful.'),

    (N'Medical Image Classification Prototype',
     N'freelancer05@aifreelance.test',
     N'client05@aifreelance.test', 4,
     N'Client supplied useful test data and project feedback.');


    INSERT INTO dbo.Review
    (
        AssignmentID,
        ReviewerUserID,
        RevieweeUserID,
        Rating,
        Comment
    )
    SELECT
        a.AssignmentID,
        reviewer.UserID,
        reviewee.UserID,
        v.Rating,
        v.Comment
    FROM @ReviewData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID
       AND a.AssignmentStatus = N'Completed'
    INNER JOIN dbo.UserAccount reviewer
        ON reviewer.Email = v.ReviewerEmail
    INNER JOIN dbo.UserAccount reviewee
        ON reviewee.Email = v.RevieweeEmail
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Review existing
        WHERE existing.AssignmentID = a.AssignmentID
          AND existing.ReviewerUserID = reviewer.UserID
    );

    PRINT 'Review records processed.';


    -- 7. DISPUTES (10 RECORDS)
    -- Five resolved, five open or under review

    DECLARE @DisputeData TABLE
    (
        ProjectTitle NVARCHAR(150),
        RaisedByEmail NVARCHAR(254),
        Subject NVARCHAR(150),
        Description NVARCHAR(2000),
        DisputeStatus NVARCHAR(20),
        Resolution NVARCHAR(2000) NULL,
        CreatedAt DATETIME2(0),
        ResolvedAt DATETIME2(0) NULL
    );

    INSERT INTO @DisputeData VALUES

    (N'Customer Support AI Chatbot',
     N'client01@aifreelance.test',
     N'Initial testing clarification',
     N'A clarification was requested regarding a minor chatbot response issue.',
     N'Resolved',
     N'The response configuration was reviewed and the issue was resolved.',
     '2026-11-27T09:00:00',
     '2026-12-01T15:00:00'),

    (N'Sales Forecasting System',
     N'freelancer01@aifreelance.test',
     N'Scope clarification',
     N'A disagreement occurred regarding one forecasting report requirement.',
     N'Resolved',
     N'The requirement was clarified and the client accepted the updated report.',
     '2026-11-28T10:00:00',
     '2026-12-02T15:00:00'),

    (N'Smart Document Classification',
     N'client03@aifreelance.test',
     N'Document format concern',
     N'The client requested clarification about supported document formats.',
     N'Resolved',
     N'The supported document formats were documented and confirmed.',
     '2026-11-29T10:00:00',
     '2026-12-04T16:00:00'),

    (N'Product Recommendation Engine',
     N'freelancer08@aifreelance.test',
     N'Test data availability',
     N'The freelancer requested additional product data for final validation.',
     N'Resolved',
     N'The required test data was supplied and validation was completed.',
     '2026-11-28T11:00:00',
     '2026-12-03T16:00:00'),

    (N'Medical Image Classification Prototype',
     N'client05@aifreelance.test',
     N'Prototype evaluation clarification',
     N'The client requested a clarification of the model evaluation results.',
     N'Resolved',
     N'The evaluation methodology and results were explained to the client.',
     '2026-11-30T12:00:00',
     '2026-12-04T17:00:00'),

    (N'AI Learning Assistant',
     N'client06@aifreelance.test',
     N'Learning material integration',
     N'The client requested an update regarding additional learning materials.',
     N'UnderReview',
     NULL,
     '2026-12-03T10:00:00',
     NULL),

    (N'Energy Consumption Forecasting',
     N'freelancer06@aifreelance.test',
     N'Historical data clarification',
     N'Additional clarification is required regarding missing energy records.',
     N'Open',
     NULL,
     '2026-12-03T11:00:00',
     NULL),

    (N'Financial Fraud Detection System',
     N'client08@aifreelance.test',
     N'Transaction dataset review',
     N'The client requested confirmation of the supplied dataset structure.',
     N'UnderReview',
     NULL,
     '2026-12-04T09:00:00',
     NULL),

    (N'Sinhala English Sentiment Analysis',
     N'freelancer04@aifreelance.test',
     N'Language dataset clarification',
     N'Further information about the supplied language dataset is required.',
     N'Open',
     NULL,
     '2026-12-04T10:00:00',
     NULL),

    (N'Intelligent Invoice Data Extraction',
     N'client10@aifreelance.test',
     N'Invoice field requirements',
     N'The client requested clarification regarding several invoice data fields.',
     N'UnderReview',
     NULL,
     '2026-12-04T11:00:00',
     NULL);


    INSERT INTO dbo.Dispute
    (
        AssignmentID,
        RaisedByUserID,
        ResolvedByUserID,
        Subject,
        Description,
        DisputeStatus,
        Resolution,
        CreatedAt,
        ResolvedAt
    )
    SELECT
        a.AssignmentID,
        raiser.UserID,
        admin.UserID,
        v.Subject,
        v.Description,
        v.DisputeStatus,
        v.Resolution,
        v.CreatedAt,
        v.ResolvedAt
    FROM @DisputeData v
    INNER JOIN dbo.Project p
        ON p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.Proposal pr
        ON pr.ProjectID = p.ProjectID
       AND pr.ProposalStatus = N'Accepted'
    INNER JOIN dbo.Assignment a
        ON a.ProposalID = pr.ProposalID
    INNER JOIN dbo.UserAccount raiser
        ON raiser.Email = v.RaisedByEmail
    LEFT JOIN dbo.UserAccount admin
        ON admin.Email = N'admin@aifreelance.test'
       AND admin.Role = N'Administrator'
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Dispute existing
        WHERE existing.AssignmentID = a.AssignmentID
          AND existing.Subject = v.Subject
    );

    PRINT 'Dispute records processed.';


    -- COMMIT TRANSACTION

    COMMIT TRANSACTION;

    PRINT 'PART 3 SAMPLE DATA INSERTION COMPLETED SUCCESSFULLY.';

END TRY

BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT 'PART 3 FAILED. ALL CHANGES HAVE BEEN ROLLED BACK.';

    THROW;

END CATCH;
GO


-- VERIFICATION: SIX TABLES

SELECT 'Proposal' AS TableName, COUNT(*) AS TotalRecords
FROM dbo.Proposal

UNION ALL

SELECT 'Assignment', COUNT(*)
FROM dbo.Assignment

UNION ALL

SELECT 'ProjectUpdate', COUNT(*)
FROM dbo.ProjectUpdate

UNION ALL

SELECT 'Payment', COUNT(*)
FROM dbo.Payment

UNION ALL

SELECT 'Review', COUNT(*)
FROM dbo.Review

UNION ALL

SELECT 'Dispute', COUNT(*)
FROM dbo.Dispute;
GO


-- VERIFY PROPOSAL DISTRIBUTION

SELECT
    ProposalStatus,
    COUNT(*) AS TotalProposals
FROM dbo.Proposal
GROUP BY ProposalStatus
ORDER BY ProposalStatus;
GO


-- VERIFY ASSIGNMENT DISTRIBUTION

SELECT
    AssignmentStatus,
    COUNT(*) AS TotalAssignments
FROM dbo.Assignment
GROUP BY AssignmentStatus
ORDER BY AssignmentStatus;
GO


-- VERIFY PAYMENT DISTRIBUTION

SELECT
    PaymentStatus,
    COUNT(*) AS TotalPayments,
    SUM(Amount) AS TotalAmount
FROM dbo.Payment
GROUP BY PaymentStatus
ORDER BY PaymentStatus;
GO


-- VERIFY PROJECT AND ASSIGNED FREELANCER

SELECT
    p.ProjectTitle,
    clientUser.FullName AS ClientName,
    freelancerUser.FullName AS FreelancerName,
    a.AgreedAmount,
    a.AssignmentStatus,
    p.ProjectStatus
FROM dbo.Project p
INNER JOIN dbo.Client c
    ON c.ClientID = p.ClientID
INNER JOIN dbo.UserAccount clientUser
    ON clientUser.UserID = c.ClientID
INNER JOIN dbo.Proposal pr
    ON pr.ProjectID = p.ProjectID
   AND pr.ProposalStatus = N'Accepted'
INNER JOIN dbo.Freelancer f
    ON f.FreelancerID = pr.FreelancerID
INNER JOIN dbo.UserAccount freelancerUser
    ON freelancerUser.UserID = f.FreelancerID
INNER JOIN dbo.Assignment a
    ON a.ProposalID = pr.ProposalID
ORDER BY p.ProjectID;
GO

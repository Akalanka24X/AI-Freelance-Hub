
/*
PROJECT: AI FREELANCE HUB
Object 7: SAMPLE DATA PART 2
FREELANCER SKILLS, SERVICES AND CLIENT PROJECTS
DATABASE: AI_Freelance_Hub
*/

USE AI_Freelance_Hub;
GO

SET XACT_ABORT ON;

BEGIN TRY

    BEGIN TRANSACTION;

    -- 1. FREELANCER SKILLS (30 RECORDS)

    DECLARE @FreelancerSkills TABLE
    (
        Email NVARCHAR(254),
        SkillName NVARCHAR(100),
        ProficiencyLevel NVARCHAR(20),
        YearsExperience TINYINT
    );

    INSERT INTO @FreelancerSkills VALUES

    -- Freelancer 01
    (N'freelancer01@aifreelance.test', N'Python', N'Advanced', 5),
    (N'freelancer01@aifreelance.test', N'Machine Learning', N'Advanced', 4),
    (N'freelancer01@aifreelance.test', N'TensorFlow', N'Intermediate', 3),

    -- Freelancer 02
    (N'freelancer02@aifreelance.test', N'Python', N'Advanced', 4),
    (N'freelancer02@aifreelance.test', N'SQL', N'Advanced', 3),
    (N'freelancer02@aifreelance.test', N'Data Analytics', N'Intermediate', 2),

    -- Freelancer 03
    (N'freelancer03@aifreelance.test', N'Deep Learning', N'Advanced', 5),
    (N'freelancer03@aifreelance.test', N'PyTorch', N'Advanced', 4),
    (N'freelancer03@aifreelance.test', N'TensorFlow', N'Advanced', 4),

    -- Freelancer 04
    (N'freelancer04@aifreelance.test', N'Natural Language Processing', N'Advanced', 4),
    (N'freelancer04@aifreelance.test', N'Python', N'Advanced', 4),
    (N'freelancer04@aifreelance.test', N'Prompt Engineering', N'Advanced', 2),

    -- Freelancer 05
    (N'freelancer05@aifreelance.test', N'Computer Vision', N'Advanced', 5),
    (N'freelancer05@aifreelance.test', N'Python', N'Intermediate', 3),
    (N'freelancer05@aifreelance.test', N'Deep Learning', N'Intermediate', 3),

    -- Freelancer 06
    (N'freelancer06@aifreelance.test', N'Data Analytics', N'Advanced', 3),
    (N'freelancer06@aifreelance.test', N'SQL', N'Advanced', 3),
    (N'freelancer06@aifreelance.test', N'Python', N'Intermediate', 2),

    -- Freelancer 07
    (N'freelancer07@aifreelance.test', N'Generative AI', N'Advanced', 4),
    (N'freelancer07@aifreelance.test', N'Prompt Engineering', N'Expert', 3),
    (N'freelancer07@aifreelance.test', N'Python', N'Advanced', 4),

    -- Freelancer 08
    (N'freelancer08@aifreelance.test', N'Machine Learning', N'Advanced', 4),
    (N'freelancer08@aifreelance.test', N'Python', N'Advanced', 4),
    (N'freelancer08@aifreelance.test', N'Data Analytics', N'Intermediate', 2),

    -- Freelancer 09
    (N'freelancer09@aifreelance.test', N'MLOps', N'Expert', 6),
    (N'freelancer09@aifreelance.test', N'Python', N'Advanced', 6),
    (N'freelancer09@aifreelance.test', N'TensorFlow', N'Advanced', 5),

    -- Freelancer 10
    (N'freelancer10@aifreelance.test', N'Python', N'Advanced', 3),
    (N'freelancer10@aifreelance.test', N'Generative AI', N'Intermediate', 2),
    (N'freelancer10@aifreelance.test', N'Prompt Engineering', N'Intermediate', 2);


    INSERT INTO dbo.FreelancerSkill
    (
        FreelancerID,
        SkillID,
        ProficiencyLevel,
        YearsExperience
    )
    SELECT
        u.UserID,
        s.SkillID,
        v.ProficiencyLevel,
        v.YearsExperience
    FROM @FreelancerSkills v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.Email
       AND u.Role = N'Freelancer'
    INNER JOIN dbo.Freelancer f
        ON f.FreelancerID = u.UserID
    INNER JOIN dbo.AISkill s
        ON s.SkillName = v.SkillName
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.FreelancerSkill fs
        WHERE fs.FreelancerID = u.UserID
          AND fs.SkillID = s.SkillID
    );

    PRINT 'FreelancerSkill records processed.';


    -- 2. FREELANCER SERVICES (20 RECORDS)

    DECLARE @FreelancerServices TABLE
    (
        Email NVARCHAR(254),
        ServiceName NVARCHAR(120),
        StartingPrice DECIMAL(12,2),
        CustomDescription NVARCHAR(500)
    );

    INSERT INTO @FreelancerServices VALUES

    (N'freelancer01@aifreelance.test',
     N'Model Training and Fine-tuning', 45000,
     N'Machine learning model training and optimization.'),

    (N'freelancer01@aifreelance.test',
     N'Predictive Analytics', 35000,
     N'Predictive modelling for business intelligence.'),

    (N'freelancer02@aifreelance.test',
     N'Data Analytics Solutions', 25000,
     N'Data cleaning, analysis and reporting.'),

    (N'freelancer02@aifreelance.test',
     N'Predictive Analytics', 30000,
     N'Business data forecasting solutions.'),

    (N'freelancer03@aifreelance.test',
     N'Model Training and Fine-tuning', 55000,
     N'Deep learning model development and training.'),

    (N'freelancer03@aifreelance.test',
     N'Computer Vision Applications', 60000,
     N'Neural network-based visual intelligence.'),

    (N'freelancer04@aifreelance.test',
     N'AI Chatbot Development', 40000,
     N'Conversational AI application development.'),

    (N'freelancer04@aifreelance.test',
     N'NLP Solutions', 35000,
     N'Text processing and language understanding.'),

    (N'freelancer05@aifreelance.test',
     N'Image Recognition', 45000,
     N'Image classification and recognition solutions.'),

    (N'freelancer05@aifreelance.test',
     N'Computer Vision Applications', 50000,
     N'Computer vision-based software development.'),

    (N'freelancer06@aifreelance.test',
     N'Data Analytics Solutions', 22000,
     N'Data visualization and business intelligence.'),

    (N'freelancer06@aifreelance.test',
     N'Predictive Analytics', 30000,
     N'Data-driven forecasting and analysis.'),

    (N'freelancer07@aifreelance.test',
     N'Generative AI Integration', 65000,
     N'Integration of generative AI into applications.'),

    (N'freelancer07@aifreelance.test',
     N'AI Chatbot Development', 50000,
     N'Intelligent AI chatbot development.'),

    (N'freelancer08@aifreelance.test',
     N'Recommendation Systems', 38000,
     N'Personalized recommendation engine development.'),

    (N'freelancer08@aifreelance.test',
     N'Predictive Analytics', 40000,
     N'Predictive machine learning solutions.'),

    (N'freelancer09@aifreelance.test',
     N'Model Training and Fine-tuning', 70000,
     N'Machine learning model deployment and optimization.'),

    (N'freelancer09@aifreelance.test',
     N'AI Business Automation', 55000,
     N'AI-powered enterprise process automation.'),

    (N'freelancer10@aifreelance.test',
     N'AI Business Automation', 35000,
     N'Automated business workflow solutions.'),

    (N'freelancer10@aifreelance.test',
     N'AI Chatbot Development', 30000,
     N'Conversational AI solutions for organizations.');


    INSERT INTO dbo.FreelancerService
    (
        FreelancerID,
        ServiceID,
        StartingPrice,
        CustomDescription,
        IsActive
    )
    SELECT
        u.UserID,
        s.ServiceID,
        v.StartingPrice,
        v.CustomDescription,
        1
    FROM @FreelancerServices v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.Email
       AND u.Role = N'Freelancer'
    INNER JOIN dbo.Freelancer f
        ON f.FreelancerID = u.UserID
    INNER JOIN dbo.AIService s
        ON s.ServiceName = v.ServiceName
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.FreelancerService fs
        WHERE fs.FreelancerID = u.UserID
          AND fs.ServiceID = s.ServiceID
    );

    PRINT 'FreelancerService records processed.';


    -- 3. CLIENT PROJECTS (10 RECORDS)

    DECLARE @Projects TABLE
    (
        ClientEmail NVARCHAR(254),
        ProjectTitle NVARCHAR(150),
        ProjectDescription NVARCHAR(MAX),
        BudgetMin DECIMAL(12,2),
        BudgetMax DECIMAL(12,2),
        CurrencyCode CHAR(3),
        Deadline DATE
    );

    INSERT INTO @Projects VALUES

    (N'client01@aifreelance.test',
     N'Customer Support AI Chatbot',
     N'Develop an intelligent chatbot to answer customer enquiries and support business operations.',
     80000, 120000, 'LKR', '2027-01-31'),

    (N'client02@aifreelance.test',
     N'Sales Forecasting System',
     N'Build a predictive analytics solution to forecast future sales using historical business data.',
     100000, 160000, 'LKR', '2027-02-10'),

    (N'client03@aifreelance.test',
     N'Smart Document Classification',
     N'Develop an NLP-based solution to classify and organize business documents automatically.',
     90000, 140000, 'LKR', '2027-02-15'),

    (N'client04@aifreelance.test',
     N'Product Recommendation Engine',
     N'Create a personalized recommendation system for an online retail platform.',
     120000, 180000, 'LKR', '2027-02-20'),

    (N'client05@aifreelance.test',
     N'Medical Image Classification Prototype',
     N'Build a demonstration computer vision model for classifying sample medical images.',
     150000, 220000, 'LKR', '2027-03-01'),

    (N'client06@aifreelance.test',
     N'AI Learning Assistant',
     N'Create an AI-powered learning assistant that helps students understand educational content.',
     100000, 150000, 'LKR', '2027-03-05'),

    (N'client07@aifreelance.test',
     N'Energy Consumption Forecasting',
     N'Develop a machine learning model to forecast energy consumption patterns.',
     85000, 130000, 'LKR', '2027-02-25'),

    (N'client08@aifreelance.test',
     N'Financial Fraud Detection System',
     N'Build a machine learning solution to identify unusual financial transaction patterns.',
     160000, 240000, 'LKR', '2027-03-15'),

    (N'client09@aifreelance.test',
     N'Sinhala English Sentiment Analysis',
     N'Create a text analysis prototype for identifying sentiment in Sinhala and English content.',
     70000, 110000, 'LKR', '2027-03-10'),

    (N'client10@aifreelance.test',
     N'Intelligent Invoice Data Extraction',
     N'Automate invoice information extraction and classification using AI technologies.',
     75000, 125000, 'LKR', '2027-03-20');


    INSERT INTO dbo.Project
    (
        ClientID,
        ProjectTitle,
        ProjectDescription,
        BudgetMin,
        BudgetMax,
        CurrencyCode,
        Deadline,
        ProjectStatus,
        PublishedAt
    )
    SELECT
        c.ClientID,
        v.ProjectTitle,
        v.ProjectDescription,
        v.BudgetMin,
        v.BudgetMax,
        v.CurrencyCode,
        v.Deadline,
        N'Open',
        SYSUTCDATETIME()
    FROM @Projects v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.ClientEmail
       AND u.Role = N'Client'
    INNER JOIN dbo.Client c
        ON c.ClientID = u.UserID
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Project p
        WHERE p.ClientID = c.ClientID
          AND p.ProjectTitle = v.ProjectTitle
    );

    PRINT 'Project records processed.';


    -- 4. PROJECT SERVICES (20 RECORDS)

    DECLARE @ProjectServices TABLE
    (
        ClientEmail NVARCHAR(254),
        ProjectTitle NVARCHAR(150),
        ServiceName NVARCHAR(120),
        IsPrimary BIT
    );

    INSERT INTO @ProjectServices VALUES

    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'AI Chatbot Development', 1),
    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'NLP Solutions', 0),

    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'Predictive Analytics', 1),
    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'Data Analytics Solutions', 0),

    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'NLP Solutions', 1),
    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'Generative AI Integration', 0),

    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'Recommendation Systems', 1),
    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'Predictive Analytics', 0),

    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'Image Recognition', 1),
    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'Computer Vision Applications', 0),

    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'AI Chatbot Development', 1),
    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'Generative AI Integration', 0),

    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'Predictive Analytics', 1),
    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'Data Analytics Solutions', 0),

    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'Predictive Analytics', 1),
    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'AI Business Automation', 0),

    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'NLP Solutions', 1),
    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'Generative AI Integration', 0),

    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'AI Business Automation', 1),
    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'Data Analytics Solutions', 0);


    INSERT INTO dbo.ProjectService
    (
        ProjectID,
        ServiceID,
        IsPrimary
    )
    SELECT
        p.ProjectID,
        s.ServiceID,
        v.IsPrimary
    FROM @ProjectServices v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.ClientEmail
       AND u.Role = N'Client'
    INNER JOIN dbo.Client c
        ON c.ClientID = u.UserID
    INNER JOIN dbo.Project p
        ON p.ClientID = c.ClientID
       AND p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.AIService s
        ON s.ServiceName = v.ServiceName
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.ProjectService ps
        WHERE ps.ProjectID = p.ProjectID
          AND ps.ServiceID = s.ServiceID
    );

    PRINT 'ProjectService records processed.';


    -- 5. PROJECT REQUIREMENTS (30 RECORDS)

    DECLARE @ProjectRequirements TABLE
    (
        ClientEmail NVARCHAR(254),
        ProjectTitle NVARCHAR(150),
        RequirementDescription NVARCHAR(1000),
        RequirementType NVARCHAR(30),
        IsMandatory BIT
    );

    INSERT INTO @ProjectRequirements VALUES

    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'The chatbot must respond to common customer enquiries.', N'Functional', 1),
    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'The solution must use a suitable conversational AI model.', N'Technical', 1),
    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'Submit source code and a demonstration of the chatbot.', N'Deliverable', 1),

    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'The system must generate forecasts using historical sales records.', N'Functional', 1),
    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'The solution must use a suitable machine learning algorithm.', N'Technical', 1),
    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'Provide a forecast report with visualizations.', N'Deliverable', 1),

    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'The system must classify uploaded documents into predefined categories.', N'Functional', 1),
    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'The system must support text extraction and NLP processing.', N'Technical', 1),
    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'Provide a tested document classification prototype.', N'Deliverable', 1),

    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'The engine must suggest products based on customer preferences.', N'Functional', 1),
    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'The solution must process historical customer and product data.', N'Technical', 1),
    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'Demonstrate personalized product recommendations.', N'Deliverable', 1),

    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'The prototype must classify the supplied sample image categories.', N'Functional', 1),
    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'The model must use computer vision techniques.', N'Technical', 1),
    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'Provide model evaluation results and a demonstration.', N'Deliverable', 1),

    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'The assistant must answer questions about supplied learning materials.', N'Functional', 1),
    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'The application must integrate a suitable generative AI solution.', N'Technical', 1),
    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'Provide an interactive learning assistant prototype.', N'Deliverable', 1),

    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'The system must estimate future energy consumption.', N'Functional', 1),
    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'The model must process historical energy consumption data.', N'Technical', 1),
    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'Provide forecasting results and performance analysis.', N'Deliverable', 1),

    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'The system must identify potentially suspicious transactions.', N'Functional', 1),
    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'The model must analyse transaction patterns using machine learning.', N'Technical', 1),
    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'Provide a demonstration with model evaluation results.', N'Deliverable', 1),

    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'The application must identify positive, negative and neutral sentiment.', N'Functional', 1),
    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'The solution must support Sinhala and English text processing.', N'Technical', 1),
    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'Provide sample analysis outputs and a demonstration.', N'Deliverable', 1),

    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'The system must extract important information from invoices.', N'Functional', 1),
    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'The solution must include suitable document processing techniques.', N'Technical', 1),
    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'Provide extracted sample records and a working prototype.', N'Deliverable', 1);


    INSERT INTO dbo.ProjectRequirement
    (
        ProjectID,
        RequirementDescription,
        RequirementType,
        IsMandatory
    )
    SELECT
        p.ProjectID,
        v.RequirementDescription,
        v.RequirementType,
        v.IsMandatory
    FROM @ProjectRequirements v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.ClientEmail
       AND u.Role = N'Client'
    INNER JOIN dbo.Client c
        ON c.ClientID = u.UserID
    INNER JOIN dbo.Project p
        ON p.ClientID = c.ClientID
       AND p.ProjectTitle = v.ProjectTitle
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.ProjectRequirement r
        WHERE r.ProjectID = p.ProjectID
          AND r.RequirementDescription = v.RequirementDescription
    );

    PRINT 'ProjectRequirement records processed.';


    -- 6. PROJECT REQUIRED SKILLS (20 RECORDS)

    DECLARE @RequiredSkills TABLE
    (
        ClientEmail NVARCHAR(254),
        ProjectTitle NVARCHAR(150),
        SkillName NVARCHAR(100),
        MinimumProficiency NVARCHAR(20),
        IsMandatory BIT
    );

    INSERT INTO @RequiredSkills VALUES

    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'Python', N'Intermediate', 1),
    (N'client01@aifreelance.test', N'Customer Support AI Chatbot',
     N'Prompt Engineering', N'Intermediate', 1),

    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'Python', N'Advanced', 1),
    (N'client02@aifreelance.test', N'Sales Forecasting System',
     N'Machine Learning', N'Advanced', 1),

    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'Natural Language Processing', N'Advanced', 1),
    (N'client03@aifreelance.test', N'Smart Document Classification',
     N'Python', N'Intermediate', 1),

    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'Machine Learning', N'Advanced', 1),
    (N'client04@aifreelance.test', N'Product Recommendation Engine',
     N'Python', N'Advanced', 1),

    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'Computer Vision', N'Advanced', 1),
    (N'client05@aifreelance.test', N'Medical Image Classification Prototype',
     N'Deep Learning', N'Intermediate', 1),

    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'Generative AI', N'Advanced', 1),
    (N'client06@aifreelance.test', N'AI Learning Assistant',
     N'Python', N'Intermediate', 1),

    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'Data Analytics', N'Advanced', 1),
    (N'client07@aifreelance.test', N'Energy Consumption Forecasting',
     N'SQL', N'Intermediate', 1),

    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'Machine Learning', N'Advanced', 1),
    (N'client08@aifreelance.test', N'Financial Fraud Detection System',
     N'Python', N'Advanced', 1),

    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'Natural Language Processing', N'Advanced', 1),
    (N'client09@aifreelance.test', N'Sinhala English Sentiment Analysis',
     N'Python', N'Intermediate', 1),

    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'Python', N'Intermediate', 1),
    (N'client10@aifreelance.test', N'Intelligent Invoice Data Extraction',
     N'Data Analytics', N'Intermediate', 1);


    INSERT INTO dbo.ProjectRequiredSkill
    (
        ProjectID,
        SkillID,
        MinimumProficiency,
        IsMandatory
    )
    SELECT
        p.ProjectID,
        s.SkillID,
        v.MinimumProficiency,
        v.IsMandatory
    FROM @RequiredSkills v
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.ClientEmail
       AND u.Role = N'Client'
    INNER JOIN dbo.Client c
        ON c.ClientID = u.UserID
    INNER JOIN dbo.Project p
        ON p.ClientID = c.ClientID
       AND p.ProjectTitle = v.ProjectTitle
    INNER JOIN dbo.AISkill s
        ON s.SkillName = v.SkillName
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.ProjectRequiredSkill prs
        WHERE prs.ProjectID = p.ProjectID
          AND prs.SkillID = s.SkillID
    );

    PRINT 'ProjectRequiredSkill records processed.';


    -- COMMIT

    COMMIT TRANSACTION;

    PRINT 'PART 2 SAMPLE DATA INSERTION COMPLETED SUCCESSFULLY.';

END TRY

BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT 'PART 2 FAILED. ALL CHANGES HAVE BEEN ROLLED BACK.';

    THROW;

END CATCH;
GO


-- VERIFICATION: ALL SIX TABLES

SELECT 'FreelancerSkill' AS TableName,
       COUNT(*) AS TotalRecords
FROM dbo.FreelancerSkill

UNION ALL

SELECT 'FreelancerService', COUNT(*)
FROM dbo.FreelancerService

UNION ALL

SELECT 'Project', COUNT(*)
FROM dbo.Project

UNION ALL

SELECT 'ProjectService', COUNT(*)
FROM dbo.ProjectService

UNION ALL

SELECT 'ProjectRequirement', COUNT(*)
FROM dbo.ProjectRequirement

UNION ALL

SELECT 'ProjectRequiredSkill', COUNT(*)
FROM dbo.ProjectRequiredSkill;
GO


-- VERIFY PROJECTS AND THEIR CLIENTS

SELECT
    p.ProjectID,
    p.ProjectTitle,
    u.FullName AS ClientName,
    p.BudgetMin,
    p.BudgetMax,
    p.CurrencyCode,
    p.ProjectStatus
FROM dbo.Project p
INNER JOIN dbo.Client c
    ON c.ClientID = p.ClientID
INNER JOIN dbo.UserAccount u
    ON u.UserID = c.ClientID
ORDER BY p.ProjectID;
GO

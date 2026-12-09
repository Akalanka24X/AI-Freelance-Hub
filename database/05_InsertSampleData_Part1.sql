
/*
PROJECT: AI FREELANCE HUB
Object 6 - SAMPLE DATA PART 1
USER ACCOUNTS, PROFILES, SKILLS AND SERVICES
*/

USE AI_Freelance_Hub;
GO

SET XACT_ABORT ON;

BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @DemoPasswordHash NVARCHAR(255) =
    N'pbkdf2:sha256:600000$aihub-demo-salt-2026$T5yLjIa+82VBuJ42Rq+qdqurvYA1IyesUcNPjOT8D3c=';

    -- 1. USER ACCOUNTS (22 RECORDS)

    INSERT INTO dbo.UserAccount
    (
        FullName, Email, PasswordHash, Role, AccountStatus
    )
    SELECT
        v.FullName, v.Email, @DemoPasswordHash,
        v.Role, N'Active'
    FROM
    (
        VALUES
        (N'Asha Fernando', N'freelancer01@aifreelance.test', N'Freelancer'),
        (N'Kasun Perera', N'freelancer02@aifreelance.test', N'Freelancer'),
        (N'Nimal Silva', N'freelancer03@aifreelance.test', N'Freelancer'),
        (N'Tharushi Jayawardena', N'freelancer04@aifreelance.test', N'Freelancer'),
        (N'Dilan Wijesinghe', N'freelancer05@aifreelance.test', N'Freelancer'),
        (N'Kavindi Senanayake', N'freelancer06@aifreelance.test', N'Freelancer'),
        (N'Ravindu Amarasinghe', N'freelancer07@aifreelance.test', N'Freelancer'),
        (N'Ishara Peris', N'freelancer08@aifreelance.test', N'Freelancer'),
        (N'Supun Weerasinghe', N'freelancer09@aifreelance.test', N'Freelancer'),
        (N'Malsha Karunaratne', N'freelancer10@aifreelance.test', N'Freelancer'),

        (N'Amara Jayasinghe', N'client01@aifreelance.test', N'Client'),
        (N'Ruwan de Silva', N'client02@aifreelance.test', N'Client'),
        (N'Dinuka Perera', N'client03@aifreelance.test', N'Client'),
        (N'Hiruni Fernando', N'client04@aifreelance.test', N'Client'),
        (N'Sahan Maduranga', N'client05@aifreelance.test', N'Client'),
        (N'Nethmi Bandara', N'client06@aifreelance.test', N'Client'),
        (N'Gayan Abeysekara', N'client07@aifreelance.test', N'Client'),
        (N'Piumi Rathnayake', N'client08@aifreelance.test', N'Client'),
        (N'Nadeesha Perera', N'client09@aifreelance.test', N'Client'),
        (N'Chathura Silva', N'client10@aifreelance.test', N'Client'),

        (N'Platform Administrator', N'admin@aifreelance.test', N'Administrator'),
        (N'Platform Manager', N'manager@aifreelance.test', N'Manager')
    ) AS v(FullName, Email, Role)
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.UserAccount u
        WHERE u.Email = v.Email
    );

    PRINT 'UserAccount sample records inserted.';


    -- 2. FREELANCER PROFILES (10 RECORDS)

    INSERT INTO dbo.Freelancer
    (
        FreelancerID,
        ProfessionalTitle,
        Bio,
        HourlyRate,
        YearsExperience,
        PortfolioURL,
        Location,
        AvailabilityStatus
    )
    SELECT
        u.UserID,
        v.ProfessionalTitle,
        v.Bio,
        v.HourlyRate,
        v.YearsExperience,
        v.PortfolioURL,
        v.Location,
        v.AvailabilityStatus
    FROM
    (
        VALUES
        (N'freelancer01@aifreelance.test', N'AI and Machine Learning Engineer',
         N'Experienced in developing machine learning solutions and predictive models.',
         4500.00, 5, N'https://portfolio.example/asha', N'Colombo', N'Available'),

        (N'freelancer02@aifreelance.test', N'Python Developer',
         N'Python developer specializing in data processing and backend development.',
         3500.00, 4, N'https://portfolio.example/kasun', N'Kandy', N'Available'),

        (N'freelancer03@aifreelance.test', N'Deep Learning Specialist',
         N'Experienced in neural networks and deep learning model development.',
         5500.00, 6, N'https://portfolio.example/nimal', N'Galle', N'Busy'),

        (N'freelancer04@aifreelance.test', N'NLP Engineer',
         N'Specializes in natural language processing and conversational AI systems.',
         5000.00, 4, N'https://portfolio.example/tharushi', N'Colombo', N'Available'),

        (N'freelancer05@aifreelance.test', N'Computer Vision Developer',
         N'Develops image recognition and computer vision applications.',
         5200.00, 5, N'https://portfolio.example/dilan', N'Kurunegala', N'Available'),

        (N'freelancer06@aifreelance.test', N'Data Analyst',
         N'Experienced in data visualization, statistical analysis and reporting.',
         3200.00, 3, N'https://portfolio.example/kavindi', N'Negombo', N'Available'),

        (N'freelancer07@aifreelance.test', N'Generative AI Developer',
         N'Builds AI-powered assistants and generative AI applications.',
         6000.00, 5, N'https://portfolio.example/ravindu', N'Colombo', N'Busy'),

        (N'freelancer08@aifreelance.test', N'Machine Learning Developer',
         N'Focuses on predictive modelling and machine learning applications.',
         4800.00, 4, N'https://portfolio.example/ishara', N'Matara', N'Available'),

        (N'freelancer09@aifreelance.test', N'MLOps Engineer',
         N'Specializes in deploying and maintaining machine learning systems.',
         6500.00, 7, N'https://portfolio.example/supun', N'Colombo', N'Available'),

        (N'freelancer10@aifreelance.test', N'AI Automation Specialist',
         N'Develops intelligent automation and AI-based business solutions.',
         4200.00, 3, N'https://portfolio.example/malsha', N'Jaffna', N'Available')
    ) AS v
    (
        Email, ProfessionalTitle, Bio, HourlyRate,
        YearsExperience, PortfolioURL, Location, AvailabilityStatus
    )
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.Email
       AND u.Role = N'Freelancer'
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Freelancer f
        WHERE f.FreelancerID = u.UserID
    );

    PRINT 'Freelancer profiles inserted.';


    -- 3. CLIENT PROFILES (10 RECORDS)

    INSERT INTO dbo.Client
    (
        ClientID,
        ClientType,
        OrganizationName,
        ContactPhone,
        WebsiteURL,
        BillingAddress
    )
    SELECT
        u.UserID,
        v.ClientType,
        v.OrganizationName,
        v.ContactPhone,
        v.WebsiteURL,
        v.BillingAddress
    FROM
    (
        VALUES
        (N'client01@aifreelance.test', N'Organization',
         N'TechNova Solutions', N'+94-11-555-0101',
         N'https://technova.example', N'Colombo, Sri Lanka'),

        (N'client02@aifreelance.test', N'Organization',
         N'DataSphere Analytics', N'+94-11-555-0102',
         N'https://datasphere.example', N'Colombo, Sri Lanka'),

        (N'client03@aifreelance.test', N'Organization',
         N'FutureMind Labs', N'+94-11-555-0103',
         N'https://futuremind.example', N'Kandy, Sri Lanka'),

        (N'client04@aifreelance.test', N'Organization',
         N'Lanka Retail Innovations', N'+94-11-555-0104',
         N'https://lankaretail.example', N'Negombo, Sri Lanka'),

        (N'client05@aifreelance.test', N'Organization',
         N'HealthTech Lanka', N'+94-11-555-0105',
         N'https://healthtech.example', N'Galle, Sri Lanka'),

        (N'client06@aifreelance.test', N'Organization',
         N'BrightPath Education', N'+94-11-555-0106',
         N'https://brightpath.example', N'Kurunegala, Sri Lanka'),

        (N'client07@aifreelance.test', N'Organization',
         N'GreenGrid Energy', N'+94-11-555-0107',
         N'https://greengrid.example', N'Colombo, Sri Lanka'),

        (N'client08@aifreelance.test', N'Organization',
         N'FinEdge Services', N'+94-11-555-0108',
         N'https://finedge.example', N'Colombo, Sri Lanka'),

        (N'client09@aifreelance.test', N'Individual',
         NULL, N'+94-77-555-0109',
         NULL, N'Gampaha, Sri Lanka'),

        (N'client10@aifreelance.test', N'Individual',
         NULL, N'+94-77-555-0110',
         NULL, N'Matara, Sri Lanka')
    ) AS v
    (
        Email, ClientType, OrganizationName,
        ContactPhone, WebsiteURL, BillingAddress
    )
    INNER JOIN dbo.UserAccount u
        ON u.Email = v.Email
       AND u.Role = N'Client'
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.Client c
        WHERE c.ClientID = u.UserID
    );

    PRINT 'Client profiles inserted.';


    -- 4. AI SKILLS (12 RECORDS)

    INSERT INTO dbo.AISkill
    (
        SkillName,
        SkillDescription,
        SkillCategory,
        IsActive
    )
    SELECT
        v.SkillName,
        v.SkillDescription,
        v.SkillCategory,
        1
    FROM
    (
        VALUES
        (N'Python', N'Programming with Python for AI development.', N'Programming'),
        (N'Machine Learning', N'Building predictive machine learning models.', N'Machine Learning'),
        (N'Deep Learning', N'Neural networks and deep learning methods.', N'Artificial Intelligence'),
        (N'Natural Language Processing', N'Processing and understanding human language.', N'Natural Language Processing'),
        (N'Computer Vision', N'Image and video analysis technologies.', N'Computer Vision'),
        (N'Generative AI', N'Creating AI-generated text and other content.', N'Generative AI'),
        (N'Data Analytics', N'Analysing datasets and generating insights.', N'Data Science'),
        (N'SQL', N'Database querying and data management.', N'Database'),
        (N'TensorFlow', N'Machine learning development using TensorFlow.', N'AI Framework'),
        (N'PyTorch', N'Deep learning development using PyTorch.', N'AI Framework'),
        (N'MLOps', N'Machine learning deployment and operations.', N'AI Engineering'),
        (N'Prompt Engineering', N'Designing effective prompts for generative AI.', N'Generative AI')
    ) AS v(SkillName, SkillDescription, SkillCategory)
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.AISkill s
        WHERE s.SkillName = v.SkillName
    );

    PRINT 'AI skills inserted.';


    -- 5. AI SERVICES (10 RECORDS)

    INSERT INTO dbo.AIService
    (
        ServiceName,
        ServiceDescription,
        ServiceCategory,
        IsActive
    )
    SELECT
        v.ServiceName,
        v.ServiceDescription,
        v.ServiceCategory,
        1
    FROM
    (
        VALUES
        (N'AI Chatbot Development',
         N'Development of intelligent conversational assistants.', N'Generative AI'),

        (N'Predictive Analytics',
         N'Data-based forecasting and predictive modelling.', N'Data Analytics'),

        (N'Image Recognition',
         N'Automated image classification and recognition.', N'Computer Vision'),

        (N'NLP Solutions',
         N'Language processing and text analysis applications.', N'Natural Language Processing'),

        (N'Generative AI Integration',
         N'Integration of generative AI into business applications.', N'Generative AI'),

        (N'Data Analytics Solutions',
         N'Data analysis, reporting and visualization services.', N'Data Analytics'),

        (N'Recommendation Systems',
         N'Personalized product and content recommendation models.', N'Machine Learning'),

        (N'Model Training and Fine-tuning',
         N'Training and optimization of AI models.', N'Machine Learning'),

        (N'Computer Vision Applications',
         N'Development of image and video intelligence applications.', N'Computer Vision'),

        (N'AI Business Automation',
         N'Intelligent automation of business processes.', N'AI Automation')
    ) AS v(ServiceName, ServiceDescription, ServiceCategory)
    WHERE NOT EXISTS
    (
        SELECT 1
        FROM dbo.AIService s
        WHERE s.ServiceName = v.ServiceName
    );

    PRINT 'AI services inserted.';


    COMMIT TRANSACTION;

    PRINT 'PART 1 SAMPLE DATA INSERTION COMPLETED.';

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT 'Sample data insertion failed.';
    THROW;

END CATCH;
GO


-- VERIFICATION: RECORD COUNTS

SELECT
    'UserAccount' AS TableName,
    COUNT(*) AS TotalRecords
FROM dbo.UserAccount

UNION ALL

SELECT 'Freelancer', COUNT(*) FROM dbo.Freelancer

UNION ALL

SELECT 'Client', COUNT(*) FROM dbo.Client

UNION ALL

SELECT 'AISkill', COUNT(*) FROM dbo.AISkill

UNION ALL

SELECT 'AIService', COUNT(*) FROM dbo.AIService;
GO

-- Verify user roles

SELECT
    Role,
    COUNT(*) AS TotalUsers
FROM dbo.UserAccount
GROUP BY Role
ORDER BY Role;
GO

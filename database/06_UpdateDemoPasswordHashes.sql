
USE AI_Freelance_Hub;
GO

UPDATE dbo.UserAccount
SET PasswordHash =
N'pbkdf2:sha256:600000$aihub-demo-salt-2026$4f9c8b8c86bef36541b89e3646afaa76ababbd80352327ac51c34f8ce4fc0f77'
WHERE Email LIKE N'%@aifreelance.test';

SELECT
    COUNT(*) AS CorrectedDemoAccounts
FROM dbo.UserAccount
WHERE Email LIKE N'%@aifreelance.test'
AND PasswordHash LIKE N'pbkdf2:sha256:600000$%';
GO

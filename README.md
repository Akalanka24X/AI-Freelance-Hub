# AI Freelance Hub

**AI-Powered Freelance Marketplace**

## 1. Project Overview

AI Freelance Hub is a web-based freelance marketplace that connects clients with freelancers. The system provides project management, freelancer services, proposals, payments, progress monitoring, and administrative management.

## 2. Technologies Used

| Component | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, Flask |
| Database | Microsoft SQL Server |
| Database Connectivity | PyODBC |
| Development Environment | Visual Studio Code |
| Database Management | SQL Server Management Studio (SSMS) |

## 3. Main System Features

**Client**
- Manage client profiles.
- Create and manage projects.
- View and manage freelancer proposals.
- Monitor project progress.
- Manage payments and disputes.

**Freelancer**
- Manage profiles and professional skills.
- Create and manage services.
- Browse available projects.
- Submit project proposals.
- Manage assignments and progress updates.
- View payments and reviews.

**Administrator**
- Manage users.
- Manage projects and services.
- Monitor payments and disputes.
- Manage platform skills.

**Manager**
- Access management reports.
- Monitor platform activities.

## 4. Project Structure

```text
AI-Freelance-Hub/
│
├── application/
│   ├── app/
│   │   ├── routes/
│   │   ├── templates/
│   │   ├── static/
│   │   │   ├── css/
│   │   │   └── js/
│   │   ├── __init__.py
│   │   └── db.py
│   ├── .env.example
│   ├── .gitignore
│   ├── requirements.txt
│   ├── run.py
│   └── test_db_connection.py
│
├── database/
│   ├── 01_CreateDatabase.sql
│   ├── 02_CreateCoreTables.sql
│   ├── 03_CreateSkillAndProjectTables.sql
│   ├── 04_CreateTransactionTables.sql
│   ├── 05_InsertSampleData_Part1.sql
│   ├── 06_UpdateDemoPasswordHashes.sql
│   ├── 07_InsertSampleData_Part2.sql
│   ├── 08_InsertSampleData_Part3.sql
│   ├── 09_CorrectSampleDisputes.sql
│   ├── 10_CreateTriggers.sql
│   ├── 11_CreateFunctions.sql
│   ├── 12_CreateViews.sql
│   └── 13_CreateStoredProcedures.sql
│
├── verification/
│   └── Verify_*.sql
│
└── README.md
```

## 5. System Requirements

Before installing the application, make sure you have:

- Windows 10 or Windows 11.
- Python 3.14.4.
- Microsoft SQL Server Express.
- SQL Server Management Studio (SSMS).
- Microsoft ODBC Driver 18 for SQL Server.
- Visual Studio Code (recommended).

## 6. Database Setup

1. Open SQL Server Management Studio (SSMS).
2. Connect to your SQL Server instance.
3. Open the SQL files from the `database` folder.
4. Execute all 13 SQL scripts in the correct numerical order.
5. The first SQL script (`01_CreateDatabase.sql`) automatically creates the `AI_Freelance_Hub` database.
6. Continue executing the remaining scripts in order.
7. After completing all 13 scripts, execute the SQL files in the `verification` folder.

**SQL Script Execution Order**

| Order | SQL Script |
|---:|---|
| 1 | `01_CreateDatabase.sql` |
| 2 | `02_CreateCoreTables.sql` |
| 3 | `03_CreateSkillAndProjectTables.sql` |
| 4 | `04_CreateTransactionTables.sql` |
| 5 | `05_InsertSampleData_Part1.sql` |
| 6 | `06_UpdateDemoPasswordHashes.sql` |
| 7 | `07_InsertSampleData_Part2.sql` |
| 8 | `08_InsertSampleData_Part3.sql` |
| 9 | `09_CorrectSampleDisputes.sql` |
| 10 | `10_CreateTriggers.sql` |
| 11 | `11_CreateFunctions.sql` |
| 12 | `12_CreateViews.sql` |
| 13 | `13_CreateStoredProcedures.sql` |

**Important Notes:**

- Execute the scripts in numerical order.
- Use a fresh database setup.
- If a script fails, check the error before continuing.
- Do not skip failed scripts.
- Sometimes SSMS may display IntelliSense errors or warnings because of an outdated local cache.

**If IntelliSense errors or warnings appear:**

Press **Ctrl + Shift + R** to refresh the IntelliSense cache, then try again.

If actual SQL execution errors appear in the Messages tab, check the error details before proceeding.

## 7. Application Installation

### Step 1: Open the Project

1. Extract the project files.
2. Open Visual Studio Code.
3. Select the `application` folder (the folder containing `run.py` and `requirements.txt`).

### Step 2: Create a Virtual Environment

Open the VS Code terminal and execute:

```powershell
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

**If PowerShell blocks activation:**

Run the following command to bypass the execution policy for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the virtual environment again:

```powershell
.\.venv\Scripts\Activate.ps1
```

The terminal should now display `(.venv)`.

### Step 4: Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 8. Environment Configuration (.env)

The application requires a `.env` file to store local configuration.

1. Open the VS Code terminal inside the `application` folder.
2. Make sure the virtual environment is activated.
3. Execute the following command to automatically generate a Flask secret key and create the `.env` file:

```powershell
python -c "from pathlib import Path; import secrets; Path('.env').write_text('FLASK_SECRET_KEY='+secrets.token_hex(32)+'\nDB_DRIVER=ODBC Driver 18 for SQL Server\nDB_SERVER=localhost\\SQLEXPRESS\nDB_DATABASE=AI_Freelance_Hub\nDB_TRUST_SERVER_CERTIFICATE=yes\n', encoding='utf-8'); print('.env created successfully')"
```

This command automatically:

- Generates a random Flask secret key.
- Creates the `.env` file.
- Configures the SQL Server driver.
- Sets the database name.
- Configures the local SQL Server connection.

**Note:**

- If your SQL Server instance has a different name, update `DB_SERVER` inside `.env`.
- The application uses Windows Integrated Authentication.
- The Windows account running the application must have permission to access the database.
- Do not upload the `.env` file to GitHub.

## 9. Database Connection Test

Run the following command from the `application` folder:

```powershell
python test_db_connection.py
```

A successful test should display:

- Connected SQL Server name.
- Database name.
- Available database tables.
- Database verification result.

The expected application table count is **17**.

If the connection fails, check:

- SQL Server Express is running.
- `DB_SERVER` in `.env` matches your SQL Server instance.
- The database setup scripts completed successfully.
- ODBC Driver 18 is installed.
- Your Windows account has permission to access the database.

## 10. Run the Application

Execute:

```powershell
python run.py
```

Open your browser and visit:

**http://127.0.0.1:5000**

Keep the terminal open while using the application.

Press `Ctrl + C` in the terminal to stop the server.

## 11. Demo Login Credentials

The following sample accounts are available for testing the different system roles.

| Role | Email | Password |
|---|---|---|
| Freelancer | freelancer.test01@example.com | freelancer12345@ |
| Client | client.test01@example.com | client12345@ |
| Administrator | admin@aifreelance.test | AdminTest@2026! |
| Manager | manager@aifreelance.test | ManagerTest@2026! |

**Note:** These are demonstration accounts created for academic testing. Use them with the sample database provided with the project.

## 12. Troubleshooting

| Problem | Solution |
|---|---|
| Database connection failed | Check SQL Server service and `.env` configuration. |
| ODBC driver error | Install Microsoft ODBC Driver 18. |
| Virtual environment activation error | Use the PowerShell execution-policy bypass command in Section 7. |
| Login unsuccessful | Check that the database sample-data and password scripts completed successfully. |
| Missing database tables | Check the SQL script execution order. |
| IntelliSense errors in SSMS | Press Ctrl + Shift + R to refresh the IntelliSense cache. |
| Application does not start | Check installed dependencies and terminal error messages. |

## 13. Security Notes

- Do not upload `.env` to GitHub.
- Do not share personal database credentials.
- Each installation should generate its own Flask secret key.
- The demo accounts are intended for academic testing only.
- The Flask development server is intended for local testing, not public production deployment.

---

**AI Freelance Hub**

Academic Project – Installation and Testing Guide

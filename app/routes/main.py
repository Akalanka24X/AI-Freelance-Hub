
import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse
from datetime import date

import pyodbc

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for
)

from werkzeug.security import generate_password_hash, check_password_hash

from app import limiter
from app.db import get_connection


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    connection = None
    cursor = None

    stats = None
    database_connected = False

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM dbo.UserAccount) AS TotalUsers,
                (SELECT COUNT(*) FROM dbo.Freelancer) AS TotalFreelancers,
                (SELECT COUNT(*) FROM dbo.Client) AS TotalClients,
                (SELECT COUNT(*) FROM dbo.Project) AS TotalProjects
        """)

        result = cursor.fetchone()

        stats = {
            "users": result.TotalUsers,
            "freelancers": result.TotalFreelancers,
            "clients": result.TotalClients,
            "projects": result.TotalProjects
        }

        database_connected = True

    except pyodbc.Error:
        current_app.logger.exception("Homepage database query failed.")
        stats = None

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "home.html",
        stats=stats,
        database_connected=database_connected
    )


@main_bp.route("/health")
def health():
    connection = None

    try:
        connection = get_connection()

        return jsonify({
            "status": "healthy",
            "database": "connected",
            "application": "AI Freelance Hub"
        })

    except pyodbc.Error:
        current_app.logger.exception("Health check database connection failed.")

        return jsonify({
            "status": "unhealthy",
            "database": "disconnected"
        }), 503

    finally:
        if connection:
            connection.close()


@main_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    # Collect and normalize submitted information

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    role = request.form.get("role", "").strip()

    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    professional_title = request.form.get(
        "professional_title", ""
    ).strip()

    client_type = request.form.get("client_type", "").strip()

    organization_name = request.form.get(
        "organization_name", ""
    ).strip()

    # Validate common fields

    if not 2 <= len(full_name) <= 120:
        flash("Full name must contain between 2 and 120 characters.", "error")
        return render_template("register.html"), 400

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if len(email) > 254 or not re.fullmatch(email_pattern, email):
        flash("Please provide a valid email address.", "error")
        return render_template("register.html"), 400

    # Only public registration roles are permitted

    if role not in ("Freelancer", "Client"):
        flash("Please select a valid account type.", "error")
        return render_template("register.html"), 400

    # Validate password

    if len(password) < 12 or len(password) > 128:
        flash("Password must contain between 12 and 128 characters.", "error")
        return render_template("register.html"), 400

    if password != confirm_password:
        flash("Passwords do not match.", "error")
        return render_template("register.html"), 400

    # Validate freelancer-specific information

    if role == "Freelancer":
        if not 2 <= len(professional_title) <= 120:
            flash("Please provide a valid professional title.", "error")
            return render_template("register.html"), 400

    # Validate client-specific information

    if role == "Client":

        if client_type not in ("Individual", "Organization"):
            flash("Please select a valid client type.", "error")
            return render_template("register.html"), 400

        if client_type == "Organization":
            if not 2 <= len(organization_name) <= 150:
                flash("Please provide a valid organization name.", "error")
                return render_template("register.html"), 400

        else:
            organization_name = None

    # Database registration

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Check whether the email already exists

        cursor.execute(
            """
            SELECT 1
            FROM dbo.UserAccount
            WHERE Email = ?
            """,
            email
        )

        if cursor.fetchone():
            flash("An account with this email already exists.", "error")
            return render_template("register.html"), 409

        # Generate a secure password hash.
        # Never store the original password.

        password_hash = generate_password_hash(
            password,
            method="scrypt"
        )

        # Create the common user account and retrieve its ID

        cursor.execute(
            """
            INSERT INTO dbo.UserAccount
            (
                FullName,
                Email,
                PasswordHash,
                Role
            )
            OUTPUT INSERTED.UserID
            VALUES (?, ?, ?, ?)
            """,
            full_name,
            email,
            password_hash,
            role
        )

        result = cursor.fetchone()

        if result is None:
            raise RuntimeError("User account ID was not returned.")

        user_id = int(result[0])

        # Create the corresponding role-specific profile

        if role == "Freelancer":

            cursor.execute(
                """
                INSERT INTO dbo.Freelancer
                (
                    FreelancerID,
                    ProfessionalTitle
                )
                VALUES (?, ?)
                """,
                user_id,
                professional_title
            )

        elif role == "Client":

            cursor.execute(
                """
                INSERT INTO dbo.Client
                (
                    ClientID,
                    ClientType,
                    OrganizationName
                )
                VALUES (?, ?, ?)
                """,
                user_id,
                client_type,
                organization_name
            )

        # Commit both inserts together

        connection.commit()

        current_app.logger.info(
            "New %s account registered with UserID %s.",
            role,
            user_id
        )

        flash(
            "Your account has been created successfully. You can now log in.",
            "success"
        )

        return redirect(url_for("main.home"))

    except pyodbc.IntegrityError as error:

        if connection:
            connection.rollback()

        error_text = str(error)

        if "2601" in error_text or "2627" in error_text:
            flash("An account with this email already exists.", "error")
        else:
            flash(
                "Registration could not be completed because of a database constraint.",
                "error"
            )

        current_app.logger.warning(
            "Registration rejected by a database integrity constraint."
        )

        return render_template("register.html"), 409

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Database error occurred during registration."
        )

        flash(
            "A database error prevented registration. Please try again.",
            "error"
        )

        return render_template("register.html"), 500

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Unexpected registration error."
        )

        flash(
            "Registration could not be completed. Please try again.",
            "error"
        )

        return render_template("register.html"), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per 15 minutes", methods=["POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password or len(password) > 128:
        flash("Invalid email or password.", "error")
        return render_template("login.html"), 401

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                UserID,
                FullName,
                Email,
                PasswordHash,
                Role,
                AccountStatus
            FROM dbo.UserAccount
            WHERE Email = ?
            """,
            email
        )

        user = cursor.fetchone()

        # Verify account credentials.

        if user is None or not check_password_hash(
            user.PasswordHash, password
        ):
            flash("Invalid email or password.", "error")
            return render_template("login.html"), 401

        # Only active accounts are allowed to log in.

        if user.AccountStatus != "Active":

            current_app.logger.warning(
                "Login blocked for UserID %s because account status is %s.",
                user.UserID,
                user.AccountStatus
            )

            flash(
                "Your account is currently "
                + user.AccountStatus.lower()
                + ". Please contact the platform administrator.",
                "error"
            )

            return render_template("login.html"), 403

        # Create a new authenticated session.

        session.clear()

        session["user_id"] = int(user.UserID)
        session["user_name"] = user.FullName
        session["user_role"] = user.Role

        current_app.logger.info(
            "User %s logged in successfully.",
            user.UserID
        )

        flash("Welcome back, " + user.FullName + "!", "success")

        return redirect(url_for("main.home"))

    except pyodbc.Error:

        current_app.logger.exception(
            "Login database operation failed."
        )

        flash(
            "Login could not be completed. Please try again.",
            "error"
        )

        return render_template("login.html"), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()

    flash("You have been logged out successfully.", "success")

    return redirect(url_for("main.home"))


@main_bp.route("/dashboard")
def dashboard():

    if not session.get("user_id"):
        flash("Please login to access your dashboard.", "error")
        return redirect(url_for("main.login"))

    user_id = session["user_id"]
    role = session.get("user_role")

    connection = None
    cursor = None
    stats = {}

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if role == "Client":

            cursor.execute(
                """
                DECLARE @ClientID INT = ?;

                SELECT
                    COUNT(DISTINCT p.ProjectID) AS TotalProjects,

                    COUNT(DISTINCT CASE
                        WHEN p.ProjectStatus = 'InProgress'
                        THEN p.ProjectID
                    END) AS InProgressProjects,

                    COUNT(DISTINCT CASE
                        WHEN p.ProjectStatus = 'Completed'
                        THEN p.ProjectID
                    END) AS CompletedProjects,

                    COUNT(DISTINCT pr.ProposalID) AS ProposalsReceived,

                    COUNT(DISTINCT CASE
                        WHEN pr.ProposalStatus = 'Accepted'
                        THEN pr.ProposalID
                    END) AS AcceptedProposals,

                    COUNT(DISTINCT CASE
                        WHEN pr.ProposalStatus = 'Rejected'
                        THEN pr.ProposalID
                    END) AS RejectedProposals,

                    COALESCE((
                        SELECT SUM(pay.Amount)
                        FROM dbo.Payment pay
                        INNER JOIN dbo.Assignment a
                            ON a.AssignmentID = pay.AssignmentID
                        INNER JOIN dbo.Proposal pr2
                            ON pr2.ProposalID = a.ProposalID
                        INNER JOIN dbo.Project p2
                            ON p2.ProjectID = pr2.ProjectID
                        WHERE p2.ClientID = @ClientID
                          AND pay.PaymentStatus = 'Completed'
                    ), 0) AS CompletedPaymentAmount,

                    COALESCE((
                        SELECT SUM(pay.Amount)
                        FROM dbo.Payment pay
                        INNER JOIN dbo.Assignment a
                            ON a.AssignmentID = pay.AssignmentID
                        INNER JOIN dbo.Proposal pr2
                            ON pr2.ProposalID = a.ProposalID
                        INNER JOIN dbo.Project p2
                            ON p2.ProjectID = pr2.ProjectID
                        WHERE p2.ClientID = @ClientID
                          AND pay.PaymentStatus = 'Pending'
                    ), 0) AS PendingPaymentAmount

                FROM dbo.Project p
                LEFT JOIN dbo.Proposal pr
                    ON pr.ProjectID = p.ProjectID
                WHERE p.ClientID = @ClientID;
                """,
                user_id
            )

            result = cursor.fetchone()

            stats = {
                "total_projects": result.TotalProjects,
                "in_progress_projects": result.InProgressProjects,
                "completed_projects": result.CompletedProjects,
                "proposals_received": result.ProposalsReceived,
                "accepted_proposals": result.AcceptedProposals,
                "rejected_proposals": result.RejectedProposals,
                "completed_payment_amount": float(result.CompletedPaymentAmount),
                "pending_payment_amount": float(result.PendingPaymentAmount)
            }

        elif role == "Freelancer":

            cursor.execute(
                """
                DECLARE @FreelancerID INT = ?;

                SELECT
                    (SELECT COUNT(*)
                     FROM dbo.FreelancerService
                     WHERE FreelancerID = @FreelancerID
                       AND IsActive = 1) AS ActiveServices,

                    (SELECT COUNT(*)
                     FROM dbo.Proposal
                     WHERE FreelancerID = @FreelancerID) AS TotalProposals,

                    (SELECT COUNT(*)
                     FROM dbo.Proposal
                     WHERE FreelancerID = @FreelancerID
                       AND ProposalStatus = 'Accepted') AS AcceptedProposals,

                    (SELECT COUNT(*)
                     FROM dbo.Assignment a
                     INNER JOIN dbo.Proposal p
                         ON p.ProposalID = a.ProposalID
                     WHERE p.FreelancerID = @FreelancerID
                       AND a.AssignmentStatus = 'Active') AS ActiveAssignments,

                    (SELECT COUNT(*)
                     FROM dbo.Assignment a
                     INNER JOIN dbo.Proposal p
                         ON p.ProposalID = a.ProposalID
                     WHERE p.FreelancerID = @FreelancerID
                       AND a.AssignmentStatus = 'Completed') AS CompletedAssignments,

                    (SELECT COALESCE(SUM(pay.Amount), 0)
                     FROM dbo.Payment pay
                     INNER JOIN dbo.Assignment a
                         ON a.AssignmentID = pay.AssignmentID
                     INNER JOIN dbo.Proposal p
                         ON p.ProposalID = a.ProposalID
                     WHERE p.FreelancerID = @FreelancerID
                       AND pay.PaymentStatus = 'Completed') AS CompletedPaymentAmount,

                    (SELECT COALESCE(SUM(pay.Amount), 0)
                     FROM dbo.Payment pay
                     INNER JOIN dbo.Assignment a
                         ON a.AssignmentID = pay.AssignmentID
                     INNER JOIN dbo.Proposal p
                         ON p.ProposalID = a.ProposalID
                     WHERE p.FreelancerID = @FreelancerID
                       AND pay.PaymentStatus = 'Pending') AS PendingPaymentAmount;
                """,
                user_id
            )

            result = cursor.fetchone()

            stats = {
                "active_services": result.ActiveServices,
                "total_proposals": result.TotalProposals,
                "accepted_proposals": result.AcceptedProposals,
                "active_assignments": result.ActiveAssignments,
                "completed_assignments": result.CompletedAssignments,
                "completed_payment_amount": float(result.CompletedPaymentAmount),
                "pending_payment_amount": float(result.PendingPaymentAmount)
            }

        elif role in ["Administrator", "Manager"]:

            cursor.execute(
                """
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM dbo.UserAccount
                        WHERE AccountStatus = 'Active'
                    ) AS ActiveUsers,

                    (
                        SELECT COUNT(*)
                        FROM dbo.UserAccount
                        WHERE Role = 'Freelancer'
                          AND AccountStatus = 'Active'
                    ) AS ActiveFreelancers,

                    (
                        SELECT COUNT(*)
                        FROM dbo.UserAccount
                        WHERE Role = 'Client'
                          AND AccountStatus = 'Active'
                    ) AS ActiveClients,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Project
                    ) AS TotalProjects,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Dispute
                        WHERE DisputeStatus = 'Open'
                    ) AS OpenDisputes,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Dispute
                        WHERE DisputeStatus = 'UnderReview'
                    ) AS DisputesUnderReview,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Dispute
                        WHERE DisputeStatus = 'Resolved'
                    ) AS ResolvedDisputes,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Dispute
                        WHERE DisputeStatus = 'Rejected'
                    ) AS RejectedDisputes,

                    (
                        SELECT COUNT(*)
                        FROM dbo.Dispute
                        WHERE DisputeStatus = 'Closed'
                    ) AS ClosedDisputes;
                """
            )

            result = cursor.fetchone()

            stats = {
                "active_users": result.ActiveUsers,
                "active_freelancers": result.ActiveFreelancers,
                "active_clients": result.ActiveClients,
                "total_projects": result.TotalProjects,
                "open_disputes": result.OpenDisputes,
                "disputes_under_review": result.DisputesUnderReview,
                "resolved_disputes": result.ResolvedDisputes,
                "rejected_disputes": result.RejectedDisputes,
                "closed_disputes": result.ClosedDisputes
            }

        else:
            session.clear()
            flash("Please login with a valid account.", "error")
            return redirect(url_for("main.login"))

    except pyodbc.Error:

        current_app.logger.exception(
            "Dashboard database query failed."
        )

        flash("Unable to load dashboard information.", "error")
        return redirect(url_for("main.home"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template("dashboard.html", stats=stats)



@main_bp.route("/admin/disputes")
def admin_disputes():

    if not session.get("user_id"):
        flash("Please login to access dispute management.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") not in ["Administrator", "Manager"]:
        flash("You are not authorized to access dispute management.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                d.DisputeID,
                d.AssignmentID,
                d.RaisedByUserID,
                d.ResolvedByUserID,
                d.Subject,
                d.Description,
                d.DisputeStatus,
                d.Resolution,
                d.CreatedAt,
                d.ResolvedAt,
                p.ProjectTitle,
                freelancer_user.FullName AS FreelancerName,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    client_user.FullName
                ) AS ClientName,
                raised_by.FullName AS RaisedByName,
                resolved_by.FullName AS ResolvedByName
            FROM dbo.Dispute d
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = d.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount freelancer_user
                ON freelancer_user.UserID = pr.FreelancerID
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount client_user
                ON client_user.UserID = c.ClientID
            INNER JOIN dbo.UserAccount raised_by
                ON raised_by.UserID = d.RaisedByUserID
            LEFT JOIN dbo.UserAccount resolved_by
                ON resolved_by.UserID = d.ResolvedByUserID
            ORDER BY
                CASE d.DisputeStatus
                    WHEN 'Open' THEN 1
                    WHEN 'UnderReview' THEN 2
                    WHEN 'Resolved' THEN 3
                    WHEN 'Rejected' THEN 4
                    WHEN 'Closed' THEN 5
                    ELSE 6
                END,
                d.CreatedAt DESC
            """
        )

        disputes = []

        for row in cursor.fetchall():
            disputes.append({
                "dispute_id": row.DisputeID,
                "assignment_id": row.AssignmentID,
                "project_title": row.ProjectTitle,
                "freelancer_name": row.FreelancerName,
                "client_name": row.ClientName,
                "raised_by": row.RaisedByName,
                "raised_by_user_id": row.RaisedByUserID,
                "subject": row.Subject,
                "description": row.Description,
                "status": row.DisputeStatus,
                "resolution": row.Resolution,
                "created_at": row.CreatedAt,
                "resolved_at": row.ResolvedAt,
                "resolved_by": row.ResolvedByName
            })

        return render_template(
            "admin_disputes.html",
            disputes=disputes
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Administrator dispute retrieval failed."
        )

        flash("Unable to load dispute management.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/admin/users", methods=["GET", "POST"])
def admin_users():

    if not session.get("user_id"):
        flash("Please login to manage user accounts.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Administrator":
        flash("Only administrators can manage user accounts.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Process account status updates.

        if request.method == "POST":

            try:
                target_user_id = int(
                    request.form.get("user_id", "")
                )
            except (TypeError, ValueError):
                flash("Invalid user account selected.", "error")
                return redirect(url_for("main.admin_users"))

            new_status = request.form.get(
                "account_status", ""
            ).strip()

            if target_user_id <= 0:
                flash("Invalid user account selected.", "error")
                return redirect(url_for("main.admin_users"))

            if new_status not in ("Active", "Inactive", "Suspended"):
                flash("Invalid account status selected.", "error")
                return redirect(url_for("main.admin_users"))

            cursor.execute(
                """
                UPDATE dbo.UserAccount
                SET AccountStatus = ?
                WHERE UserID = ?
                  AND Role IN ('Freelancer', 'Client')
                """,
                new_status,
                target_user_id
            )

            if cursor.rowcount == 1:

                connection.commit()

                current_app.logger.info(
                    "Administrator %s changed account status for UserID %s to %s.",
                    session["user_id"],
                    target_user_id,
                    new_status
                )

                flash(
                    "Account status updated successfully.",
                    "success"
                )

            else:
                connection.rollback()

                flash(
                    "The selected Freelancer or Client account was not found.",
                    "error"
                )

            return redirect(url_for("main.admin_users"))

        # Search accounts by name or email.

        search_query = request.args.get("q", "").strip()

        if search_query:

            search_pattern = "%" + search_query + "%"

            cursor.execute(
                """
                SELECT
                    UserID,
                    FullName,
                    Email,
                    Role,
                    AccountStatus,
                    CreatedAt,
                    LastLoginAt
                FROM dbo.UserAccount
                WHERE Role IN ('Freelancer', 'Client')
                  AND (
                      FullName LIKE ?
                      OR Email LIKE ?
                  )
                ORDER BY CreatedAt DESC, FullName
                """,
                search_pattern,
                search_pattern
            )

        else:

            cursor.execute(
                """
                SELECT
                    UserID,
                    FullName,
                    Email,
                    Role,
                    AccountStatus,
                    CreatedAt,
                    LastLoginAt
                FROM dbo.UserAccount
                WHERE Role IN ('Freelancer', 'Client')
                ORDER BY CreatedAt DESC, FullName
                """
            )

        users = []

        for row in cursor.fetchall():

            users.append({
                "user_id": row.UserID,
                "full_name": row.FullName,
                "email": row.Email,
                "role": row.Role,
                "account_status": row.AccountStatus,
                "created_at": row.CreatedAt,
                "last_login_at": row.LastLoginAt
            })

        return render_template(
            "admin_users.html",
            users=users,
            search_query=search_query
        )

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Admin user management database operation failed."
        )

        flash(
            "Unable to complete user account management.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/admin/skills", methods=["GET", "POST"])
def admin_skills():

    if not session.get("user_id"):
        flash("Please login to manage AI skills.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Administrator":
        flash("Only administrators can manage AI skills.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            action = request.form.get("action", "").strip()

            # Add or edit an AI skill.

            if action in ("add", "edit"):

                skill_name = request.form.get(
                    "skill_name", ""
                ).strip()

                skill_description = request.form.get(
                    "skill_description", ""
                ).strip() or None

                skill_category = request.form.get(
                    "skill_category", ""
                ).strip()

                errors = []

                if not 1 <= len(skill_name) <= 100:
                    errors.append(
                        "Skill name must contain 1 to 100 characters."
                    )

                if skill_description and len(skill_description) > 500:
                    errors.append(
                        "Skill description cannot exceed 500 characters."
                    )

                if not 1 <= len(skill_category) <= 80:
                    errors.append(
                        "Skill category must contain 1 to 80 characters."
                    )

                skill_id = None

                if action == "edit":

                    try:
                        skill_id = int(
                            request.form.get("skill_id", "")
                        )

                        if skill_id <= 0:
                            errors.append("Invalid skill selected.")

                    except (TypeError, ValueError):
                        errors.append("Invalid skill selected.")

                if errors:
                    for error in errors:
                        flash(error, "error")

                    return redirect(url_for("main.admin_skills"))

                if action == "add":

                    cursor.execute(
                        """
                        INSERT INTO dbo.AISkill
                        (
                            SkillName,
                            SkillDescription,
                            SkillCategory
                        )
                        VALUES (?, ?, ?)
                        """,
                        skill_name,
                        skill_description,
                        skill_category
                    )

                    connection.commit()

                    current_app.logger.info(
                        "Administrator %s created an AI skill.",
                        session["user_id"]
                    )

                    flash(
                        "AI skill added successfully.",
                        "success"
                    )

                else:

                    cursor.execute(
                        """
                        SELECT SkillID
                        FROM dbo.AISkill
                        WHERE SkillID = ?
                        """,
                        skill_id
                    )

                    if cursor.fetchone() is None:
                        flash("The selected AI skill was not found.", "error")
                        return redirect(url_for("main.admin_skills"))

                    cursor.execute(
                        """
                        UPDATE dbo.AISkill
                        SET
                            SkillName = ?,
                            SkillDescription = ?,
                            SkillCategory = ?
                        WHERE SkillID = ?
                        """,
                        skill_name,
                        skill_description,
                        skill_category,
                        skill_id
                    )

                    connection.commit()

                    current_app.logger.info(
                        "Administrator %s updated AI SkillID %s.",
                        session["user_id"],
                        skill_id
                    )

                    flash(
                        "AI skill updated successfully.",
                        "success"
                    )

                return redirect(url_for("main.admin_skills"))

            # Activate or deactivate an AI skill.

            elif action == "status":

                try:
                    skill_id = int(
                        request.form.get("skill_id", "")
                    )
                except (TypeError, ValueError):
                    skill_id = None

                active_raw = request.form.get(
                    "is_active", ""
                ).strip()

                if not skill_id or skill_id <= 0:
                    flash("Invalid skill selected.", "error")
                    return redirect(url_for("main.admin_skills"))

                if active_raw not in ("0", "1"):
                    flash("Invalid skill status selected.", "error")
                    return redirect(url_for("main.admin_skills"))

                cursor.execute(
                    """
                    SELECT SkillID
                    FROM dbo.AISkill
                    WHERE SkillID = ?
                    """,
                    skill_id
                )

                if cursor.fetchone() is None:
                    flash("The selected AI skill was not found.", "error")
                    return redirect(url_for("main.admin_skills"))

                cursor.execute(
                    """
                    UPDATE dbo.AISkill
                    SET IsActive = ?
                    WHERE SkillID = ?
                    """,
                    int(active_raw),
                    skill_id
                )

                connection.commit()

                status_text = (
                    "activated" if active_raw == "1"
                    else "deactivated"
                )

                current_app.logger.info(
                    "Administrator %s %s AI SkillID %s.",
                    session["user_id"],
                    status_text,
                    skill_id
                )

                flash(
                    "AI skill " + status_text + " successfully.",
                    "success"
                )

                return redirect(url_for("main.admin_skills"))

            else:
                flash("Invalid skill management action.", "error")
                return redirect(url_for("main.admin_skills"))

        # Retrieve AI skills, with optional search.

        search_query = request.args.get("q", "").strip()

        if search_query:

            search_pattern = "%" + search_query + "%"

            cursor.execute(
                """
                SELECT
                    SkillID,
                    SkillName,
                    SkillDescription,
                    SkillCategory,
                    IsActive,
                    CreatedAt
                FROM dbo.AISkill
                WHERE SkillName LIKE ?
                   OR SkillCategory LIKE ?
                ORDER BY SkillCategory, SkillName
                """,
                search_pattern,
                search_pattern
            )

        else:

            cursor.execute(
                """
                SELECT
                    SkillID,
                    SkillName,
                    SkillDescription,
                    SkillCategory,
                    IsActive,
                    CreatedAt
                FROM dbo.AISkill
                ORDER BY SkillCategory, SkillName
                """
            )

        skills = []

        for row in cursor.fetchall():

            skills.append({
                "skill_id": row.SkillID,
                "skill_name": row.SkillName,
                "skill_description": row.SkillDescription,
                "skill_category": row.SkillCategory,
                "is_active": row.IsActive,
                "created_at": row.CreatedAt
            })

        return render_template(
            "admin_skills.html",
            skills=skills,
            search_query=search_query
        )

    except pyodbc.IntegrityError as error:

        if connection:
            connection.rollback()

        error_text = str(error)

        if "2601" in error_text or "2627" in error_text:
            flash(
                "An AI skill with this name already exists.",
                "error"
            )
        else:
            current_app.logger.exception(
                "AI skill integrity constraint failed."
            )
            flash(
                "The AI skill could not be saved because of a database constraint.",
                "error"
            )

        return redirect(url_for("main.admin_skills"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Administrator AI skill management failed."
        )

        flash(
            "Unable to complete AI skill management.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/admin/services", methods=["GET", "POST"])
def admin_services():

    if not session.get("user_id"):
        flash("Please login to manage AI services.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Administrator":
        flash("Only administrators can manage AI services.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            action = request.form.get("action", "").strip()

            # Add or edit an AI service.

            if action in ("add", "edit"):

                service_name = request.form.get(
                    "service_name", ""
                ).strip()

                service_description = request.form.get(
                    "service_description", ""
                ).strip() or None

                service_category = request.form.get(
                    "service_category", ""
                ).strip()

                errors = []

                if not 1 <= len(service_name) <= 120:
                    errors.append(
                        "Service name must contain 1 to 120 characters."
                    )

                if service_description and len(service_description) > 500:
                    errors.append(
                        "Service description cannot exceed 500 characters."
                    )

                if not 1 <= len(service_category) <= 80:
                    errors.append(
                        "Service category must contain 1 to 80 characters."
                    )

                service_id = None

                if action == "edit":

                    try:
                        service_id = int(
                            request.form.get("service_id", "")
                        )

                        if service_id <= 0:
                            errors.append("Invalid service selected.")

                    except (TypeError, ValueError):
                        errors.append("Invalid service selected.")

                if errors:
                    for error in errors:
                        flash(error, "error")

                    return redirect(url_for("main.admin_services"))

                if action == "add":

                    cursor.execute(
                        """
                        INSERT INTO dbo.AIService
                        (
                            ServiceName,
                            ServiceDescription,
                            ServiceCategory
                        )
                        VALUES (?, ?, ?)
                        """,
                        service_name,
                        service_description,
                        service_category
                    )

                    connection.commit()

                    current_app.logger.info(
                        "Administrator %s created an AI service.",
                        session["user_id"]
                    )

                    flash(
                        "AI service added successfully.",
                        "success"
                    )

                else:

                    cursor.execute(
                        """
                        SELECT ServiceID
                        FROM dbo.AIService
                        WHERE ServiceID = ?
                        """,
                        service_id
                    )

                    if cursor.fetchone() is None:
                        flash(
                            "The selected AI service was not found.",
                            "error"
                        )
                        return redirect(url_for("main.admin_services"))

                    cursor.execute(
                        """
                        UPDATE dbo.AIService
                        SET
                            ServiceName = ?,
                            ServiceDescription = ?,
                            ServiceCategory = ?
                        WHERE ServiceID = ?
                        """,
                        service_name,
                        service_description,
                        service_category,
                        service_id
                    )

                    connection.commit()

                    current_app.logger.info(
                        "Administrator %s updated AI ServiceID %s.",
                        session["user_id"],
                        service_id
                    )

                    flash(
                        "AI service updated successfully.",
                        "success"
                    )

                return redirect(url_for("main.admin_services"))

            # Activate or deactivate an AI service.

            elif action == "status":

                try:
                    service_id = int(
                        request.form.get("service_id", "")
                    )
                except (TypeError, ValueError):
                    service_id = None

                active_raw = request.form.get(
                    "is_active", ""
                ).strip()

                if not service_id or service_id <= 0:
                    flash("Invalid service selected.", "error")
                    return redirect(url_for("main.admin_services"))

                if active_raw not in ("0", "1"):
                    flash("Invalid service status selected.", "error")
                    return redirect(url_for("main.admin_services"))

                cursor.execute(
                    """
                    SELECT ServiceID
                    FROM dbo.AIService
                    WHERE ServiceID = ?
                    """,
                    service_id
                )

                if cursor.fetchone() is None:
                    flash(
                        "The selected AI service was not found.",
                        "error"
                    )
                    return redirect(url_for("main.admin_services"))

                cursor.execute(
                    """
                    UPDATE dbo.AIService
                    SET IsActive = ?
                    WHERE ServiceID = ?
                    """,
                    int(active_raw),
                    service_id
                )

                connection.commit()

                status_text = (
                    "activated" if active_raw == "1"
                    else "deactivated"
                )

                current_app.logger.info(
                    "Administrator %s %s AI ServiceID %s.",
                    session["user_id"],
                    status_text,
                    service_id
                )

                flash(
                    "AI service " + status_text + " successfully.",
                    "success"
                )

                return redirect(url_for("main.admin_services"))

            else:
                flash("Invalid service management action.", "error")
                return redirect(url_for("main.admin_services"))

        # Retrieve AI services, with optional search.

        search_query = request.args.get("q", "").strip()

        if search_query:

            search_pattern = "%" + search_query + "%"

            cursor.execute(
                """
                SELECT
                    ServiceID,
                    ServiceName,
                    ServiceDescription,
                    ServiceCategory,
                    IsActive
                FROM dbo.AIService
                WHERE ServiceName LIKE ?
                   OR ServiceCategory LIKE ?
                ORDER BY ServiceCategory, ServiceName
                """,
                search_pattern,
                search_pattern
            )

        else:

            cursor.execute(
                """
                SELECT
                    ServiceID,
                    ServiceName,
                    ServiceDescription,
                    ServiceCategory,
                    IsActive
                FROM dbo.AIService
                ORDER BY ServiceCategory, ServiceName
                """
            )

        services = []

        for row in cursor.fetchall():

            services.append({
                "service_id": row.ServiceID,
                "service_name": row.ServiceName,
                "service_description": row.ServiceDescription,
                "service_category": row.ServiceCategory,
                "is_active": row.IsActive
            })

        return render_template(
            "admin_services.html",
            services=services,
            search_query=search_query
        )

    except pyodbc.IntegrityError as error:

        if connection:
            connection.rollback()

        error_text = str(error)

        if "2601" in error_text or "2627" in error_text:
            flash(
                "An AI service with this name already exists.",
                "error"
            )
        else:
            current_app.logger.exception(
                "AI service integrity constraint failed."
            )
            flash(
                "The AI service could not be saved because of a database constraint.",
                "error"
            )

        return redirect(url_for("main.admin_services"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Administrator AI service management failed."
        )

        flash(
            "Unable to complete AI service management.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/admin/payments", methods=["GET", "POST"])
def admin_payments():

    if not session.get("user_id"):
        flash("Please login to manage payments.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Administrator":
        flash("Only administrators can manage payments.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            action = request.form.get("action", "").strip()
            return_query = request.form.get(
                "search_query", ""
            ).strip()[:100]
            return_status = request.form.get(
                "status_filter", ""
            ).strip()

            if action != "status":
                flash("Invalid payment management action.", "error")
                return redirect(url_for("main.admin_payments"))

            try:
                payment_id = int(request.form.get("payment_id", ""))
            except (TypeError, ValueError):
                payment_id = None

            new_status = request.form.get(
                "payment_status", ""
            ).strip()

            reason = request.form.get("reason", "").strip()

            if not payment_id or payment_id <= 0:
                flash("Invalid payment selected.", "error")
                return redirect(url_for("main.admin_payments"))

            if new_status not in ("Failed", "Refunded"):
                flash("Invalid payment status selected.", "error")
                return redirect(url_for("main.admin_payments"))

            if not 3 <= len(reason) <= 500:
                flash(
                    "Please provide a reason between 3 and 500 characters.",
                    "error"
                )
                return redirect(url_for(
                    "main.admin_payments",
                    q=return_query,
                    status=return_status
                ))

            # Only Pending -> Failed and Completed -> Refunded
            # transitions are allowed.

            expected_status = {
                "Failed": "Pending",
                "Refunded": "Completed"
            }[new_status]

            cursor.execute(
                """
                SELECT PaymentStatus, Notes
                FROM dbo.Payment WITH (UPDLOCK, HOLDLOCK)
                WHERE PaymentID = ?
                """,
                payment_id
            )

            payment = cursor.fetchone()

            if payment is None:
                connection.rollback()
                flash("The selected payment was not found.", "error")
                return redirect(url_for(
                    "main.admin_payments",
                    q=return_query,
                    status=return_status
                ))

            if payment.PaymentStatus != expected_status:
                connection.rollback()
                flash(
                    "This payment cannot be changed from its current status.",
                    "error"
                )
                return redirect(url_for(
                    "main.admin_payments",
                    q=return_query,
                    status=return_status
                ))

            # Preserve existing notes and append an administrative
            # status-change record.

            audit_note = (
                "Admin UserID "
                + str(session["user_id"])
                + " changed payment status to "
                + new_status
                + ": "
                + reason
            )

            existing_notes = payment.Notes or ""

            updated_notes = (
                existing_notes + "\n" + audit_note
                if existing_notes
                else audit_note
            )

            if len(updated_notes) > 1000:
                connection.rollback()
                flash(
                    "The payment notes are full. The status change "
                    "cannot be recorded safely.",
                    "error"
                )
                return redirect(url_for(
                    "main.admin_payments",
                    q=return_query,
                    status=return_status
                ))

            cursor.execute(
                """
                UPDATE dbo.Payment
                SET
                    PaymentStatus = ?,
                    Notes = ?
                WHERE PaymentID = ?
                  AND PaymentStatus = ?
                """,
                new_status,
                updated_notes,
                payment_id,
                expected_status
            )

            if cursor.rowcount != 1:
                connection.rollback()
                flash(
                    "The payment changed before the update. Please refresh.",
                    "error"
                )
                return redirect(url_for(
                    "main.admin_payments",
                    q=return_query,
                    status=return_status
                ))

            connection.commit()

            current_app.logger.info(
                "Administrator %s changed PaymentID %s from %s to %s.",
                session["user_id"],
                payment_id,
                expected_status,
                new_status
            )

            flash(
                "Payment status updated successfully.",
                "success"
            )

            return redirect(url_for(
                "main.admin_payments",
                q=return_query,
                status=return_status
            ))

        # Payment status summary.

        cursor.execute(
            """
            SELECT
                PaymentStatus,
                COUNT(*) AS PaymentCount,
                COALESCE(SUM(Amount), 0) AS TotalAmount
            FROM dbo.Payment
            GROUP BY PaymentStatus
            """
        )

        payment_summary = {
            "Pending": {"count": 0, "amount": 0},
            "Completed": {"count": 0, "amount": 0},
            "Failed": {"count": 0, "amount": 0},
            "Refunded": {"count": 0, "amount": 0}
        }

        for row in cursor.fetchall():
            payment_summary[row.PaymentStatus] = {
                "count": row.PaymentCount,
                "amount": row.TotalAmount
            }

        # Payment search and status filter.

        search_query = request.args.get("q", "").strip()[:100]
        status_filter = request.args.get("status", "").strip()

        allowed_statuses = (
            "", "Pending", "Completed", "Failed", "Refunded"
        )

        if status_filter not in allowed_statuses:
            status_filter = ""

        sql = """
            SELECT
                pay.PaymentID,
                pay.AssignmentID,
                pay.Amount,
                pay.PaymentDate,
                pay.PaymentMethod,
                pay.PaymentStatus,
                pay.TransactionReference,
                pay.Notes,
                p.ProjectTitle,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    client_user.FullName
                ) AS ClientName,
                freelancer_user.FullName AS FreelancerName
            FROM dbo.Payment pay
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = pay.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount freelancer_user
                ON freelancer_user.UserID = pr.FreelancerID
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount client_user
                ON client_user.UserID = c.ClientID
            WHERE 1 = 1
        """

        params = []

        if status_filter:
            sql += " AND pay.PaymentStatus = ?"
            params.append(status_filter)

        if search_query:

            search_pattern = "%" + search_query + "%"

            sql += """
                AND (
                    CAST(pay.PaymentID AS NVARCHAR(20)) LIKE ?
                    OR pay.TransactionReference LIKE ?
                    OR p.ProjectTitle LIKE ?
                    OR client_user.FullName LIKE ?
                    OR c.OrganizationName LIKE ?
                    OR freelancer_user.FullName LIKE ?
                )
            """

            params.extend([search_pattern] * 6)

        sql += " ORDER BY pay.PaymentDate DESC, pay.PaymentID DESC"

        cursor.execute(sql, *params)

        payments = []

        for row in cursor.fetchall():

            payments.append({
                "payment_id": row.PaymentID,
                "assignment_id": row.AssignmentID,
                "amount": row.Amount,
                "payment_date": row.PaymentDate,
                "payment_method": row.PaymentMethod,
                "payment_status": row.PaymentStatus,
                "transaction_reference": row.TransactionReference,
                "notes": row.Notes,
                "project_title": row.ProjectTitle,
                "client_name": row.ClientName,
                "freelancer_name": row.FreelancerName
            })

        return render_template(
            "admin_payments.html",
            payments=payments,
            payment_summary=payment_summary,
            search_query=search_query,
            status_filter=status_filter
        )

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Administrator payment management database operation failed."
        )

        flash(
            "Unable to complete payment management.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/admin/projects")
def admin_projects():

    if not session.get("user_id"):
        flash("Please login to access project monitoring.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Administrator":
        flash("Only administrators can access project monitoring.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Project and proposal summary statistics.

        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*)
                 FROM dbo.Project) AS TotalProjects,

                (SELECT COUNT(*)
                 FROM dbo.Project
                 WHERE ProjectStatus = 'Open') AS OpenProjects,

                (SELECT COUNT(*)
                 FROM dbo.Project
                 WHERE ProjectStatus = 'InProgress') AS InProgressProjects,

                (SELECT COUNT(*)
                 FROM dbo.Project
                 WHERE ProjectStatus = 'Completed') AS CompletedProjects,

                (SELECT COUNT(*)
                 FROM dbo.Proposal) AS TotalProposals,

                (SELECT COUNT(*)
                 FROM dbo.Proposal
                 WHERE ProposalStatus = 'Accepted') AS AcceptedProposals,

                (SELECT COUNT(*)
                 FROM dbo.Proposal
                 WHERE ProposalStatus = 'Rejected') AS RejectedProposals,

                (SELECT COUNT(*)
                 FROM dbo.Assignment
                 WHERE AssignmentStatus = 'Active') AS ActiveAssignments,

                (SELECT COUNT(*)
                 FROM dbo.Assignment
                 WHERE AssignmentStatus = 'Completed') AS CompletedAssignments
            """
        )

        result = cursor.fetchone()

        summary = {
            "total_projects": result.TotalProjects,
            "open_projects": result.OpenProjects,
            "in_progress_projects": result.InProgressProjects,
            "completed_projects": result.CompletedProjects,
            "total_proposals": result.TotalProposals,
            "accepted_proposals": result.AcceptedProposals,
            "rejected_proposals": result.RejectedProposals,
            "active_assignments": result.ActiveAssignments,
            "completed_assignments": result.CompletedAssignments
        }

        # Search and filters.

        search_query = request.args.get("q", "").strip()[:100]
        project_filter = request.args.get(
            "project_status", ""
        ).strip()
        proposal_filter = request.args.get(
            "proposal_status", ""
        ).strip()

        allowed_project_statuses = (
            "", "Open", "InProgress", "Completed"
        )

        allowed_proposal_statuses = (
            "", "Accepted", "Rejected"
        )

        if project_filter not in allowed_project_statuses:
            project_filter = ""

        if proposal_filter not in allowed_proposal_statuses:
            proposal_filter = ""

        # Retrieve projects, proposals and assignments.

        sql = """
            SELECT
                p.ProjectID,
                p.ProjectTitle,
                p.BudgetMin,
                p.BudgetMax,
                p.CurrencyCode,
                p.Deadline,
                p.ProjectStatus,
                p.CreatedAt,
                p.PublishedAt,

                c.ClientID,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    client_user.FullName
                ) AS ClientName,

                pr.ProposalID,
                pr.FreelancerID,
                freelancer_user.FullName AS FreelancerName,
                pr.ProposedAmount,
                pr.EstimatedDurationDays,
                pr.ProposalStatus,
                pr.SubmittedAt,

                a.AssignmentID,
                a.AgreedAmount,
                a.StartDate,
                a.ExpectedEndDate,
                a.ActualEndDate,
                a.AssignmentStatus

            FROM dbo.Project p

            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID

            INNER JOIN dbo.UserAccount client_user
                ON client_user.UserID = c.ClientID

            LEFT JOIN dbo.Proposal pr
                ON pr.ProjectID = p.ProjectID

            LEFT JOIN dbo.UserAccount freelancer_user
                ON freelancer_user.UserID = pr.FreelancerID

            LEFT JOIN dbo.Assignment a
                ON a.ProposalID = pr.ProposalID

            WHERE 1 = 1
        """

        params = []

        if project_filter:
            sql += " AND p.ProjectStatus = ?"
            params.append(project_filter)

        if proposal_filter:
            sql += " AND pr.ProposalStatus = ?"
            params.append(proposal_filter)

        if search_query:

            search_pattern = "%" + search_query + "%"

            sql += """
                AND (
                    CAST(p.ProjectID AS NVARCHAR(20)) LIKE ?
                    OR CAST(pr.ProposalID AS NVARCHAR(20)) LIKE ?
                    OR p.ProjectTitle LIKE ?
                    OR client_user.FullName LIKE ?
                    OR c.OrganizationName LIKE ?
                    OR freelancer_user.FullName LIKE ?
                )
            """

            params.extend([search_pattern] * 6)

        sql += """
            ORDER BY
                p.CreatedAt DESC,
                p.ProjectID DESC,
                pr.SubmittedAt DESC
        """

        cursor.execute(sql, *params)

        projects = []

        for row in cursor.fetchall():

            projects.append({
                "project_id": row.ProjectID,
                "project_title": row.ProjectTitle,
                "budget_min": row.BudgetMin,
                "budget_max": row.BudgetMax,
                "currency_code": row.CurrencyCode,
                "deadline": row.Deadline,
                "project_status": row.ProjectStatus,
                "created_at": row.CreatedAt,
                "published_at": row.PublishedAt,

                "client_id": row.ClientID,
                "client_name": row.ClientName,

                "proposal_id": row.ProposalID,
                "freelancer_id": row.FreelancerID,
                "freelancer_name": row.FreelancerName,
                "proposed_amount": row.ProposedAmount,
                "estimated_duration_days": row.EstimatedDurationDays,
                "proposal_status": row.ProposalStatus,
                "submitted_at": row.SubmittedAt,

                "assignment_id": row.AssignmentID,
                "agreed_amount": row.AgreedAmount,
                "start_date": row.StartDate,
                "expected_end_date": row.ExpectedEndDate,
                "actual_end_date": row.ActualEndDate,
                "assignment_status": row.AssignmentStatus
            })

        return render_template(
            "admin_projects.html",
            projects=projects,
            summary=summary,
            search_query=search_query,
            project_filter=project_filter,
            proposal_filter=proposal_filter
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Administrator project monitoring database query failed."
        )

        flash(
            "Unable to load project and proposal monitoring.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/manager/reports")
def manager_reports():

    if not session.get("user_id"):
        flash("Please login to access reports.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") not in ["Administrator", "Manager"]:
        flash("You are not authorized to access reports.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Freelancer and project performance report.

        cursor.execute(
            """
            SELECT
                FreelancerID,
                FreelancerName,
                ProfessionalTitle,
                ProjectTitle,
                ClientName,
                ProjectStatus,
                ProposalStatus,
                AgreedAmount,
                TotalCompletedPayments,
                OutstandingAmount,
                AverageRating
            FROM dbo.vw_FreelancerProjectSummary
            ORDER BY FreelancerName, ProjectTitle
            """
        )

        freelancer_reports = []

        for row in cursor.fetchall():
            freelancer_reports.append({
                "freelancer_id": row.FreelancerID,
                "freelancer_name": row.FreelancerName,
                "professional_title": row.ProfessionalTitle,
                "project_title": row.ProjectTitle,
                "client_name": row.ClientName,
                "project_status": row.ProjectStatus,
                "proposal_status": row.ProposalStatus,
                "agreed_amount": row.AgreedAmount,
                "completed_payments": row.TotalCompletedPayments,
                "outstanding_amount": row.OutstandingAmount,
                "average_rating": row.AverageRating
            })

        # Client and project payment report.

        cursor.execute(
            """
            SELECT
                ClientID,
                ClientName,
                OrganizationName,
                ProjectID,
                ProjectTitle,
                ProjectStatus,
                TotalProposals,
                AcceptedProposals,
                RejectedProposals,
                PendingProposals,
                SelectedFreelancer,
                AgreedAmount,
                TotalCompletedPayments,
                TotalPendingPayments,
                OutstandingAmount
            FROM dbo.vw_ClientProjectPaymentSummary
            ORDER BY ClientName, ProjectTitle
            """
        )

        client_reports = []

        for row in cursor.fetchall():
            client_reports.append({
                "client_id": row.ClientID,
                "client_name": row.ClientName,
                "organization_name": row.OrganizationName,
                "project_id": row.ProjectID,
                "project_title": row.ProjectTitle,
                "project_status": row.ProjectStatus,
                "total_proposals": row.TotalProposals,
                "accepted_proposals": row.AcceptedProposals,
                "rejected_proposals": row.RejectedProposals,
                "pending_proposals": row.PendingProposals,
                "selected_freelancer": row.SelectedFreelancer,
                "agreed_amount": row.AgreedAmount,
                "completed_payments": row.TotalCompletedPayments,
                "pending_payments": row.TotalPendingPayments,
                "outstanding_amount": row.OutstandingAmount
            })

        # Monthly completed payment and revenue trend.

        cursor.execute(
            """
            SELECT
                CONVERT(char(7), PaymentDate, 120) AS PaymentMonth,
                COUNT(*) AS CompletedTransactions,
                SUM(Amount) AS CompletedRevenue
            FROM dbo.Payment
            WHERE PaymentStatus = 'Completed'
            GROUP BY CONVERT(char(7), PaymentDate, 120)
            ORDER BY PaymentMonth DESC
            """
        )

        revenue_reports = []

        for row in cursor.fetchall():
            revenue_reports.append({
                "month": row.PaymentMonth,
                "transactions": row.CompletedTransactions,
                "revenue": row.CompletedRevenue
            })

        # AI service performance report.

        cursor.execute(
            """
            WITH ProjectStats AS (
                SELECT
                    ps.ServiceID,
                    COUNT(DISTINCT ps.ProjectID) AS TotalProjects,
                    COUNT(DISTINCT CASE
                        WHEN p.ProjectStatus = 'Completed'
                        THEN ps.ProjectID
                    END) AS CompletedProjects,
                    COUNT(DISTINCT CASE
                        WHEN p.ProjectStatus = 'InProgress'
                        THEN ps.ProjectID
                    END) AS InProgressProjects
                FROM dbo.ProjectService ps
                INNER JOIN dbo.Project p
                    ON p.ProjectID = ps.ProjectID
                GROUP BY ps.ServiceID
            ),
            FreelancerStats AS (
                SELECT
                    ServiceID,
                    COUNT(DISTINCT FreelancerID) AS ActiveFreelancers
                FROM dbo.FreelancerService
                WHERE IsActive = 1
                GROUP BY ServiceID
            ),
            PriceStats AS (
                SELECT
                    ServiceID,
                    AVG(StartingPrice) AS AverageStartingPrice
                FROM dbo.FreelancerService
                WHERE IsActive = 1
                  AND StartingPrice IS NOT NULL
                GROUP BY ServiceID
            )
            SELECT
                s.ServiceID,
                s.ServiceName,
                s.ServiceCategory,
                COALESCE(ps.TotalProjects, 0) AS TotalProjects,
                COALESCE(ps.CompletedProjects, 0) AS CompletedProjects,
                COALESCE(ps.InProgressProjects, 0) AS InProgressProjects,
                COALESCE(fs.ActiveFreelancers, 0) AS ActiveFreelancers,
                prices.AverageStartingPrice
            FROM dbo.AIService s
            LEFT JOIN ProjectStats ps
                ON ps.ServiceID = s.ServiceID
            LEFT JOIN FreelancerStats fs
                ON fs.ServiceID = s.ServiceID
            LEFT JOIN PriceStats prices
                ON prices.ServiceID = s.ServiceID
            ORDER BY s.ServiceName
            """
        )

        service_reports = []

        for row in cursor.fetchall():
            service_reports.append({
                "service_id": row.ServiceID,
                "service_name": row.ServiceName,
                "service_category": row.ServiceCategory,
                "total_projects": row.TotalProjects,
                "completed_projects": row.CompletedProjects,
                "in_progress_projects": row.InProgressProjects,
                "active_freelancers": row.ActiveFreelancers,
                "average_starting_price": row.AverageStartingPrice
            })

        # Monthly project publishing trends.

        cursor.execute(
            """
            SELECT
                CONVERT(char(7), PublishedAt, 120) AS PublishedMonth,
                COUNT(*) AS PublishedProjects,
                SUM(CASE
                    WHEN ProjectStatus = 'Completed' THEN 1 ELSE 0
                END) AS CompletedProjects,
                SUM(CASE
                    WHEN ProjectStatus = 'InProgress' THEN 1 ELSE 0
                END) AS InProgressProjects
            FROM dbo.Project
            WHERE PublishedAt IS NOT NULL
            GROUP BY CONVERT(char(7), PublishedAt, 120)
            ORDER BY PublishedMonth DESC
            """
        )

        project_trend_reports = []

        for row in cursor.fetchall():
            project_trend_reports.append({
                "month": row.PublishedMonth,
                "published_projects": row.PublishedProjects,
                "completed_projects": row.CompletedProjects,
                "in_progress_projects": row.InProgressProjects
            })

        return render_template(
            "manager_reports.html",
            freelancer_reports=freelancer_reports,
            client_reports=client_reports,
            revenue_reports=revenue_reports,
            service_reports=service_reports,
            project_trend_reports=project_trend_reports
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Manager reports database query failed."
        )

        flash("Unable to load management reports.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()



@main_bp.route(
    "/admin/disputes/<int:dispute_id>/update",
    methods=["POST"]
)
def update_dispute(dispute_id):

    if not session.get("user_id"):
        flash("Please login to manage disputes.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") not in ["Administrator", "Manager"]:
        flash("You are not authorized to update disputes.", "error")
        return redirect(url_for("main.dashboard"))

    new_status = (request.form.get("dispute_status") or "").strip()
    resolution = (request.form.get("resolution") or "").strip()

    if new_status not in ["UnderReview", "Resolved", "Rejected", "Closed"]:
        flash("Please select a valid dispute status.", "error")
        return redirect(url_for("main.admin_disputes"))

    if len(resolution) > 4000:
        flash("Resolution cannot exceed 4000 characters.", "error")
        return redirect(url_for("main.admin_disputes"))

    if new_status in ["Resolved", "Rejected", "Closed"] and not resolution:
        flash("A resolution explanation is required.", "error")
        return redirect(url_for("main.admin_disputes"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT DisputeStatus
            FROM dbo.Dispute WITH (UPDLOCK, ROWLOCK)
            WHERE DisputeID = ?
            """,
            dispute_id
        )

        dispute = cursor.fetchone()

        if not dispute:
            flash("Dispute not found.", "error")
            return redirect(url_for("main.admin_disputes"))

        current_status = dispute.DisputeStatus

        allowed_transitions = {
            "Open": ["UnderReview"],
            "UnderReview": ["Resolved", "Rejected"],
            "Resolved": ["Closed"],
            "Rejected": ["Closed"],
            "Closed": []
        }

        if new_status not in allowed_transitions.get(current_status, []):
            flash(
                f"Invalid status transition from {current_status} to {new_status}.",
                "error"
            )
            return redirect(url_for("main.admin_disputes"))

        if new_status == "UnderReview":

            cursor.execute(
                """
                UPDATE dbo.Dispute
                SET
                    DisputeStatus = ?,
                    ResolvedByUserID = NULL,
                    Resolution = NULL,
                    ResolvedAt = NULL
                WHERE DisputeID = ?
                """,
                new_status,
                dispute_id
            )

        else:

            cursor.execute(
                """
                UPDATE dbo.Dispute
                SET
                    DisputeStatus = ?,
                    ResolvedByUserID = ?,
                    Resolution = ?,
                    ResolvedAt = SYSUTCDATETIME()
                WHERE DisputeID = ?
                """,
                new_status,
                session["user_id"],
                resolution,
                dispute_id
            )

        connection.commit()

        flash(
            f"Dispute #{dispute_id} updated to {new_status} successfully.",
            "success"
        )

        return redirect(url_for("main.admin_disputes"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Dispute status update failed."
        )

        flash("Unable to update the dispute. Please try again.", "error")
        return redirect(url_for("main.admin_disputes"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/freelancer/profile", methods=["GET", "POST"])
def freelancer_profile():

    if not session.get("user_id"):
        flash("Please login to access your profile.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can access this profile.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                u.FullName,
                u.Email,
                f.ProfessionalTitle,
                f.Bio,
                f.HourlyRate,
                f.YearsExperience,
                f.PortfolioURL,
                f.Location,
                f.AvailabilityStatus
            FROM dbo.UserAccount u
            INNER JOIN dbo.Freelancer f
                ON f.FreelancerID = u.UserID
            WHERE u.UserID = ?
            """,
            session["user_id"]
        )

        result = cursor.fetchone()

        if result is None:
            flash("Freelancer profile not found.", "error")
            return redirect(url_for("main.dashboard"))

        user = {
            "full_name": result.FullName,
            "email": result.Email
        }

        profile = {
            "professional_title": result.ProfessionalTitle,
            "bio": result.Bio,
            "hourly_rate": result.HourlyRate,
            "years_experience": result.YearsExperience,
            "portfolio_url": result.PortfolioURL,
            "location": result.Location,
            "availability_status": result.AvailabilityStatus
        }

        if request.method == "GET":
            return render_template(
                "freelancer_profile.html",
                user=user,
                profile=profile
            )

        full_name = request.form.get("full_name", "").strip()
        professional_title = request.form.get(
            "professional_title", ""
        ).strip()
        bio = request.form.get("bio", "").strip() or None
        hourly_rate_raw = request.form.get("hourly_rate", "").strip()
        years_raw = request.form.get("years_experience", "").strip()
        portfolio_url = request.form.get(
            "portfolio_url", ""
        ).strip() or None
        location = request.form.get("location", "").strip() or None
        availability = request.form.get(
            "availability_status", ""
        ).strip()

        errors = []

        if not 2 <= len(full_name) <= 120:
            errors.append("Full name must contain 2 to 120 characters.")

        if not 2 <= len(professional_title) <= 120:
            errors.append("Professional title must contain 2 to 120 characters.")

        if bio and len(bio) > 1000:
            errors.append("Bio cannot exceed 1000 characters.")

        if portfolio_url:
            parsed_url = urlparse(portfolio_url)

            if (
                len(portfolio_url) > 500
                or parsed_url.scheme not in ("http", "https")
                or not parsed_url.netloc
            ):
                errors.append("Please provide a valid HTTP or HTTPS portfolio URL.")

        if location and len(location) > 120:
            errors.append("Location cannot exceed 120 characters.")

        hourly_rate = None

        if hourly_rate_raw:
            try:
                hourly_rate = Decimal(hourly_rate_raw)

                if not hourly_rate.is_finite() or hourly_rate < 0:
                    errors.append("Hourly rate must be a non-negative number.")

                elif hourly_rate.as_tuple().exponent < -2:
                    errors.append("Hourly rate can have a maximum of 2 decimal places.")

            except InvalidOperation:
                errors.append("Please enter a valid hourly rate.")

        try:
            years_experience = int(years_raw)

            if not 0 <= years_experience <= 255:
                errors.append("Experience must be between 0 and 255 years.")

        except ValueError:
            years_experience = 0
            errors.append("Please enter valid years of experience.")

        if availability not in ("Available", "Busy"):
            errors.append("Please select a valid availability status.")

        user = {
            "full_name": full_name,
            "email": result.Email
        }

        profile = {
            "professional_title": professional_title,
            "bio": bio or "",
            "hourly_rate": hourly_rate_raw,
            "years_experience": years_raw,
            "portfolio_url": portfolio_url or "",
            "location": location or "",
            "availability_status": availability
        }

        if errors:
            for error in errors:
                flash(error, "error")

            return render_template(
                "freelancer_profile.html",
                user=user,
                profile=profile
            ), 400

        cursor.execute(
            """
            UPDATE dbo.UserAccount
            SET FullName = ?
            WHERE UserID = ?
            """,
            full_name,
            session["user_id"]
        )

        cursor.execute(
            """
            UPDATE dbo.Freelancer
            SET
                ProfessionalTitle = ?,
                Bio = ?,
                HourlyRate = ?,
                YearsExperience = ?,
                PortfolioURL = ?,
                Location = ?,
                AvailabilityStatus = ?
            WHERE FreelancerID = ?
            """,
            professional_title,
            bio,
            hourly_rate,
            years_experience,
            portfolio_url,
            location,
            availability,
            session["user_id"]
        )

        connection.commit()

        session["user_name"] = full_name

        current_app.logger.info(
            "Freelancer profile updated for UserID %s.",
            session["user_id"]
        )

        flash("Your profile has been updated successfully.", "success")

        return redirect(url_for("main.freelancer_profile"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer profile database operation failed."
        )

        flash("Unable to update your profile. Please try again.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
@main_bp.route("/freelancer/skills", methods=["GET", "POST"])
def freelancer_skills():

    if not session.get("user_id"):
        flash("Please login to manage your skills.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI skills.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            skill_raw = request.form.get("skill_id", "").strip()
            proficiency = request.form.get(
                "proficiency_level", ""
            ).strip()
            years_raw = request.form.get(
                "years_experience", ""
            ).strip()

            errors = []

            try:
                skill_id = int(skill_raw)
                if skill_id <= 0:
                    errors.append("Please select a valid AI skill.")
            except ValueError:
                skill_id = None
                errors.append("Please select a valid AI skill.")

            if proficiency not in ("Intermediate", "Advanced", "Expert"):
                errors.append("Please select a valid proficiency level.")

            years_experience = None

            if years_raw:
                try:
                    years_experience = int(years_raw)

                    if not 0 <= years_experience <= 255:
                        errors.append(
                            "Years of experience must be between 0 and 255."
                        )

                except ValueError:
                    errors.append("Please enter valid years of experience.")

            if not errors:

                cursor.execute(
                    """
                    SELECT SkillID
                    FROM dbo.AISkill
                    WHERE SkillID = ?
                      AND IsActive = 1
                    """,
                    skill_id
                )

                if cursor.fetchone() is None:
                    errors.append("The selected AI skill is unavailable.")

                else:
                    cursor.execute(
                        """
                        SELECT 1
                        FROM dbo.FreelancerSkill
                        WHERE FreelancerID = ?
                          AND SkillID = ?
                        """,
                        session["user_id"],
                        skill_id
                    )

                    if cursor.fetchone():
                        errors.append("You have already added this skill.")

            if errors:
                for error in errors:
                    flash(error, "error")

            else:
                cursor.execute(
                    """
                    INSERT INTO dbo.FreelancerSkill
                    (
                        FreelancerID,
                        SkillID,
                        ProficiencyLevel,
                        YearsExperience
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    session["user_id"],
                    skill_id,
                    proficiency,
                    years_experience
                )

                connection.commit()

                flash("AI skill added successfully.", "success")

                return redirect(url_for("main.freelancer_skills"))

        cursor.execute(
            """
            SELECT
                SkillID,
                SkillName,
                SkillCategory
            FROM dbo.AISkill
            WHERE IsActive = 1
              AND NOT EXISTS (
                  SELECT 1
                  FROM dbo.FreelancerSkill fs
                  WHERE fs.SkillID = AISkill.SkillID
                    AND fs.FreelancerID = ?
              )
            ORDER BY SkillCategory, SkillName
            """,
            session["user_id"]
        )

        available_skills = [
            {
                "skill_id": row.SkillID,
                "skill_name": row.SkillName,
                "skill_category": row.SkillCategory
            }
            for row in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT
                s.SkillID,
                s.SkillName,
                s.SkillCategory,
                fs.ProficiencyLevel,
                fs.YearsExperience
            FROM dbo.FreelancerSkill fs
            INNER JOIN dbo.AISkill s
                ON s.SkillID = fs.SkillID
            WHERE fs.FreelancerID = ?
            ORDER BY s.SkillCategory, s.SkillName
            """,
            session["user_id"]
        )

        my_skills = [
            {
                "skill_id": row.SkillID,
                "skill_name": row.SkillName,
                "skill_category": row.SkillCategory,
                "proficiency_level": row.ProficiencyLevel,
                "years_experience": row.YearsExperience
            }
            for row in cursor.fetchall()
        ]

        return render_template(
            "freelancer_skills.html",
            available_skills=available_skills,
            my_skills=my_skills
        )

    except pyodbc.IntegrityError:
        if connection:
            connection.rollback()

        flash("This skill has already been added to your profile.", "error")
        return redirect(url_for("main.freelancer_skills"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer skills database operation failed."
        )

        flash("Unable to load or update your skills.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

@main_bp.route(
    "/freelancer/skills/<int:skill_id>/remove",
    methods=["POST"]
)
def remove_freelancer_skill(skill_id):

    if not session.get("user_id"):
        flash("Please login to manage your skills.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI skills.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM dbo.FreelancerSkill
            WHERE FreelancerID = ?
              AND SkillID = ?
            """,
            session["user_id"],
            skill_id
        )

        if cursor.rowcount > 0:
            connection.commit()
            flash("AI skill removed successfully.", "success")
        else:
            connection.rollback()
            flash("Skill was not found in your profile.", "error")

        return redirect(url_for("main.freelancer_skills"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Failed to remove freelancer skill."
        )

        flash("Unable to remove the skill. Please try again.", "error")
        return redirect(url_for("main.freelancer_skills"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

@main_bp.route(
    "/freelancer/skills/<int:skill_id>/edit",
    methods=["GET", "POST"]
)
def edit_freelancer_skill(skill_id):

    if not session.get("user_id"):
        flash("Please login to manage your skills.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI skills.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                s.SkillID,
                s.SkillName,
                s.SkillCategory,
                fs.ProficiencyLevel,
                fs.YearsExperience
            FROM dbo.FreelancerSkill fs
            INNER JOIN dbo.AISkill s
                ON s.SkillID = fs.SkillID
            WHERE fs.FreelancerID = ?
              AND fs.SkillID = ?
            """,
            session["user_id"],
            skill_id
        )

        result = cursor.fetchone()

        if result is None:
            flash("This skill was not found in your profile.", "error")
            return redirect(url_for("main.freelancer_skills"))

        skill = {
            "skill_id": result.SkillID,
            "skill_name": result.SkillName,
            "skill_category": result.SkillCategory,
            "proficiency_level": result.ProficiencyLevel,
            "years_experience": result.YearsExperience
        }

        if request.method == "POST":

            proficiency = request.form.get(
                "proficiency_level", ""
            ).strip()

            years_raw = request.form.get(
                "years_experience", ""
            ).strip()

            errors = []
            years_experience = None

            if proficiency not in ("Intermediate", "Advanced", "Expert"):
                errors.append("Please select a valid proficiency level.")

            if years_raw:
                try:
                    years_experience = int(years_raw)

                    if not 0 <= years_experience <= 255:
                        errors.append(
                            "Experience must be between 0 and 255 years."
                        )

                except ValueError:
                    errors.append("Please enter valid years of experience.")

            if errors:
                skill["proficiency_level"] = proficiency
                skill["years_experience"] = years_raw

                for error in errors:
                    flash(error, "error")

                return render_template(
                    "edit_freelancer_skill.html",
                    skill=skill
                ), 400

            cursor.execute(
                """
                UPDATE dbo.FreelancerSkill
                SET
                    ProficiencyLevel = ?,
                    YearsExperience = ?
                WHERE FreelancerID = ?
                  AND SkillID = ?
                """,
                proficiency,
                years_experience,
                session["user_id"],
                skill_id
            )

            connection.commit()

            flash("AI skill updated successfully.", "success")

            return redirect(url_for("main.freelancer_skills"))

        return render_template(
            "edit_freelancer_skill.html",
            skill=skill
        )

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer skill update failed."
        )

        flash("Unable to update your skill. Please try again.", "error")
        return redirect(url_for("main.freelancer_skills"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

@main_bp.route("/freelancer/services", methods=["GET", "POST"])
def freelancer_services():

    if not session.get("user_id"):
        flash("Please login to manage your services.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI services.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            service_raw = request.form.get("service_id", "").strip()
            price_raw = request.form.get("starting_price", "").strip()
            description = request.form.get(
                "custom_description", ""
            ).strip() or None

            errors = []
            service_id = None
            starting_price = None

            try:
                service_id = int(service_raw)

                if service_id <= 0:
                    errors.append("Please select a valid AI service.")

            except ValueError:
                errors.append("Please select a valid AI service.")

            try:
                starting_price = Decimal(price_raw)

                if not starting_price.is_finite() or starting_price <= 0:
                    errors.append("Starting price must be greater than zero.")

                elif starting_price.as_tuple().exponent < -2:
                    errors.append("Starting price can have a maximum of 2 decimal places.")

            except InvalidOperation:
                errors.append("Please enter a valid starting price.")

            if description and len(description) > 1000:
                errors.append("Service description cannot exceed 1000 characters.")

            if not errors:

                cursor.execute(
                    """
                    SELECT ServiceID
                    FROM dbo.AIService
                    WHERE ServiceID = ?
                      AND IsActive = 1
                    """,
                    service_id
                )

                if cursor.fetchone() is None:
                    errors.append("The selected AI service is unavailable.")

                else:
                    cursor.execute(
                        """
                        SELECT 1
                        FROM dbo.FreelancerService
                        WHERE FreelancerID = ?
                          AND ServiceID = ?
                        """,
                        session["user_id"],
                        service_id
                    )

                    if cursor.fetchone():
                        errors.append("You have already listed this service.")

            if errors:
                for error in errors:
                    flash(error, "error")

            else:
                cursor.execute(
                    """
                    INSERT INTO dbo.FreelancerService
                    (
                        FreelancerID,
                        ServiceID,
                        StartingPrice,
                        CustomDescription,
                        IsActive,
                        CreatedAt
                    )
                    VALUES (?, ?, ?, ?, 1, SYSUTCDATETIME())
                    """,
                    session["user_id"],
                    service_id,
                    starting_price,
                    description
                )

                connection.commit()

                flash("AI service added successfully.", "success")

                return redirect(url_for("main.freelancer_services"))

        cursor.execute(
            """
            SELECT
                ServiceID,
                ServiceName,
                ServiceCategory
            FROM dbo.AIService
            WHERE IsActive = 1
              AND NOT EXISTS (
                  SELECT 1
                  FROM dbo.FreelancerService fs
                  WHERE fs.ServiceID = AIService.ServiceID
                    AND fs.FreelancerID = ?
              )
            ORDER BY ServiceCategory, ServiceName
            """,
            session["user_id"]
        )

        available_services = [
            {
                "service_id": row.ServiceID,
                "service_name": row.ServiceName,
                "service_category": row.ServiceCategory
            }
            for row in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT
                s.ServiceID,
                s.ServiceName,
                s.ServiceCategory,
                fs.StartingPrice,
                fs.CustomDescription,
                fs.IsActive
            FROM dbo.FreelancerService fs
            INNER JOIN dbo.AIService s
                ON s.ServiceID = fs.ServiceID
            WHERE fs.FreelancerID = ?
            ORDER BY s.ServiceCategory, s.ServiceName
            """,
            session["user_id"]
        )

        my_services = [
            {
                "service_id": row.ServiceID,
                "service_name": row.ServiceName,
                "service_category": row.ServiceCategory,
                "starting_price": row.StartingPrice,
                "custom_description": row.CustomDescription,
                "is_active": row.IsActive
            }
            for row in cursor.fetchall()
        ]

        return render_template(
            "freelancer_services.html",
            available_services=available_services,
            my_services=my_services
        )

    except pyodbc.IntegrityError:
        if connection:
            connection.rollback()

        flash("This service has already been listed.", "error")
        return redirect(url_for("main.freelancer_services"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer services database operation failed."
        )

        flash("Unable to load or update your services.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
@main_bp.route(
    "/freelancer/services/<int:service_id>/edit",
    methods=["GET", "POST"]
)
def edit_freelancer_service(service_id):

    if not session.get("user_id"):
        flash("Please login to manage your services.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI services.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                s.ServiceID,
                s.ServiceName,
                s.ServiceCategory,
                fs.StartingPrice,
                fs.CustomDescription
            FROM dbo.FreelancerService fs
            INNER JOIN dbo.AIService s
                ON s.ServiceID = fs.ServiceID
            WHERE fs.FreelancerID = ?
              AND fs.ServiceID = ?
            """,
            session["user_id"],
            service_id
        )

        result = cursor.fetchone()

        if result is None:
            flash("This service was not found in your listings.", "error")
            return redirect(url_for("main.freelancer_services"))

        service = {
            "service_id": result.ServiceID,
            "service_name": result.ServiceName,
            "service_category": result.ServiceCategory,
            "starting_price": result.StartingPrice,
            "custom_description": result.CustomDescription
        }

        if request.method == "POST":

            price_raw = request.form.get("starting_price", "").strip()
            description = request.form.get(
                "custom_description", ""
            ).strip() or None

            errors = []
            starting_price = None

            try:
                starting_price = Decimal(price_raw)

                if not starting_price.is_finite() or starting_price <= 0:
                    errors.append("Starting price must be greater than zero.")

                elif starting_price.as_tuple().exponent < -2:
                    errors.append(
                        "Starting price can have a maximum of 2 decimal places."
                    )

            except InvalidOperation:
                errors.append("Please enter a valid starting price.")

            if description and len(description) > 1000:
                errors.append("Description cannot exceed 1000 characters.")

            service["starting_price"] = price_raw
            service["custom_description"] = description or ""

            if errors:
                for error in errors:
                    flash(error, "error")

                return render_template(
                    "edit_freelancer_service.html",
                    service=service
                ), 400

            cursor.execute(
                """
                UPDATE dbo.FreelancerService
                SET
                    StartingPrice = ?,
                    CustomDescription = ?
                WHERE FreelancerID = ?
                  AND ServiceID = ?
                """,
                starting_price,
                description,
                session["user_id"],
                service_id
            )

            connection.commit()

            flash("AI service updated successfully.", "success")

            return redirect(url_for("main.freelancer_services"))

        return render_template(
            "edit_freelancer_service.html",
            service=service
        )

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer service update failed."
        )

        flash("Unable to update your service. Please try again.", "error")
        return redirect(url_for("main.freelancer_services"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
@main_bp.route(
    "/freelancer/services/<int:service_id>/toggle",
    methods=["POST"]
)
def toggle_freelancer_service(service_id):

    if not session.get("user_id"):
        flash("Please login to manage your services.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can manage AI services.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT IsActive
            FROM dbo.FreelancerService
            WHERE FreelancerID = ?
              AND ServiceID = ?
            """,
            session["user_id"],
            service_id
        )

        result = cursor.fetchone()

        if result is None:
            flash("Service was not found in your listings.", "error")
            return redirect(url_for("main.freelancer_services"))

        new_status = 0 if result.IsActive else 1

        cursor.execute(
            """
            UPDATE dbo.FreelancerService
            SET IsActive = ?
            WHERE FreelancerID = ?
              AND ServiceID = ?
            """,
            new_status,
            session["user_id"],
            service_id
        )

        connection.commit()

        if new_status:
            flash("Service reactivated successfully.", "success")
        else:
            flash("Service deactivated successfully.", "success")

        return redirect(url_for("main.freelancer_services"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer service status update failed."
        )

        flash("Unable to update service status. Please try again.", "error")
        return redirect(url_for("main.freelancer_services"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
@main_bp.route("/client/profile", methods=["GET", "POST"])
def client_profile():

    if not session.get("user_id"):
        flash("Please login to access your profile.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Client":
        flash("Only clients can access this profile.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                u.FullName,
                u.Email,
                c.ClientType,
                c.OrganizationName,
                c.ContactPhone,
                c.WebsiteURL,
                c.BillingAddress
            FROM dbo.UserAccount u
            INNER JOIN dbo.Client c
                ON c.ClientID = u.UserID
            WHERE u.UserID = ?
            """,
            session["user_id"]
        )

        result = cursor.fetchone()

        if result is None:
            flash("Client profile not found.", "error")
            return redirect(url_for("main.dashboard"))

        user = {
            "full_name": result.FullName,
            "email": result.Email
        }

        profile = {
            "client_type": result.ClientType,
            "organization_name": result.OrganizationName,
            "contact_phone": result.ContactPhone,
            "website_url": result.WebsiteURL,
            "billing_address": result.BillingAddress
        }

        if request.method == "GET":
            return render_template(
                "client_profile.html",
                user=user,
                profile=profile
            )

        full_name = request.form.get("full_name", "").strip()
        organization_name = request.form.get(
            "organization_name", ""
        ).strip() or None

        contact_phone = request.form.get(
            "contact_phone", ""
        ).strip() or None

        website_url = request.form.get(
            "website_url", ""
        ).strip() or None

        billing_address = request.form.get(
            "billing_address", ""
        ).strip() or None

        errors = []

        if not 2 <= len(full_name) <= 120:
            errors.append("Full name must contain 2 to 120 characters.")

        if result.ClientType == "Organization":
            if not organization_name or not 2 <= len(organization_name) <= 150:
                errors.append(
                    "Organization name must contain 2 to 150 characters."
                )
        else:
            organization_name = None

        if contact_phone:
            if len(contact_phone) > 30:
                errors.append("Contact phone cannot exceed 30 characters.")

            elif not re.fullmatch(r"[0-9+\s().-]+", contact_phone):
                errors.append("Please enter a valid contact phone number.")

        if website_url:
            parsed_url = urlparse(website_url)

            if (
                len(website_url) > 500
                or parsed_url.scheme not in ("http", "https")
                or not parsed_url.netloc
            ):
                errors.append(
                    "Please provide a valid HTTP or HTTPS website URL."
                )

        if billing_address and len(billing_address) > 300:
            errors.append("Billing address cannot exceed 300 characters.")

        user = {
            "full_name": full_name,
            "email": result.Email
        }

        profile = {
            "client_type": result.ClientType,
            "organization_name": organization_name or "",
            "contact_phone": contact_phone or "",
            "website_url": website_url or "",
            "billing_address": billing_address or ""
        }

        if errors:
            for error in errors:
                flash(error, "error")

            return render_template(
                "client_profile.html",
                user=user,
                profile=profile
            ), 400

        cursor.execute(
            """
            UPDATE dbo.UserAccount
            SET FullName = ?
            WHERE UserID = ?
            """,
            full_name,
            session["user_id"]
        )

        cursor.execute(
            """
            UPDATE dbo.Client
            SET
                OrganizationName = ?,
                ContactPhone = ?,
                WebsiteURL = ?,
                BillingAddress = ?
            WHERE ClientID = ?
            """,
            organization_name,
            contact_phone,
            website_url,
            billing_address,
            session["user_id"]
        )

        connection.commit()

        session["user_name"] = full_name

        current_app.logger.info(
            "Client profile updated for UserID %s.",
            session["user_id"]
        )

        flash("Your client profile has been updated successfully.", "success")

        return redirect(url_for("main.client_profile"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client profile database operation failed."
        )

        flash("Unable to update your profile. Please try again.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/client/projects", methods=["GET", "POST"])
def client_projects():

    if not session.get("user_id"):
        flash("Please login to manage projects.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Client":
        flash("Only clients can manage projects.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            project_title = request.form.get(
                "project_title", ""
            ).strip()

            project_description = request.form.get(
                "project_description", ""
            ).strip()

            budget_min_raw = request.form.get(
                "budget_min", ""
            ).strip()

            budget_max_raw = request.form.get(
                "budget_max", ""
            ).strip()

            deadline_raw = request.form.get(
                "deadline", ""
            ).strip()

            publish_raw = request.form.get(
                "publish", "1"
            ).strip()

            requirement_inputs = {
                "Deliverable": request.form.get(
                    "deliverable_requirements", ""
                ),
                "Functional": request.form.get(
                    "functional_requirements", ""
                ),
                "Technical": request.form.get(
                    "technical_requirements", ""
                )
            }

            errors = []

            # Validate project title and description

            if not 1 <= len(project_title) <= 150:
                errors.append("Project title must contain 1 to 150 characters.")

            if not project_description:
                errors.append("Project description is required.")

            # Validate optional budget values

            budget_min = None
            budget_max = None

            if budget_min_raw:
                try:
                    budget_min = Decimal(budget_min_raw)

                    if not budget_min.is_finite() or budget_min < 0:
                        errors.append("Minimum budget cannot be negative.")
                    elif budget_min.as_tuple().exponent < -2:
                        errors.append(
                            "Minimum budget can have a maximum of 2 decimal places."
                        )

                except InvalidOperation:
                    errors.append("Please enter a valid minimum budget.")

            if budget_max_raw:
                try:
                    budget_max = Decimal(budget_max_raw)

                    if not budget_max.is_finite() or budget_max < 0:
                        errors.append("Maximum budget cannot be negative.")
                    elif budget_max.as_tuple().exponent < -2:
                        errors.append(
                            "Maximum budget can have a maximum of 2 decimal places."
                        )

                except InvalidOperation:
                    errors.append("Please enter a valid maximum budget.")

            if (
                budget_min is not None
                and budget_max is not None
                and budget_max < budget_min
            ):
                errors.append(
                    "Maximum budget cannot be lower than minimum budget."
                )

            # Validate optional project deadline

            project_deadline = None

            if deadline_raw:
                try:
                    project_deadline = date.fromisoformat(deadline_raw)

                    if project_deadline < date.today():
                        errors.append("Project deadline cannot be in the past.")

                except ValueError:
                    errors.append("Please enter a valid project deadline.")

            # Validate publishing option

            if publish_raw not in ("0", "1"):
                errors.append("Please select a valid publishing option.")
                publish = 0
            else:
                publish = int(publish_raw)

            # Prepare project requirements

            requirements = []

            for requirement_type, raw_text in requirement_inputs.items():

                lines = [
                    line.strip()
                    for line in raw_text.splitlines()
                    if line.strip()
                ]

                for line in lines:
                    if len(line) > 1000:
                        errors.append(
                            f"Each {requirement_type.lower()} requirement "
                            "must not exceed 1000 characters."
                        )
                    else:
                        requirements.append((requirement_type, line))

            # Collect selected AI skills

            required_skill_ids_raw = request.form.getlist("required_skill_ids")
            mandatory_skill_ids_raw = request.form.getlist("mandatory_skill_ids")

            current_app.logger.info(
                "Project skill selections received: %s; mandatory selections: %s",
                required_skill_ids_raw,
                mandatory_skill_ids_raw
            )

            selected_skill_ids = []
            mandatory_skill_ids = set()
            required_skills = []

            # Validate selected skill IDs

            for raw_id in required_skill_ids_raw:
                try:
                    skill_id = int(raw_id)

                    if skill_id <= 0 or skill_id in selected_skill_ids:
                        errors.append("Invalid or duplicate AI skill selection.")
                    else:
                        selected_skill_ids.append(skill_id)

                except ValueError:
                    errors.append("Invalid AI skill selection.")

            # Validate mandatory skill IDs

            for raw_id in mandatory_skill_ids_raw:
                try:
                    skill_id = int(raw_id)

                    if skill_id not in selected_skill_ids:
                        errors.append(
                            "A mandatory skill must also be selected as a required skill."
                        )
                    else:
                        mandatory_skill_ids.add(skill_id)

                except ValueError:
                    errors.append("Invalid mandatory skill selection.")

            # Validate proficiency and confirm skills are active

            for skill_id in selected_skill_ids:

                proficiency = request.form.get(
                    f"proficiency_{skill_id}", ""
                ).strip()

                if proficiency not in ("Intermediate", "Advanced"):
                    errors.append("Invalid minimum proficiency selection.")
                    continue

                cursor.execute(
                    """
                    SELECT SkillID
                    FROM dbo.AISkill
                    WHERE SkillID = ?
                      AND IsActive = 1
                    """,
                    skill_id
                )

                if cursor.fetchone() is None:
                    errors.append("One of the selected AI skills is unavailable.")
                    continue

                required_skills.append((
                    skill_id,
                    proficiency,
                    1 if skill_id in mandatory_skill_ids else 0
                ))

            current_app.logger.info(
                "Validated AI skills for project: %s",
                required_skills
            )

            # Collect and validate selected AI services

            project_service_ids_raw = request.form.getlist("project_service_ids")
            primary_service_raw = request.form.get(
                "primary_service_id", ""
            ).strip()

            selected_service_ids = []
            project_services = []
            primary_service_id = None

            for raw_id in project_service_ids_raw:
                try:
                    service_id = int(raw_id)

                    if service_id <= 0 or service_id in selected_service_ids:
                        errors.append("Invalid or duplicate AI service selection.")
                    else:
                        selected_service_ids.append(service_id)

                except (TypeError, ValueError):
                    errors.append("Invalid AI service selection.")

            # A primary service must be one of the selected services

            if primary_service_raw:
                try:
                    primary_service_id = int(primary_service_raw)

                    if primary_service_id not in selected_service_ids:
                        errors.append(
                            "The primary service must also be selected for the project."
                        )

                except (TypeError, ValueError):
                    errors.append("Invalid primary service selection.")

            elif selected_service_ids:
                errors.append("Please select one primary service.")

            # Confirm every selected service is active

            for service_id in selected_service_ids:
                cursor.execute(
                    """
                    SELECT ServiceID
                    FROM dbo.AIService
                    WHERE ServiceID = ?
                      AND IsActive = 1
                    """,
                    service_id
                )

                if cursor.fetchone() is None:
                    errors.append(
                        "One of the selected AI services is unavailable."
                    )
                else:
                    project_services.append((
                        service_id,
                        1 if service_id == primary_service_id else 0
                    ))

            # Stop before creating a project if any validation failed

            if errors:
                for error in errors:
                    flash(error, "error")

                return redirect(url_for("main.client_projects"))

            # Create the project using the existing stored procedure

            cursor.execute(
                """
                DECLARE @NewProjectID INT;

                EXEC dbo.usp_CreateProject
                    @ClientID = ?,
                    @ProjectTitle = ?,
                    @ProjectDescription = ?,
                    @BudgetMin = ?,
                    @BudgetMax = ?,
                    @Deadline = ?,
                    @CurrencyCode = 'LKR',
                    @Publish = ?,
                    @NewProjectID = @NewProjectID OUTPUT;

                SELECT @NewProjectID AS NewProjectID;
                """,
                session["user_id"],
                project_title,
                project_description,
                budget_min,
                budget_max,
                project_deadline,
                publish
            )

            new_project_id = None

            # Move through the stored procedure result sets to retrieve the ID

            while True:

                if cursor.description:
                    column_names = [
                        column[0]
                        for column in cursor.description
                    ]

                    if "NewProjectID" in column_names:
                        result = cursor.fetchone()

                        if result:
                            new_project_id = result.NewProjectID

                        break

                    cursor.fetchall()

                if not cursor.nextset():
                    break

            if new_project_id is None:
                raise RuntimeError(
                    "The stored procedure did not return a ProjectID."
                )

            # Save the project's requirements

            for requirement_type, description in requirements:
                cursor.execute(
                    """
                    INSERT INTO dbo.ProjectRequirement
                    (
                        ProjectID,
                        RequirementDescription,
                        RequirementType,
                        IsMandatory
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    new_project_id,
                    description,
                    requirement_type,
                    1
                )

            # Save every selected AI skill for this project

            for skill_id, proficiency, is_mandatory in required_skills:
                cursor.execute(
                    """
                    INSERT INTO dbo.ProjectRequiredSkill
                    (
                        ProjectID,
                        SkillID,
                        MinimumProficiency,
                        IsMandatory
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    new_project_id,
                    skill_id,
                    proficiency,
                    is_mandatory
                )

            # Save every selected AI service and mark the primary service

            for service_id, is_primary in project_services:
                cursor.execute(
                    """
                    INSERT INTO dbo.ProjectService
                    (
                        ProjectID,
                        ServiceID,
                        IsPrimary
                    )
                    VALUES (?, ?, ?)
                    """,
                    new_project_id,
                    service_id,
                    is_primary
                )

            connection.commit()

            current_app.logger.info(
                "Project %s created by ClientID %s with %s AI skill requirements and %s AI services.",
                new_project_id,
                session["user_id"],
                len(required_skills),
                len(project_services)
            )

            if publish:
                flash("Your project has been published successfully.", "success")
            else:
                flash("Your project has been saved as a draft.", "success")

            return redirect(url_for("main.client_projects"))

        # Retrieve active AI skills for the project form

        cursor.execute(
            """
            SELECT
                SkillID,
                SkillName,
                SkillCategory
            FROM dbo.AISkill
            WHERE IsActive = 1
            ORDER BY SkillCategory, SkillName
            """
        )

        available_skills = [
            {
                "skill_id": row.SkillID,
                "skill_name": row.SkillName,
                "skill_category": row.SkillCategory
            }
            for row in cursor.fetchall()
        ]

        # Retrieve active AI services for the project form

        cursor.execute(
            """
            SELECT
                ServiceID,
                ServiceName,
                ServiceCategory
            FROM dbo.AIService
            WHERE IsActive = 1
            ORDER BY ServiceCategory, ServiceName
            """
        )

        available_services = [
            {
                "service_id": row.ServiceID,
                "service_name": row.ServiceName,
                "service_category": row.ServiceCategory
            }
            for row in cursor.fetchall()
        ]

        # Retrieve projects posted by the logged-in client

        cursor.execute(
            """
            SELECT
                ProjectID,
                ProjectTitle,
                ProjectDescription,
                BudgetMin,
                BudgetMax,
                CurrencyCode,
                Deadline,
                ProjectStatus
            FROM dbo.Project
            WHERE ClientID = ?
            ORDER BY CreatedAt DESC
            """,
            session["user_id"]
        )

        project_rows = cursor.fetchall()

        # Retrieve proposals received for this client's projects

        cursor.execute(
            """
            SELECT
                pr.ProposalID,
                pr.ProjectID,
                pr.CoverLetter,
                pr.ProposedAmount,
                pr.EstimatedDurationDays,
                pr.ProposalStatus,
                pr.SubmittedAt,
                u.FullName AS FreelancerName,
                f.ProfessionalTitle,
                f.YearsExperience,
                f.Location,
                f.PortfolioURL
            FROM dbo.Proposal pr
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount u
                ON u.UserID = pr.FreelancerID
            INNER JOIN dbo.Freelancer f
                ON f.FreelancerID = pr.FreelancerID
            WHERE p.ClientID = ?
            ORDER BY pr.SubmittedAt DESC, pr.ProposalID DESC
            """,
            session["user_id"]
        )

        proposals_by_project = {}

        for proposal_row in cursor.fetchall():

            project_proposals = proposals_by_project.setdefault(
                proposal_row.ProjectID,
                []
            )

            project_proposals.append({
                "proposal_id": proposal_row.ProposalID,
                "cover_letter": proposal_row.CoverLetter,
                "proposed_amount": proposal_row.ProposedAmount,
                "estimated_duration_days": proposal_row.EstimatedDurationDays,
                "proposal_status": proposal_row.ProposalStatus,
                "submitted_at": proposal_row.SubmittedAt,
                "freelancer_name": proposal_row.FreelancerName,
                "professional_title": proposal_row.ProfessionalTitle,
                "years_experience": proposal_row.YearsExperience,
                "location": proposal_row.Location,
                "portfolio_url": proposal_row.PortfolioURL
            })

        # Retrieve assignment and progress information for this client's projects

        
        # Retrieve assignment, progress and client review information

        cursor.execute(
            """
            SELECT
                p.ProjectID,
                a.AssignmentID,
                a.ProposalID,
                a.AgreedAmount,
                a.StartDate,
                a.ExpectedEndDate,
                a.ActualEndDate,
                a.AssignmentStatus,
                freelancer_user.FullName AS FreelancerName,
                f.ProfessionalTitle,
                pu.UpdateID,
                pu.UpdateTitle,
                pu.UpdateDescription,
                pu.ProgressPercentage,
                pu.UpdateDate,
                updated_by.FullName AS UpdatedByName,
                client_review.ReviewID AS ClientReviewID,
                client_review.Rating AS ClientReviewRating,
                client_review.Comment AS ClientReviewComment
            FROM dbo.Project p
            INNER JOIN dbo.Proposal pr
                ON pr.ProjectID = p.ProjectID
               AND pr.ProposalStatus = 'Accepted'
            INNER JOIN dbo.Assignment a
                ON a.ProposalID = pr.ProposalID
            INNER JOIN dbo.UserAccount freelancer_user
                ON freelancer_user.UserID = pr.FreelancerID
            LEFT JOIN dbo.Freelancer f
                ON f.FreelancerID = pr.FreelancerID
            LEFT JOIN dbo.ProjectUpdate pu
                ON pu.AssignmentID = a.AssignmentID
            LEFT JOIN dbo.UserAccount updated_by
                ON updated_by.UserID = pu.UpdatedByUserID
            LEFT JOIN dbo.Review client_review
                ON client_review.AssignmentID = a.AssignmentID
               AND client_review.ReviewerUserID = p.ClientID
            WHERE p.ClientID = ?
            ORDER BY
                p.ProjectID,
                pu.UpdateDate DESC,
                pu.UpdateID DESC
            """,
            session["user_id"]
        )

        assignments_by_project = {}

        for assignment_row in cursor.fetchall():

            assignment = assignments_by_project.setdefault(
                assignment_row.ProjectID,
                {
                    "assignment_id": assignment_row.AssignmentID,
                    "proposal_id": assignment_row.ProposalID,
                    "agreed_amount": assignment_row.AgreedAmount,
                    "start_date": assignment_row.StartDate,
                    "expected_end_date": assignment_row.ExpectedEndDate,
                    "actual_end_date": assignment_row.ActualEndDate,
                    "assignment_status": assignment_row.AssignmentStatus,
                    "freelancer_name": assignment_row.FreelancerName,
                    "professional_title": assignment_row.ProfessionalTitle,
                    "client_review_id": assignment_row.ClientReviewID,
                    "client_review_rating": assignment_row.ClientReviewRating,
                    "client_review_comment": assignment_row.ClientReviewComment,
                    "progress": 0,
                    "updates": []
                }
            )

            if assignment_row.UpdateID is not None:

                assignment["updates"].append({
                    "update_id": assignment_row.UpdateID,
                    "title": assignment_row.UpdateTitle,
                    "description": assignment_row.UpdateDescription,
                    "progress_percentage": assignment_row.ProgressPercentage,
                    "update_date": assignment_row.UpdateDate,
                    "updated_by": assignment_row.UpdatedByName
                })

                # The newest update is retrieved first.
                if len(assignment["updates"]) == 1:
                    assignment["progress"] = assignment_row.ProgressPercentage

        # Prepare the projects and attach their received proposals and assignment

        my_projects = []

        for row in project_rows:

            if row.BudgetMin is not None and row.BudgetMax is not None:
                budget_display = (
                    f"{row.CurrencyCode} "
                    f"{row.BudgetMin:,.2f} - {row.BudgetMax:,.2f}"
                )
            elif row.BudgetMin is not None:
                budget_display = f"From {row.CurrencyCode} {row.BudgetMin:,.2f}"
            elif row.BudgetMax is not None:
                budget_display = f"Up to {row.CurrencyCode} {row.BudgetMax:,.2f}"
            else:
                budget_display = "Negotiable"

            my_projects.append({
                "project_id": row.ProjectID,
                "project_title": row.ProjectTitle,
                "project_description": row.ProjectDescription,
                "budget_display": budget_display,
                "deadline": row.Deadline,
                "project_status": row.ProjectStatus,
                "proposals": proposals_by_project.get(row.ProjectID, []),
                "assignment": assignments_by_project.get(row.ProjectID)
            })

        return render_template(
            "client_projects.html",
            my_projects=my_projects,
            available_skills=available_skills,
            available_services=available_services
        )

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client project database operation failed."
        )

        flash(
            "Unable to complete the project operation. Please check your information and try again.",
            "error"
        )

        return redirect(url_for("main.client_projects"))

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Unexpected client project operation error."
        )

        flash(
            "Project operation could not be completed. Please try again.",
            "error"
        )

        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

@main_bp.route("/freelancer/projects")
def browse_freelancer_projects():
    """Show published projects that are currently open to freelancers."""

    if not session.get("user_id"):
        flash("Please login to browse projects.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can browse available projects.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.ProjectID,
                p.ProjectTitle,
                p.ProjectDescription,
                p.BudgetMin,
                p.BudgetMax,
                p.CurrencyCode,
                p.Deadline,
                p.CreatedAt,
                u.FullName AS ClientFullName,
                c.ClientType,
                c.OrganizationName
            FROM dbo.Project p
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount u
                ON u.UserID = c.ClientID
            WHERE p.ProjectStatus = 'Open'
            ORDER BY p.CreatedAt DESC, p.ProjectID DESC
            """
        )

        projects = []

        for row in cursor.fetchall():
            if row.BudgetMin is not None and row.BudgetMax is not None:
                budget_display = (
                    f"{row.CurrencyCode} "
                    f"{row.BudgetMin:,.2f} - {row.BudgetMax:,.2f}"
                )
            elif row.BudgetMin is not None:
                budget_display = f"From {row.CurrencyCode} {row.BudgetMin:,.2f}"
            elif row.BudgetMax is not None:
                budget_display = f"Up to {row.CurrencyCode} {row.BudgetMax:,.2f}"
            else:
                budget_display = "Negotiable"

            client_display = row.ClientFullName
            if row.ClientType == "Organization" and row.OrganizationName:
                client_display = row.OrganizationName

            projects.append({
                "project_id": row.ProjectID,
                "project_title": row.ProjectTitle,
                "project_description": row.ProjectDescription,
                "budget_display": budget_display,
                "deadline": row.Deadline,
                "created_at": row.CreatedAt,
                "client_display": client_display
            })

        return render_template(
            "freelancer_projects.html",
            projects=projects
        )

    except pyodbc.Error:
        current_app.logger.exception(
            "Freelancer project discovery database query failed."
        )
        flash("Unable to load available projects. Please try again.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@main_bp.route("/freelancer/projects/<int:project_id>")
def freelancer_project_details(project_id):
    """Show the full details of one project that is open to freelancers."""

    if not session.get("user_id"):
        flash("Please login to view project details.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can view available project details.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.ProjectID,
                p.ProjectTitle,
                p.ProjectDescription,
                p.BudgetMin,
                p.BudgetMax,
                p.CurrencyCode,
                p.Deadline,
                p.CreatedAt,
                u.FullName AS ClientFullName,
                c.ClientType,
                c.OrganizationName
            FROM dbo.Project p
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount u
                ON u.UserID = c.ClientID
            WHERE p.ProjectID = ?
              AND p.ProjectStatus = 'Open'
            """,
            project_id
        )

        row = cursor.fetchone()

        if row is None:
            flash("This project is no longer available.", "error")
            return redirect(url_for("main.browse_freelancer_projects"))

        if row.BudgetMin is not None and row.BudgetMax is not None:
            budget_display = (
                f"{row.CurrencyCode} "
                f"{row.BudgetMin:,.2f} - {row.BudgetMax:,.2f}"
            )
        elif row.BudgetMin is not None:
            budget_display = f"From {row.CurrencyCode} {row.BudgetMin:,.2f}"
        elif row.BudgetMax is not None:
            budget_display = f"Up to {row.CurrencyCode} {row.BudgetMax:,.2f}"
        else:
            budget_display = "Negotiable"

        client_display = row.ClientFullName
        if row.ClientType == "Organization" and row.OrganizationName:
            client_display = row.OrganizationName

        project = {
            "project_id": row.ProjectID,
            "project_title": row.ProjectTitle,
            "project_description": row.ProjectDescription,
            "budget_display": budget_display,
            "deadline": row.Deadline,
            "created_at": row.CreatedAt,
            "client_display": client_display
        }

        cursor.execute(
            """
            SELECT
                RequirementDescription,
                RequirementType,
                IsMandatory
            FROM dbo.ProjectRequirement
            WHERE ProjectID = ?
            ORDER BY RequirementType, RequirementDescription
            """,
            project_id
        )

        requirements = [
            {
                "description": item.RequirementDescription,
                "type": item.RequirementType,
                "is_mandatory": item.IsMandatory
            }
            for item in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT
                s.SkillName,
                s.SkillCategory,
                prs.MinimumProficiency,
                prs.IsMandatory
            FROM dbo.ProjectRequiredSkill prs
            INNER JOIN dbo.AISkill s
                ON s.SkillID = prs.SkillID
            WHERE prs.ProjectID = ?
            ORDER BY s.SkillCategory, s.SkillName
            """,
            project_id
        )

        required_skills = [
            {
                "skill_name": item.SkillName,
                "skill_category": item.SkillCategory,
                "minimum_proficiency": item.MinimumProficiency,
                "is_mandatory": item.IsMandatory
            }
            for item in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT
                s.ServiceName,
                s.ServiceCategory,
                ps.IsPrimary
            FROM dbo.ProjectService ps
            INNER JOIN dbo.AIService s
                ON s.ServiceID = ps.ServiceID
            WHERE ps.ProjectID = ?
            ORDER BY ps.IsPrimary DESC, s.ServiceName
            """,
            project_id
        )

        required_services = [
            {
                "service_name": item.ServiceName,
                "service_category": item.ServiceCategory,
                "is_primary": item.IsPrimary
            }
            for item in cursor.fetchall()
        ]

        # Check whether the current freelancer has already submitted a proposal.
        cursor.execute(
            """
            SELECT
                ProposalID,
                CoverLetter,
                ProposedAmount,
                EstimatedDurationDays,
                ProposalStatus,
                SubmittedAt
            FROM dbo.Proposal
            WHERE ProjectID = ?
              AND FreelancerID = ?
            """,
            project_id,
            session["user_id"]
        )

        proposal_row = cursor.fetchone()
        existing_proposal = None

        if proposal_row is not None:
            existing_proposal = {
                "proposal_id": proposal_row.ProposalID,
                "cover_letter": proposal_row.CoverLetter,
                "proposed_amount": proposal_row.ProposedAmount,
                "estimated_duration_days": proposal_row.EstimatedDurationDays,
                "status": proposal_row.ProposalStatus,
                "submitted_at": proposal_row.SubmittedAt
            }

        return render_template(
            "freelancer_project_details.html",
            project=project,
            requirements=requirements,
            required_skills=required_skills,
            required_services=required_services,
            existing_proposal=existing_proposal
        )

    except pyodbc.Error:
        current_app.logger.exception(
            "Freelancer project details database query failed."
        )
        flash("Unable to load project details. Please try again.", "error")
        return redirect(url_for("main.browse_freelancer_projects"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@main_bp.route(
    "/freelancer/projects/<int:project_id>/proposal",
    methods=["POST"]
)
def submit_project_proposal(project_id):
    """Submit one proposal from the signed-in freelancer for an open project."""

    if not session.get("user_id"):
        flash("Please login before submitting a proposal.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can submit project proposals.", "error")
        return redirect(url_for("main.dashboard"))

    cover_letter = request.form.get("cover_letter", "").strip()
    proposed_amount_raw = request.form.get("proposed_amount", "").strip()
    duration_raw = request.form.get("estimated_duration_days", "").strip()

    errors = []
    proposed_amount = None
    estimated_duration_days = None

    if not cover_letter:
        errors.append("Please provide a cover letter for your proposal.")
    elif len(cover_letter) > 2000:
        errors.append("The cover letter cannot exceed 2000 characters.")

    try:
        proposed_amount = Decimal(proposed_amount_raw)

        if not proposed_amount.is_finite() or proposed_amount <= 0:
            errors.append("Your proposed amount must be greater than zero.")
        elif proposed_amount.as_tuple().exponent < -2:
            errors.append("Your proposed amount can have a maximum of 2 decimal places.")
        elif proposed_amount > Decimal("9999999999.99"):
            errors.append("Your proposed amount is too large.")

    except (InvalidOperation, ValueError):
        errors.append("Please enter a valid proposed amount.")

    try:
        estimated_duration_days = int(duration_raw)

        if estimated_duration_days <= 0:
            errors.append("Estimated duration must be at least 1 day.")
        elif estimated_duration_days > 2147483647:
            errors.append("Estimated duration is too large.")

    except (TypeError, ValueError):
        errors.append("Please enter a valid estimated duration in days.")

    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("main.freelancer_project_details", project_id=project_id))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # The project must still be open when the proposal is submitted.
        cursor.execute(
            """
            SELECT ProjectID
            FROM dbo.Project
            WHERE ProjectID = ?
              AND ProjectStatus = 'Open'
            """,
            project_id
        )

        if cursor.fetchone() is None:
            flash("This project is no longer open for proposals.", "error")
            return redirect(url_for("main.browse_freelancer_projects"))

        # Enforce one proposal per freelancer per project before inserting.
        cursor.execute(
            """
            SELECT ProposalID
            FROM dbo.Proposal
            WHERE ProjectID = ?
              AND FreelancerID = ?
            """,
            project_id,
            session["user_id"]
        )

        if cursor.fetchone() is not None:
            flash("You have already submitted a proposal for this project.", "error")
            return redirect(
                url_for("main.freelancer_project_details", project_id=project_id)
            )

        cursor.execute(
            """
            INSERT INTO dbo.Proposal
            (
                ProjectID,
                FreelancerID,
                CoverLetter,
                ProposedAmount,
                EstimatedDurationDays
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            project_id,
            session["user_id"],
            cover_letter,
            proposed_amount,
            estimated_duration_days
        )

        connection.commit()

        current_app.logger.info(
            "Proposal submitted for ProjectID %s by FreelancerID %s.",
            project_id,
            session["user_id"]
        )

        flash("Your proposal has been submitted successfully.", "success")
        return redirect(
            url_for("main.freelancer_project_details", project_id=project_id)
        )

    except pyodbc.IntegrityError as error:
        if connection:
            connection.rollback()

        error_text = str(error)
        if "UQ_Proposal_Project_Freelancer" in error_text or "2601" in error_text or "2627" in error_text:
            flash("You have already submitted a proposal for this project.", "error")
        else:
            current_app.logger.exception("Proposal insert failed due to a database constraint.")
            flash("Your proposal could not be saved because of a database constraint.", "error")

        return redirect(
            url_for("main.freelancer_project_details", project_id=project_id)
        )

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception("Proposal submission database operation failed.")
        flash("Unable to submit your proposal. Please try again.", "error")
        return redirect(
            url_for("main.freelancer_project_details", project_id=project_id)
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@main_bp.route("/freelancer/proposals")
def freelancer_proposals():

    if not session.get("user_id"):
        flash("Please login to view your proposals.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can view their proposals.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                pr.ProposalID,
                pr.ProjectID,
                p.ProjectTitle,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    u.FullName
                ) AS ClientDisplay,
                pr.ProposedAmount,
                pr.EstimatedDurationDays,
                pr.ProposalStatus,
                pr.SubmittedAt,
                p.ProjectStatus
            FROM dbo.Proposal pr
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount u
                ON u.UserID = p.ClientID
            LEFT JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            WHERE pr.FreelancerID = ?
            ORDER BY pr.SubmittedAt DESC
        """, session["user_id"])

        proposals = cursor.fetchall()

        return render_template(
            "freelancer_proposals.html",
            proposals=proposals
        )

    except pyodbc.Error:
        current_app.logger.exception(
            "Failed to load freelancer proposals."
        )
        flash("Unable to load your proposals.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/freelancer/assignments")
def freelancer_assignments():

    if not session.get("user_id"):
        flash("Please login to view your assignments.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can view assignments.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                a.AssignmentID,
                a.ProposalID,
                a.AgreedAmount,
                a.StartDate,
                a.ExpectedEndDate,
                a.ActualEndDate,
                a.AssignmentStatus,
                a.CreatedAt,
                p.ProjectID,
                p.ProjectTitle,
                p.ProjectDescription,
                p.Deadline,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    client_user.FullName
                ) AS ClientName
            FROM dbo.Assignment a
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount client_user
                ON client_user.UserID = c.ClientID
            WHERE pr.FreelancerID = ?
            ORDER BY a.CreatedAt DESC
            """,
            session["user_id"]
        )

        assignment_rows = cursor.fetchall()

        assignments = []

        for row in assignment_rows:
            assignments.append({
                "assignment_id": row.AssignmentID,
                "proposal_id": row.ProposalID,
                "agreed_amount": row.AgreedAmount,
                "start_date": row.StartDate,
                "expected_end_date": row.ExpectedEndDate,
                "actual_end_date": row.ActualEndDate,
                "assignment_status": row.AssignmentStatus,
                "created_at": row.CreatedAt,
                "project_id": row.ProjectID,
                "project_title": row.ProjectTitle,
                "project_description": row.ProjectDescription,
                "deadline": row.Deadline,
                "client_name": row.ClientName,
                "progress": 0,
                "updates": []
            })

        # Retrieve progress history for this freelancer's assignments.

        cursor.execute(
            """
            SELECT
                pu.UpdateID,
                pu.AssignmentID,
                pu.UpdateTitle,
                pu.UpdateDescription,
                pu.ProgressPercentage,
                pu.UpdateDate,
                u.FullName AS UpdatedByName
            FROM dbo.ProjectUpdate pu
            INNER JOIN dbo.UserAccount u
                ON u.UserID = pu.UpdatedByUserID
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = pu.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            WHERE pr.FreelancerID = ?
            ORDER BY pu.UpdateDate DESC, pu.UpdateID DESC
            """,
            session["user_id"]
        )

        updates_by_assignment = {}

        for row in cursor.fetchall():

            assignment_updates = updates_by_assignment.setdefault(
                row.AssignmentID,
                []
            )

            assignment_updates.append({
                "update_id": row.UpdateID,
                "title": row.UpdateTitle,
                "description": row.UpdateDescription,
                "progress_percentage": row.ProgressPercentage,
                "update_date": row.UpdateDate,
                "updated_by": row.UpdatedByName
            })

        
        # Retrieve reviews already submitted by this freelancer.

        cursor.execute(
            """
            SELECT
                r.AssignmentID,
                r.ReviewID,
                r.Rating,
                r.Comment,
                r.CreatedAt
            FROM dbo.Review r
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = r.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            WHERE pr.FreelancerID = ?
              AND r.ReviewerUserID = ?
            """,
            session["user_id"],
            session["user_id"]
        )

        reviews_by_assignment = {}

        for row in cursor.fetchall():
            reviews_by_assignment[row.AssignmentID] = {
                "review_id": row.ReviewID,
                "rating": row.Rating,
                "comment": row.Comment,
                "created_at": row.CreatedAt
            }

        for assignment in assignments:

            assignment["updates"] = updates_by_assignment.get(
                assignment["assignment_id"],
                []
            )

            assignment["freelancer_review"] = reviews_by_assignment.get(
                assignment["assignment_id"]
            )

            if assignment["updates"]:
                assignment["progress"] = assignment["updates"][0][
                    "progress_percentage"
                ]


        return render_template(
            "freelancer_assignments.html",
            assignments=assignments
        )

    except pyodbc.Error:
        current_app.logger.exception(
            "Freelancer assignments database query failed."
        )

        flash("Unable to load your assignments.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route(
    "/assignments/<int:assignment_id>/dispute",
    methods=["POST"]
)
def raise_dispute(assignment_id):

    if not session.get("user_id"):
        flash("Please login to raise a dispute.", "error")
        return redirect(url_for("main.login"))

    user_role = session.get("user_role")

    if user_role not in ["Freelancer", "Client"]:
        flash("Only clients and freelancers can raise disputes.", "error")
        return redirect(url_for("main.dashboard"))

    subject = (request.form.get("subject") or "").strip()
    description = (request.form.get("description") or "").strip()

    if not subject or len(subject) > 300:
        flash("Enter a dispute subject (maximum 300 characters).", "error")

        if user_role == "Freelancer":
            return redirect(url_for("main.freelancer_assignments"))

        return redirect(url_for("main.client_projects"))

    if not description or len(description) > 4000:
        flash("Enter a dispute description (maximum 4000 characters).", "error")

        if user_role == "Freelancer":
            return redirect(url_for("main.freelancer_assignments"))

        return redirect(url_for("main.client_projects"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                a.AssignmentID,
                pr.FreelancerID,
                p.ClientID
            FROM dbo.Assignment a
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            WHERE a.AssignmentID = ?
            """,
            assignment_id
        )

        assignment = cursor.fetchone()

        if not assignment:
            flash("Assignment not found.", "error")

            if user_role == "Freelancer":
                return redirect(url_for("main.freelancer_assignments"))

            return redirect(url_for("main.client_projects"))

        user_id = session["user_id"]

        if user_role == "Freelancer" and assignment.FreelancerID != user_id:
            flash("You are not authorized to raise a dispute for this assignment.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        if user_role == "Client" and assignment.ClientID != user_id:
            flash("You are not authorized to raise a dispute for this assignment.", "error")
            return redirect(url_for("main.client_projects"))

        cursor.execute(
            """
            INSERT INTO dbo.Dispute
                (AssignmentID, RaisedByUserID, Subject, Description)
            VALUES (?, ?, ?, ?)
            """,
            assignment_id,
            user_id,
            subject,
            description
        )

        connection.commit()

        flash("Your dispute has been submitted successfully.", "success")

        if user_role == "Freelancer":
            return redirect(url_for("main.freelancer_assignments"))

        return redirect(url_for("main.client_projects"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Dispute submission database operation failed."
        )

        flash("Unable to submit your dispute. Please try again.", "error")

        if user_role == "Freelancer":
            return redirect(url_for("main.freelancer_assignments"))

        return redirect(url_for("main.client_projects"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/disputes")
def my_disputes():

    if not session.get("user_id"):
        flash("Please login to view your disputes.", "error")
        return redirect(url_for("main.login"))

    user_role = session.get("user_role")

    if user_role not in ["Freelancer", "Client"]:
        flash("Only clients and freelancers can view disputes.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                d.DisputeID,
                d.AssignmentID,
                d.RaisedByUserID,
                d.ResolvedByUserID,
                d.Subject,
                d.Description,
                d.DisputeStatus,
                d.Resolution,
                d.CreatedAt,
                d.ResolvedAt,
                p.ProjectTitle,
                raised_by.FullName AS RaisedByName,
                resolved_by.FullName AS ResolvedByName
            FROM dbo.Dispute d
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = d.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount raised_by
                ON raised_by.UserID = d.RaisedByUserID
            LEFT JOIN dbo.UserAccount resolved_by
                ON resolved_by.UserID = d.ResolvedByUserID
            WHERE
                (
                    ? = 'Freelancer'
                    AND pr.FreelancerID = ?
                )
                OR
                (
                    ? = 'Client'
                    AND p.ClientID = ?
                )
            ORDER BY d.CreatedAt DESC, d.DisputeID DESC
            """,
            user_role,
            session["user_id"],
            user_role,
            session["user_id"]
        )

        disputes = []

        for row in cursor.fetchall():
            disputes.append({
                "dispute_id": row.DisputeID,
                "assignment_id": row.AssignmentID,
                "project_title": row.ProjectTitle,
                "raised_by": row.RaisedByName,
                "raised_by_user_id": row.RaisedByUserID,
                "subject": row.Subject,
                "description": row.Description,
                "status": row.DisputeStatus,
                "resolution": row.Resolution,
                "created_at": row.CreatedAt,
                "resolved_at": row.ResolvedAt,
                "resolved_by": row.ResolvedByName
            })

        return render_template(
            "my_disputes.html",
            disputes=disputes
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Disputes retrieval database query failed."
        )

        flash("Unable to load your disputes.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route(
    "/freelancer/assignments/<int:assignment_id>/updates",
    methods=["POST"]
)
def submit_project_update(assignment_id):

    if not session.get("user_id"):
        flash("Please login before submitting an update.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can submit progress updates.", "error")
        return redirect(url_for("main.dashboard"))

    update_title = request.form.get(
        "update_title", ""
    ).strip()

    update_description = request.form.get(
        "update_description", ""
    ).strip()

    progress_raw = request.form.get(
        "progress_percentage", ""
    ).strip()

    errors = []
    progress_percentage = None

    if not 1 <= len(update_title) <= 150:
        errors.append("Update title must contain 1 to 150 characters.")

    if not 1 <= len(update_description) <= 1000:
        errors.append("Update description must contain 1 to 1000 characters.")

    try:
        progress_percentage = int(progress_raw)

        if not 0 <= progress_percentage <= 100:
            errors.append("Progress must be between 0 and 100.")

    except (TypeError, ValueError):
        errors.append("Please enter a valid progress percentage.")

    if errors:
        for error in errors:
            flash(error, "error")

        return redirect(url_for("main.freelancer_assignments"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Confirm that this assignment belongs to the logged-in freelancer.

        cursor.execute(
            """
            SELECT
                a.AssignmentStatus,
                (
                    SELECT TOP 1 ProgressPercentage
                    FROM dbo.ProjectUpdate
                    WHERE AssignmentID = a.AssignmentID
                    ORDER BY UpdateDate DESC, UpdateID DESC
                ) AS LatestProgress
            FROM dbo.Assignment a
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            WHERE a.AssignmentID = ?
              AND pr.FreelancerID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        assignment = cursor.fetchone()

        if assignment is None:
            flash("Assignment not found in your account.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        if assignment.AssignmentStatus != "Active":
            flash(
                "Progress updates can only be submitted for active assignments.",
                "error"
            )
            return redirect(url_for("main.freelancer_assignments"))

        # Prevent progress from moving backwards.

        if (
            assignment.LatestProgress is not None
            and progress_percentage < assignment.LatestProgress
        ):
            flash(
                "Progress percentage cannot be lower than the previous update.",
                "error"
            )
            return redirect(url_for("main.freelancer_assignments"))

        cursor.execute(
            """
            INSERT INTO dbo.ProjectUpdate
            (
                AssignmentID,
                UpdatedByUserID,
                UpdateTitle,
                UpdateDescription,
                ProgressPercentage
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            assignment_id,
            session["user_id"],
            update_title,
            update_description,
            progress_percentage
        )

        connection.commit()

        current_app.logger.info(
            "Progress update submitted for AssignmentID %s by FreelancerID %s. Progress: %s%%",
            assignment_id,
            session["user_id"],
            progress_percentage
        )

        flash("Project progress update submitted successfully.", "success")

        return redirect(url_for("main.freelancer_assignments"))

    except pyodbc.Error:
        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Project progress update database operation failed."
        )

        flash("Unable to save your progress update.", "error")
        return redirect(url_for("main.freelancer_assignments"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route(
    "/freelancer/assignments/<int:assignment_id>/complete",
    methods=["POST"]
)
def complete_freelancer_assignment(assignment_id):

    if not session.get("user_id"):
        flash("Please login to manage assignments.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can complete assignments.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Confirm ownership, assignment status and latest progress.

        cursor.execute(
            """
            SELECT
                a.AssignmentStatus,
                a.StartDate,
                (
                    SELECT TOP 1 ProgressPercentage
                    FROM dbo.ProjectUpdate
                    WHERE AssignmentID = a.AssignmentID
                    ORDER BY UpdateDate DESC, UpdateID DESC
                ) AS LatestProgress
            FROM dbo.Assignment a WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            WHERE a.AssignmentID = ?
              AND pr.FreelancerID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        assignment = cursor.fetchone()

        if assignment is None:
            flash("Assignment not found in your account.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        if assignment.AssignmentStatus != "Active":
            flash("Only active assignments can be completed.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        if assignment.LatestProgress is None or assignment.LatestProgress != 100:
            flash(
                "You must submit a 100% progress update before completing this assignment.",
                "error"
            )
            return redirect(url_for("main.freelancer_assignments"))

        # Complete the assignment and record its actual end date.
        # The existing SQL Server trigger updates the Project status.

        cursor.execute(
            """
            UPDATE dbo.Assignment
            SET
                AssignmentStatus = 'Completed',
                ActualEndDate = CONVERT(date, SYSUTCDATETIME())
            WHERE AssignmentID = ?
              AND AssignmentStatus = 'Active'
            """,
            assignment_id
        )

        if cursor.rowcount != 1:
            raise RuntimeError(
                "The assignment status changed before completion."
            )

        connection.commit()

        current_app.logger.info(
            "Assignment %s completed by FreelancerID %s.",
            assignment_id,
            session["user_id"]
        )

        flash(
            "Assignment completed successfully. The client can now review the completed project.",
            "success"
        )

        return redirect(url_for("main.freelancer_assignments"))

    except pyodbc.IntegrityError:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Assignment completion failed due to a database constraint."
        )

        flash(
            "The assignment could not be completed because its date or status violates a database constraint.",
            "error"
        )
        return redirect(url_for("main.freelancer_assignments"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Assignment completion database operation failed."
        )

        flash("Unable to complete the assignment. Please try again.", "error")
        return redirect(url_for("main.freelancer_assignments"))

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Unexpected assignment completion error."
        )

        flash("Assignment completion could not be processed.", "error")
        return redirect(url_for("main.freelancer_assignments"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/client/payments", methods=["GET", "POST"])
def client_payments():

    if not session.get("user_id"):
        flash("Please login to manage payments.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Client":
        flash("Only clients can manage payments.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            assignment_raw = request.form.get(
                "assignment_id", ""
            ).strip()

            amount_raw = request.form.get(
                "amount", ""
            ).strip()

            payment_method = request.form.get(
                "payment_method", ""
            ).strip()

            transaction_reference = request.form.get(
                "transaction_reference", ""
            ).strip() or None

            notes = request.form.get(
                "notes", ""
            ).strip() or None

            errors = []
            assignment_id = None
            amount = None

            try:
                assignment_id = int(assignment_raw)

                if assignment_id <= 0:
                    errors.append("Invalid assignment selection.")

            except ValueError:
                errors.append("Please select a valid assignment.")

            try:
                amount = Decimal(amount_raw)

                if not amount.is_finite() or amount <= 0:
                    errors.append("Payment amount must be greater than zero.")

                elif amount.as_tuple().exponent < -2:
                    errors.append(
                        "Payment amount can have a maximum of 2 decimal places."
                    )

                elif amount > Decimal("9999999999.99"):
                    errors.append("Payment amount exceeds the allowed limit.")

            except InvalidOperation:
                errors.append("Please enter a valid payment amount.")

            allowed_methods = (
                "BankTransfer",
                "Card",
                "Cash",
                "PayPal",
                "Other"
            )

            if payment_method not in allowed_methods:
                errors.append("Please select a valid payment method.")

            if transaction_reference and len(transaction_reference) > 200:
                errors.append("Transaction reference cannot exceed 200 characters.")

            if notes and len(notes) > 1000:
                errors.append("Payment notes cannot exceed 1000 characters.")

            if errors:
                for error in errors:
                    flash(error, "error")

                return redirect(url_for("main.client_payments"))

            # Confirm assignment ownership and reserve the payment amount.

            cursor.execute(
                """
                SELECT
                    a.AgreedAmount,
                    COALESCE(
                        SUM(
                            CASE
                                WHEN pay.PaymentStatus IN ('Pending', 'Completed')
                                THEN pay.Amount
                                ELSE 0
                            END
                        ),
                        0
                    ) AS ReservedAmount
                FROM dbo.Assignment a WITH (UPDLOCK, HOLDLOCK)
                INNER JOIN dbo.Proposal pr
                    ON pr.ProposalID = a.ProposalID
                INNER JOIN dbo.Project p
                    ON p.ProjectID = pr.ProjectID
                LEFT JOIN dbo.Payment pay WITH (UPDLOCK, HOLDLOCK)
                    ON pay.AssignmentID = a.AssignmentID
                WHERE a.AssignmentID = ?
                  AND p.ClientID = ?
                  AND a.AssignmentStatus IN ('Active', 'Completed')
                GROUP BY a.AgreedAmount
                """,
                assignment_id,
                session["user_id"]
            )

            assignment = cursor.fetchone()

            if assignment is None:
                flash(
                    "The selected assignment was not found in your account or is unavailable for payment.",
                    "error"
                )
                return redirect(url_for("main.client_payments"))

            remaining_amount = (
                assignment.AgreedAmount - assignment.ReservedAmount
            )

            if amount > remaining_amount:
                flash(
                    f"Payment exceeds the remaining amount of LKR {remaining_amount:,.2f}.",
                    "error"
                )
                return redirect(url_for("main.client_payments"))

            # Create a pending payment record.

            cursor.execute(
                """
                INSERT INTO dbo.Payment
                (
                    AssignmentID,
                    Amount,
                    PaymentMethod,
                    PaymentStatus,
                    TransactionReference,
                    Notes
                )
                VALUES (?, ?, ?, 'Pending', ?, ?)
                """,
                assignment_id,
                amount,
                payment_method,
                transaction_reference,
                notes
            )

            connection.commit()

            current_app.logger.info(
                "Pending payment recorded for AssignmentID %s by ClientID %s.",
                assignment_id,
                session["user_id"]
            )

            flash(
                "Payment record created successfully with Pending status.",
                "success"
            )

            return redirect(url_for("main.client_payments"))

        # Retrieve this client's assignments and payment history.

        cursor.execute(
            """
            SELECT
                a.AssignmentID,
                a.AgreedAmount,
                a.AssignmentStatus,
                p.ProjectTitle,
                fu.FullName AS FreelancerName,
                pay.PaymentID,
                pay.Amount,
                pay.PaymentDate,
                pay.PaymentMethod,
                pay.PaymentStatus,
                pay.TransactionReference,
                pay.Notes
            FROM dbo.Assignment a
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.UserAccount fu
                ON fu.UserID = pr.FreelancerID
            LEFT JOIN dbo.Payment pay
                ON pay.AssignmentID = a.AssignmentID
            WHERE p.ClientID = ?
            ORDER BY a.CreatedAt DESC, pay.PaymentDate DESC
            """,
            session["user_id"]
        )

        assignments_by_id = {}

        for row in cursor.fetchall():

            assignment = assignments_by_id.setdefault(
                row.AssignmentID,
                {
                    "assignment_id": row.AssignmentID,
                    "project_title": row.ProjectTitle,
                    "freelancer_name": row.FreelancerName,
                    "agreed_amount": row.AgreedAmount,
                    "assignment_status": row.AssignmentStatus,
                    "payments": []
                }
            )

            if row.PaymentID is not None:
                assignment["payments"].append({
                    "payment_id": row.PaymentID,
                    "amount": row.Amount,
                    "payment_date": row.PaymentDate,
                    "payment_method": row.PaymentMethod,
                    "payment_status": row.PaymentStatus,
                    "transaction_reference": row.TransactionReference,
                    "notes": row.Notes
                })

        assignments = list(assignments_by_id.values())

        return render_template(
            "client_payments.html",
            assignments=assignments
        )

    except pyodbc.IntegrityError:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client payment failed due to a database integrity constraint."
        )

        flash(
            "Payment could not be saved. Check the transaction reference and payment details.",
            "error"
        )

        return redirect(url_for("main.client_payments"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client payment database operation failed."
        )

        flash("Unable to process the payment operation.", "error")
        return redirect(url_for("main.dashboard"))

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Unexpected client payment operation error."
        )

        flash("Payment operation could not be completed.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route(
    "/client/payments/<int:payment_id>/complete",
    methods=["POST"]
)
def complete_client_payment(payment_id):

    if not session.get("user_id"):
        flash("Please login to manage payments.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Client":
        flash("Only clients can confirm payments.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Lock the assignment and payment while confirming payment.

        cursor.execute(
            """
            SELECT
                pay.AssignmentID,
                pay.Amount,
                pay.PaymentStatus,
                a.AgreedAmount
            FROM dbo.Assignment a WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN dbo.Payment pay WITH (UPDLOCK, HOLDLOCK)
                ON pay.AssignmentID = a.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            WHERE pay.PaymentID = ?
              AND p.ClientID = ?
            """,
            payment_id,
            session["user_id"]
        )

        payment = cursor.fetchone()

        if payment is None:
            flash("Payment was not found in your account.", "error")
            return redirect(url_for("main.client_payments"))

        if payment.PaymentStatus != "Pending":
            flash("Only pending payments can be confirmed.", "error")
            return redirect(url_for("main.client_payments"))

        # Check the completed payment total before confirmation.

        cursor.execute(
            """
            SELECT COALESCE(SUM(Amount), 0) AS TotalCompleted
            FROM dbo.Payment
            WHERE AssignmentID = ?
              AND PaymentStatus = 'Completed'
              AND PaymentID <> ?
            """,
            payment.AssignmentID,
            payment_id
        )

        completed_total = cursor.fetchone().TotalCompleted

        new_completed_total = completed_total + payment.Amount

        if new_completed_total > payment.AgreedAmount:
            flash(
                "This payment would exceed the agreed assignment amount.",
                "error"
            )
            return redirect(url_for("main.client_payments"))

        # Confirm the payment. The existing SQL trigger performs
        # the final completed-payment amount validation.

        cursor.execute(
            """
            UPDATE dbo.Payment
            SET PaymentStatus = 'Completed'
            WHERE PaymentID = ?
              AND PaymentStatus = 'Pending'
            """,
            payment_id
        )

        if cursor.rowcount != 1:
            raise RuntimeError(
                "The payment status changed before confirmation."
            )

        connection.commit()

        current_app.logger.info(
            "Payment %s confirmed by ClientID %s.",
            payment_id,
            session["user_id"]
        )

        flash("Payment marked as completed successfully.", "success")

        return redirect(url_for("main.client_payments"))

    except pyodbc.Error as error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client payment confirmation failed."
        )

        if "51003" in str(error):
            flash(
                "Completed payments cannot exceed the agreed assignment amount.",
                "error"
            )
        else:
            flash("Unable to confirm this payment. Please try again.", "error")

        return redirect(url_for("main.client_payments"))

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Unexpected payment confirmation error."
        )

        flash("Payment confirmation could not be completed.", "error")
        return redirect(url_for("main.client_payments"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/freelancer/payments")
def freelancer_payment_history():

    if not session.get("user_id"):
        flash("Please login to view your payment history.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can view payment history.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                a.AssignmentID,
                a.AgreedAmount,
                a.AssignmentStatus,
                p.ProjectTitle,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    client_user.FullName
                ) AS ClientName,
                pay.PaymentID,
                pay.Amount,
                pay.PaymentDate,
                pay.PaymentMethod,
                pay.PaymentStatus,
                pay.TransactionReference,
                pay.Notes
            FROM dbo.Assignment a
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            INNER JOIN dbo.Client c
                ON c.ClientID = p.ClientID
            INNER JOIN dbo.UserAccount client_user
                ON client_user.UserID = c.ClientID
            LEFT JOIN dbo.Payment pay
                ON pay.AssignmentID = a.AssignmentID
            WHERE pr.FreelancerID = ?
            ORDER BY a.CreatedAt DESC, pay.PaymentDate DESC
            """,
            session["user_id"]
        )

        assignments_by_id = {}

        for row in cursor.fetchall():

            assignment = assignments_by_id.setdefault(
                row.AssignmentID,
                {
                    "assignment_id": row.AssignmentID,
                    "project_title": row.ProjectTitle,
                    "client_name": row.ClientName,
                    "agreed_amount": row.AgreedAmount,
                    "assignment_status": row.AssignmentStatus,
                    "payments": []
                }
            )

            if row.PaymentID is not None:
                assignment["payments"].append({
                    "payment_id": row.PaymentID,
                    "amount": row.Amount,
                    "payment_date": row.PaymentDate,
                    "payment_method": row.PaymentMethod,
                    "payment_status": row.PaymentStatus,
                    "transaction_reference": row.TransactionReference,
                    "notes": row.Notes
                })

        assignments = list(assignments_by_id.values())

        return render_template(
            "freelancer_payments.html",
            assignments=assignments
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Freelancer payment history database query failed."
        )

        flash("Unable to load your payment history.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route("/freelancer/reviews")
def freelancer_reviews():

    if not session.get("user_id"):
        flash("Please login to view your reviews.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can view reviews.", "error")
        return redirect(url_for("main.dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                COUNT(*) AS TotalReviews,
                COALESCE(
                    AVG(CAST(Rating AS DECIMAL(4, 2))),
                    0
                ) AS AverageRating
            FROM dbo.Review
            WHERE RevieweeUserID = ?
            """,
            session["user_id"]
        )

        stats = cursor.fetchone()

        total_reviews = stats.TotalReviews or 0
        average_rating = float(stats.AverageRating or 0)

        cursor.execute(
            """
            SELECT
                r.ReviewID,
                r.AssignmentID,
                r.Rating,
                r.Comment,
                r.CreatedAt,
                p.ProjectTitle,
                COALESCE(
                    NULLIF(c.OrganizationName, ''),
                    reviewer.FullName
                ) AS ClientName
            FROM dbo.Review r
            INNER JOIN dbo.UserAccount reviewer
                ON reviewer.UserID = r.ReviewerUserID
            LEFT JOIN dbo.Client c
                ON c.ClientID = r.ReviewerUserID
            INNER JOIN dbo.Assignment a
                ON a.AssignmentID = r.AssignmentID
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            WHERE r.RevieweeUserID = ?
            ORDER BY r.CreatedAt DESC, r.ReviewID DESC
            """,
            session["user_id"]
        )

        reviews = []

        for row in cursor.fetchall():
            reviews.append({
                "review_id": row.ReviewID,
                "assignment_id": row.AssignmentID,
                "rating": row.Rating,
                "comment": row.Comment,
                "created_at": row.CreatedAt,
                "project_title": row.ProjectTitle,
                "client_name": row.ClientName
            })

        return render_template(
            "freelancer_reviews.html",
            reviews=reviews,
            total_reviews=total_reviews,
            average_rating=average_rating
        )

    except pyodbc.Error:

        current_app.logger.exception(
            "Freelancer reviews database query failed."
        )

        flash("Unable to load your reviews.", "error")
        return redirect(url_for("main.dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

@main_bp.route(
    "/client/assignments/<int:assignment_id>/review",
    methods=["POST"]
)
def submit_client_review(assignment_id):

    if not session.get("user_id"):
        flash("Please login to submit a review.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Client":
        flash("Only clients can review completed assignments.", "error")
        return redirect(url_for("main.dashboard"))

    rating_raw = request.form.get("rating", "").strip()
    comment = request.form.get("comment", "").strip() or None

    errors = []
    rating = None

    try:
        rating = int(rating_raw)

        if not 1 <= rating <= 5:
            errors.append("Rating must be between 1 and 5.")

    except ValueError:
        errors.append("Please select a valid rating.")

    if comment and len(comment) > 1000:
        errors.append("Review comment cannot exceed 1000 characters.")

    if errors:
        for error in errors:
            flash(error, "error")

        return redirect(url_for("main.client_projects"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Confirm the client owns the completed assignment.

        cursor.execute(
            """
            SELECT
                a.AssignmentStatus,
                pr.FreelancerID,
                pr.ProposalStatus
            FROM dbo.Assignment a WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            WHERE a.AssignmentID = ?
              AND p.ClientID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        assignment = cursor.fetchone()

        if assignment is None:
            flash("Assignment not found in your account.", "error")
            return redirect(url_for("main.client_projects"))

        if assignment.AssignmentStatus != "Completed":
            flash(
                "Only completed assignments can be reviewed.",
                "error"
            )
            return redirect(url_for("main.client_projects"))

        if assignment.ProposalStatus != "Accepted":
            flash("The assigned proposal is not accepted.", "error")
            return redirect(url_for("main.client_projects"))

        # Check whether this client has already reviewed the assignment.

        cursor.execute(
            """
            SELECT ReviewID
            FROM dbo.Review
            WHERE AssignmentID = ?
              AND ReviewerUserID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        if cursor.fetchone():
            flash(
                "You have already submitted a review for this assignment.",
                "error"
            )
            return redirect(url_for("main.client_projects"))

        # Save the review for the assigned freelancer.

        cursor.execute(
            """
            INSERT INTO dbo.Review
            (
                AssignmentID,
                ReviewerUserID,
                RevieweeUserID,
                Rating,
                Comment
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            assignment_id,
            session["user_id"],
            assignment.FreelancerID,
            rating,
            comment
        )

        connection.commit()

        current_app.logger.info(
            "Client %s submitted a %s-star review for AssignmentID %s.",
            session["user_id"],
            rating,
            assignment_id
        )

        flash("Your review was submitted successfully.", "success")

        return redirect(url_for("main.client_projects"))

    except pyodbc.IntegrityError:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client review rejected by a database integrity constraint."
        )

        flash(
            "You may have already reviewed this assignment.",
            "error"
        )
        return redirect(url_for("main.client_projects"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Client review database operation failed."
        )

        flash("Unable to submit your review.", "error")
        return redirect(url_for("main.client_projects"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@main_bp.route(
    "/freelancer/assignments/<int:assignment_id>/review",
    methods=["POST"]
)
def submit_freelancer_review(assignment_id):

    if not session.get("user_id"):
        flash("Please login to submit a review.", "error")
        return redirect(url_for("main.login"))

    if session.get("user_role") != "Freelancer":
        flash("Only freelancers can review completed assignments.", "error")
        return redirect(url_for("main.dashboard"))

    rating_raw = request.form.get("rating", "").strip()
    comment = request.form.get("comment", "").strip() or None

    errors = []
    rating = None

    try:
        rating = int(rating_raw)

        if not 1 <= rating <= 5:
            errors.append("Rating must be between 1 and 5.")

    except ValueError:
        errors.append("Please select a valid rating.")

    if comment and len(comment) > 1000:
        errors.append("Review comment cannot exceed 1000 characters.")

    if errors:
        for error in errors:
            flash(error, "error")

        return redirect(url_for("main.freelancer_assignments"))

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Confirm the freelancer owns the completed assignment.

        cursor.execute(
            """
            SELECT
                a.AssignmentStatus,
                p.ClientID,
                pr.ProposalStatus
            FROM dbo.Assignment a WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN dbo.Proposal pr
                ON pr.ProposalID = a.ProposalID
            INNER JOIN dbo.Project p
                ON p.ProjectID = pr.ProjectID
            WHERE a.AssignmentID = ?
              AND pr.FreelancerID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        assignment = cursor.fetchone()

        if assignment is None:
            flash("Assignment not found in your account.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        if assignment.AssignmentStatus != "Completed":
            flash(
                "Only completed assignments can be reviewed.",
                "error"
            )
            return redirect(url_for("main.freelancer_assignments"))

        if assignment.ProposalStatus != "Accepted":
            flash("The assigned proposal is not accepted.", "error")
            return redirect(url_for("main.freelancer_assignments"))

        # Check whether this freelancer has already reviewed the client.

        cursor.execute(
            """
            SELECT ReviewID
            FROM dbo.Review
            WHERE AssignmentID = ?
              AND ReviewerUserID = ?
            """,
            assignment_id,
            session["user_id"]
        )

        if cursor.fetchone():
            flash(
                "You have already submitted a review for this assignment.",
                "error"
            )
            return redirect(url_for("main.freelancer_assignments"))

        # Save the review for the client.

        cursor.execute(
            """
            INSERT INTO dbo.Review
            (
                AssignmentID,
                ReviewerUserID,
                RevieweeUserID,
                Rating,
                Comment
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            assignment_id,
            session["user_id"],
            assignment.ClientID,
            rating,
            comment
        )

        connection.commit()

        current_app.logger.info(
            "Freelancer %s submitted a %s-star review for AssignmentID %s.",
            session["user_id"],
            rating,
            assignment_id
        )

        flash("Your review for the client was submitted successfully.", "success")

        return redirect(url_for("main.freelancer_assignments"))

    except pyodbc.IntegrityError:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer review rejected by a database integrity constraint."
        )

        flash(
            "You may have already reviewed this assignment.",
            "error"
        )
        return redirect(url_for("main.freelancer_assignments"))

    except pyodbc.Error:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Freelancer review database operation failed."
        )

        flash("Unable to submit your review.", "error")
        return redirect(url_for("main.freelancer_assignments"))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

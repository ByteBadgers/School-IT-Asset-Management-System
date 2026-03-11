import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "instance" / "asset_management.db"

app = Flask(__name__)


def get_db_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


@app.route("/")
def dashboard():
    connection = get_db_connection()
    cursor = connection.cursor()

    total_assets = cursor.execute(
        "SELECT COUNT(*) AS count FROM Assets"
    ).fetchone()["count"]

    available_assets = cursor.execute(
        """
        SELECT COUNT(*) AS count
        FROM Assets a
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        WHERE s.StatusName = 'Available'
        """
    ).fetchone()["count"]

    assigned_assets = cursor.execute(
        """
        SELECT COUNT(*) AS count
        FROM Assets a
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        WHERE s.StatusName = 'Assigned'
        """
    ).fetchone()["count"]

    repair_assets = cursor.execute(
        """
        SELECT COUNT(*) AS count
        FROM Assets a
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        WHERE s.StatusName = 'In Repair'
        """
    ).fetchone()["count"]

    recent_assets = cursor.execute(
        """
        SELECT
            a.AssetID,
            a.AssetTag,
            a.DeviceName,
            a.Model,
            a.Manufacturer,
            c.CategoryName,
            s.StatusName
        FROM Assets a
        JOIN AssetCategories c ON a.CategoryID = c.CategoryID
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        ORDER BY a.AssetID DESC
        LIMIT 5
        """
    ).fetchall()

    recent_assignments = cursor.execute(
        """
        SELECT
            aa.AssignmentID,
            a.AssetID,
            a.AssetTag,
            a.DeviceName,
            u.FirstName || ' ' || u.LastName AS FullName,
            aa.AssignedDate
        FROM AssetAssignments aa
        JOIN Assets a ON aa.AssetID = a.AssetID
        JOIN Users u ON aa.UserID = u.UserID
        ORDER BY aa.AssignedDate DESC
        LIMIT 5
        """
    ).fetchall()

    open_repairs = cursor.execute(
        """
        SELECT
            rt.TicketID,
            rt.AssetID,
            a.AssetTag,
            a.DeviceName,
            rt.IssueDescription,
            rt.DateReported,
            rt.TicketStatus
        FROM RepairTickets rt
        JOIN Assets a ON rt.AssetID = a.AssetID
        WHERE rt.TicketStatus != 'Closed'
        ORDER BY rt.DateReported DESC
        LIMIT 5
        """
    ).fetchall()

    connection.close()

    return render_template(
        "dashboard.html",
        total_assets=total_assets,
        available_assets=available_assets,
        assigned_assets=assigned_assets,
        repair_assets=repair_assets,
        recent_assets=recent_assets,
        recent_assignments=recent_assignments,
        open_repairs=open_repairs
    )
@app.route("/assets")
def assets():
    connection = get_db_connection()

    search = request.args.get("search", "").strip()

    base_query = """
        SELECT
            a.AssetID,
            a.AssetTag,
            a.SerialNumber,
            a.DeviceName,
            a.Model,
            a.Manufacturer,
            c.CategoryName,
            s.StatusName,
            a.PurchaseDate,
            a.WarrantyExpiration,
            a.Notes,
            (
                SELECT u.FirstName || ' ' || u.LastName
                FROM AssetAssignments aa
                JOIN Users u ON aa.UserID = u.UserID
                WHERE aa.AssetID = a.AssetID
                  AND aa.ReturnedDate IS NULL
                ORDER BY aa.AssignedDate DESC
                LIMIT 1
            ) AS AssignedTo
        FROM Assets a
        JOIN AssetCategories c ON a.CategoryID = c.CategoryID
        JOIN AssetStatus s ON a.StatusID = s.StatusID
    """

    if search:
        asset_rows = connection.execute(
            base_query + """
            WHERE
                a.AssetTag LIKE ?
                OR a.SerialNumber LIKE ?
                OR a.DeviceName LIKE ?
                OR a.Model LIKE ?
                OR a.Manufacturer LIKE ?
                OR c.CategoryName LIKE ?
                OR s.StatusName LIKE ?
                OR a.Notes LIKE ?
            ORDER BY a.AssetTag ASC
            """,
            (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%"
            )
        ).fetchall()
    else:
        asset_rows = connection.execute(
            base_query + " ORDER BY a.AssetTag ASC"
        ).fetchall()

    connection.close()
    return render_template("assets.html", assets=asset_rows, search=search)

@app.route("/users")
def users():
    connection = get_db_connection()

    user_rows = connection.execute(
        """
        SELECT
            UserID,
            FirstName,
            LastName,
            Email,
            Role,
            Department,
            Location
        FROM Users
        ORDER BY LastName ASC, FirstName ASC
        """
    ).fetchall()

    connection.close()
    return render_template("users.html", users=user_rows)


@app.route("/users/add", methods=["GET", "POST"])
def add_user():
    connection = get_db_connection()

    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        email = request.form["email"]
        role = request.form["role"]
        department = request.form["department"] or None
        location = request.form["location"] or None

        connection.execute(
            """
            INSERT INTO Users
            (
                FirstName,
                LastName,
                Email,
                Role,
                Department,
                Location
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                first_name,
                last_name,
                email,
                role,
                department,
                location
            )
        )

        connection.commit()
        connection.close()
        return redirect(url_for("users"))

    connection.close()
    return render_template("add_user.html")


@app.route("/users/edit/<int:user_id>", methods=["GET", "POST"])
def edit_user(user_id):
    connection = get_db_connection()

    user = connection.execute(
        """
        SELECT
            UserID,
            FirstName,
            LastName,
            Email,
            Role,
            Department,
            Location
        FROM Users
        WHERE UserID = ?
        """,
        (user_id,)
    ).fetchone()

    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        email = request.form["email"]
        role = request.form["role"]
        department = request.form["department"] or None
        location = request.form["location"] or None

        connection.execute(
            """
            UPDATE Users
            SET
                FirstName = ?,
                LastName = ?,
                Email = ?,
                Role = ?,
                Department = ?,
                Location = ?
            WHERE UserID = ?
            """,
            (
                first_name,
                last_name,
                email,
                role,
                department,
                location,
                user_id
            )
        )

        connection.commit()
        connection.close()
        return redirect(url_for("users"))

    connection.close()
    return render_template("edit_user.html", user=user)


@app.route("/assignments")
def assignments():
    connection = get_db_connection()

    assignment_rows = connection.execute(
        """
        SELECT
            aa.AssignmentID,
            aa.AssetID,
            aa.UserID,
            a.AssetTag,
            a.DeviceName,
            u.FirstName || ' ' || u.LastName AS FullName,
            aa.AssignedDate,
            aa.ReturnedDate,
            aa.ConditionOut,
            aa.ConditionIn,
            aa.AssignmentNotes
        FROM AssetAssignments aa
        JOIN Assets a ON aa.AssetID = a.AssetID
        JOIN Users u ON aa.UserID = u.UserID
        ORDER BY aa.AssignedDate DESC
        """
    ).fetchall()

    connection.close()
    return render_template("assignments.html", assignments=assignment_rows)


@app.route("/repairs")
def repairs():
    connection = get_db_connection()

    repair_rows = connection.execute(
        """
        SELECT
            rt.TicketID,
            rt.AssetID,
            a.AssetTag,
            a.DeviceName,
            rt.IssueDescription,
            rt.DateReported,
            rt.DateResolved,
            rt.TicketStatus,
            rt.ResolutionNotes
        FROM RepairTickets rt
        JOIN Assets a ON rt.AssetID = a.AssetID
        ORDER BY rt.DateReported DESC
        """
    ).fetchall()

    connection.close()
    return render_template("repairs.html", repairs=repair_rows)


@app.route("/repairs/add", methods=["GET", "POST"])
def add_repair():
    connection = get_db_connection()

    assets = connection.execute(
        """
        SELECT
            AssetID,
            AssetTag,
            DeviceName
        FROM Assets
        ORDER BY AssetTag ASC
        """
    ).fetchall()

    if request.method == "POST":
        asset_id = request.form["asset_id"]
        issue_description = request.form["issue_description"]
        date_reported = request.form["date_reported"]
        ticket_status = request.form["ticket_status"]
        date_resolved = request.form["date_resolved"] or None
        resolution_notes = request.form["resolution_notes"] or None

        connection.execute(
            """
            INSERT INTO RepairTickets
            (
                AssetID,
                IssueDescription,
                DateReported,
                DateResolved,
                TicketStatus,
                ResolutionNotes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                asset_id,
                issue_description,
                date_reported,
                date_resolved,
                ticket_status,
                resolution_notes
            )
        )

        if ticket_status in ["Open", "In Progress"]:
            repair_status = connection.execute(
                "SELECT StatusID FROM AssetStatus WHERE StatusName = 'In Repair'"
            ).fetchone()

            if repair_status:
                connection.execute(
                    """
                    UPDATE Assets
                    SET StatusID = ?
                    WHERE AssetID = ?
                    """,
                    (repair_status["StatusID"], asset_id)
                )

        elif ticket_status == "Closed":
            active_assignment = connection.execute(
                """
                SELECT 1
                FROM AssetAssignments
                WHERE AssetID = ?
                  AND ReturnedDate IS NULL
                LIMIT 1
                """,
                (asset_id,)
            ).fetchone()

            if active_assignment:
                assigned_status = connection.execute(
                    "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Assigned'"
                ).fetchone()

                if assigned_status:
                    connection.execute(
                        """
                        UPDATE Assets
                        SET StatusID = ?
                        WHERE AssetID = ?
                        """,
                        (assigned_status["StatusID"], asset_id)
                    )
            else:
                available_status = connection.execute(
                    "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Available'"
                ).fetchone()

                if available_status:
                    connection.execute(
                        """
                        UPDATE Assets
                        SET StatusID = ?
                        WHERE AssetID = ?
                        """,
                        (available_status["StatusID"], asset_id)
                    )

        connection.commit()
        connection.close()
        return redirect(url_for("repairs"))

    connection.close()
    return render_template("add_repair.html", assets=assets)


@app.route("/repairs/edit/<int:ticket_id>", methods=["GET", "POST"])
def edit_repair(ticket_id):
    connection = get_db_connection()

    assets = connection.execute(
        """
        SELECT
            AssetID,
            AssetTag,
            DeviceName
        FROM Assets
        ORDER BY AssetTag ASC
        """
    ).fetchall()

    repair = connection.execute(
        """
        SELECT
            TicketID,
            AssetID,
            IssueDescription,
            DateReported,
            DateResolved,
            TicketStatus,
            ResolutionNotes
        FROM RepairTickets
        WHERE TicketID = ?
        """,
        (ticket_id,)
    ).fetchone()

    if request.method == "POST":
        asset_id = request.form["asset_id"]
        issue_description = request.form["issue_description"]
        date_reported = request.form["date_reported"]
        ticket_status = request.form["ticket_status"]
        date_resolved = request.form["date_resolved"] or None
        resolution_notes = request.form["resolution_notes"] or None

        connection.execute(
            """
            UPDATE RepairTickets
            SET
                AssetID = ?,
                IssueDescription = ?,
                DateReported = ?,
                DateResolved = ?,
                TicketStatus = ?,
                ResolutionNotes = ?
            WHERE TicketID = ?
            """,
            (
                asset_id,
                issue_description,
                date_reported,
                date_resolved,
                ticket_status,
                resolution_notes,
                ticket_id
            )
        )

        if ticket_status in ["Open", "In Progress"]:
            repair_status = connection.execute(
                "SELECT StatusID FROM AssetStatus WHERE StatusName = 'In Repair'"
            ).fetchone()

            if repair_status:
                connection.execute(
                    """
                    UPDATE Assets
                    SET StatusID = ?
                    WHERE AssetID = ?
                    """,
                    (repair_status["StatusID"], asset_id)
                )

        elif ticket_status == "Closed":
            active_assignment = connection.execute(
                """
                SELECT 1
                FROM AssetAssignments
                WHERE AssetID = ?
                  AND ReturnedDate IS NULL
                LIMIT 1
                """,
                (asset_id,)
            ).fetchone()

            if active_assignment:
                assigned_status = connection.execute(
                    "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Assigned'"
                ).fetchone()

                if assigned_status:
                    connection.execute(
                        """
                        UPDATE Assets
                        SET StatusID = ?
                        WHERE AssetID = ?
                        """,
                        (assigned_status["StatusID"], asset_id)
                    )
            else:
                available_status = connection.execute(
                    "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Available'"
                ).fetchone()

                if available_status:
                    connection.execute(
                        """
                        UPDATE Assets
                        SET StatusID = ?
                        WHERE AssetID = ?
                        """,
                        (available_status["StatusID"], asset_id)
                    )

        connection.commit()
        connection.close()
        return redirect(url_for("repairs"))

    connection.close()
    return render_template("edit_repair.html", repair=repair, assets=assets)


@app.route("/assets/add", methods=["GET", "POST"])
def add_asset():
    connection = get_db_connection()

    categories = connection.execute(
        "SELECT CategoryID, CategoryName FROM AssetCategories ORDER BY CategoryName ASC"
    ).fetchall()

    statuses = connection.execute(
        "SELECT StatusID, StatusName FROM AssetStatus ORDER BY StatusName ASC"
    ).fetchall()

    if request.method == "POST":
        asset_tag = request.form["asset_tag"]
        serial_number = request.form["serial_number"]
        device_name = request.form["device_name"]
        model = request.form["model"]
        manufacturer = request.form["manufacturer"]
        purchase_date = request.form["purchase_date"] or None
        warranty_expiration = request.form["warranty_expiration"] or None
        category_id = request.form["category_id"]
        status_id = request.form["status_id"]
        notes = request.form["notes"] or None

        connection.execute(
            """
            INSERT INTO Assets
            (
                AssetTag,
                SerialNumber,
                DeviceName,
                Model,
                Manufacturer,
                PurchaseDate,
                WarrantyExpiration,
                CategoryID,
                StatusID,
                Notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                asset_tag,
                serial_number,
                device_name,
                model,
                manufacturer,
                purchase_date,
                warranty_expiration,
                category_id,
                status_id,
                notes
            )
        )

        connection.commit()
        connection.close()
        return redirect(url_for("assets"))

    connection.close()
    return render_template("add_asset.html", categories=categories, statuses=statuses)


@app.route("/assets/edit/<int:asset_id>", methods=["GET", "POST"])
def edit_asset(asset_id):
    connection = get_db_connection()

    categories = connection.execute(
        "SELECT CategoryID, CategoryName FROM AssetCategories ORDER BY CategoryName ASC"
    ).fetchall()

    statuses = connection.execute(
        "SELECT StatusID, StatusName FROM AssetStatus ORDER BY StatusName ASC"
    ).fetchall()

    asset = connection.execute(
        """
        SELECT
            AssetID,
            AssetTag,
            SerialNumber,
            DeviceName,
            Model,
            Manufacturer,
            PurchaseDate,
            WarrantyExpiration,
            CategoryID,
            StatusID,
            Notes
        FROM Assets
        WHERE AssetID = ?
        """,
        (asset_id,)
    ).fetchone()

    if request.method == "POST":
        asset_tag = request.form["asset_tag"]
        serial_number = request.form["serial_number"]
        device_name = request.form["device_name"]
        model = request.form["model"]
        manufacturer = request.form["manufacturer"]
        purchase_date = request.form["purchase_date"] or None
        warranty_expiration = request.form["warranty_expiration"] or None
        category_id = request.form["category_id"]
        status_id = request.form["status_id"]
        notes = request.form["notes"] or None

        connection.execute(
            """
            UPDATE Assets
            SET
                AssetTag = ?,
                SerialNumber = ?,
                DeviceName = ?,
                Model = ?,
                Manufacturer = ?,
                PurchaseDate = ?,
                WarrantyExpiration = ?,
                CategoryID = ?,
                StatusID = ?,
                Notes = ?
            WHERE AssetID = ?
            """,
            (
                asset_tag,
                serial_number,
                device_name,
                model,
                manufacturer,
                purchase_date,
                warranty_expiration,
                category_id,
                status_id,
                notes,
                asset_id
            )
        )

        connection.commit()
        connection.close()
        return redirect(url_for("assets"))

    connection.close()
    return render_template(
        "edit_asset.html",
        asset=asset,
        categories=categories,
        statuses=statuses
    )


@app.route("/assignments/add", methods=["GET", "POST"])
def add_assignment():
    connection = get_db_connection()

    available_assets = connection.execute(
        """
        SELECT
            a.AssetID,
            a.AssetTag,
            a.DeviceName
        FROM Assets a
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        WHERE s.StatusName = 'Available'
        ORDER BY a.AssetTag ASC
        """
    ).fetchall()

    users_list = connection.execute(
        """
        SELECT
            UserID,
            FirstName,
            LastName,
            Role
        FROM Users
        ORDER BY LastName ASC, FirstName ASC
        """
    ).fetchall()

    if request.method == "POST":
        asset_id = request.form["asset_id"]
        user_id = request.form["user_id"]
        assigned_date = request.form["assigned_date"]
        condition_out = request.form["condition_out"] or None
        assignment_notes = request.form["assignment_notes"] or None

        connection.execute(
            """
            INSERT INTO AssetAssignments
            (
                AssetID,
                UserID,
                AssignedDate,
                ReturnedDate,
                ConditionOut,
                ConditionIn,
                AssignmentNotes
            )
            VALUES (?, ?, ?, NULL, ?, NULL, ?)
            """,
            (
                asset_id,
                user_id,
                assigned_date,
                condition_out,
                assignment_notes
            )
        )

        assigned_status = connection.execute(
            "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Assigned'"
        ).fetchone()

        if assigned_status:
            connection.execute(
                """
                UPDATE Assets
                SET StatusID = ?
                WHERE AssetID = ?
                """,
                (assigned_status["StatusID"], asset_id)
            )

        connection.commit()
        connection.close()
        return redirect(url_for("assignments"))

    connection.close()
    return render_template(
        "add_assignment.html",
        assets=available_assets,
        users=users_list
    )


@app.route("/assignments/return/<int:assignment_id>", methods=["GET", "POST"])
def return_assignment(assignment_id):
    connection = get_db_connection()

    assignment = connection.execute(
        """
        SELECT
            aa.AssignmentID,
            aa.AssetID,
            aa.AssignedDate,
            aa.ConditionOut,
            aa.AssignmentNotes,
            a.AssetTag,
            a.DeviceName,
            u.FirstName || ' ' || u.LastName AS FullName
        FROM AssetAssignments aa
        JOIN Assets a ON aa.AssetID = a.AssetID
        JOIN Users u ON aa.UserID = u.UserID
        WHERE aa.AssignmentID = ?
        """,
        (assignment_id,)
    ).fetchone()

    if request.method == "POST":
        returned_date = request.form["returned_date"]
        condition_in = request.form["condition_in"] or None

        connection.execute(
            """
            UPDATE AssetAssignments
            SET
                ReturnedDate = ?,
                ConditionIn = ?
            WHERE AssignmentID = ?
            """,
            (
                returned_date,
                condition_in,
                assignment_id
            )
        )

        available_status = connection.execute(
            "SELECT StatusID FROM AssetStatus WHERE StatusName = 'Available'"
        ).fetchone()

        if available_status:
            connection.execute(
                """
                UPDATE Assets
                SET StatusID = ?
                WHERE AssetID = ?
                """,
                (available_status["StatusID"], assignment["AssetID"])
            )

        connection.commit()
        connection.close()
        return redirect(url_for("assignments"))

    connection.close()
    return render_template("return_assignment.html", assignment=assignment)

@app.route("/assets/<int:asset_id>")
def asset_detail(asset_id):
    connection = get_db_connection()

    asset = connection.execute(
        """
        SELECT
            a.AssetID,
            a.AssetTag,
            a.SerialNumber,
            a.DeviceName,
            a.Model,
            a.Manufacturer,
            a.PurchaseDate,
            a.WarrantyExpiration,
            a.Notes,
            c.CategoryName,
            s.StatusName,
            (
                SELECT u.FirstName || ' ' || u.LastName
                FROM AssetAssignments aa
                JOIN Users u ON aa.UserID = u.UserID
                WHERE aa.AssetID = a.AssetID
                  AND aa.ReturnedDate IS NULL
                ORDER BY aa.AssignedDate DESC
                LIMIT 1
            ) AS AssignedTo
        FROM Assets a
        JOIN AssetCategories c ON a.CategoryID = c.CategoryID
        JOIN AssetStatus s ON a.StatusID = s.StatusID
        WHERE a.AssetID = ?
        """,
        (asset_id,)
    ).fetchone()

    assignment_history = connection.execute(
        """
        SELECT
            aa.AssignmentID,
            u.FirstName || ' ' || u.LastName AS FullName,
            u.Role,
            aa.AssignedDate,
            aa.ReturnedDate,
            aa.ConditionOut,
            aa.ConditionIn,
            aa.AssignmentNotes
        FROM AssetAssignments aa
        JOIN Users u ON aa.UserID = u.UserID
        WHERE aa.AssetID = ?
        ORDER BY aa.AssignedDate DESC
        """,
        (asset_id,)
    ).fetchall()

    repair_history = connection.execute(
        """
        SELECT
            TicketID,
            IssueDescription,
            DateReported,
            DateResolved,
            TicketStatus,
            ResolutionNotes
        FROM RepairTickets
        WHERE AssetID = ?
        ORDER BY DateReported DESC
        """,
        (asset_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "asset_detail.html",
        asset=asset,
        assignment_history=assignment_history,
        repair_history=repair_history
    )

if __name__ == "__main__":
    app.run(debug=True)
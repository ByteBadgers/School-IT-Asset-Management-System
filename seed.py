import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "instance" / "asset_management.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def seed_database() -> None:
    DB_PATH.parent.mkdir(exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
        cursor.executescript(schema_file.read())

    categories = [
        ("Chromebook",),
        ("Laptop",),
        ("Tablet",),
        ("Projector",),
        ("Printer",),
        ("Accessory",)
    ]

    statuses = [
        ("Available",),
        ("Assigned",),
        ("In Repair",),
        ("Retired",),
        ("Lost",)
    ]

    cursor.executemany(
        "INSERT INTO AssetCategories (CategoryName) VALUES (?)",
        categories
    )

    cursor.executemany(
        "INSERT INTO AssetStatus (StatusName) VALUES (?)",
        statuses
    )

    users = [
        ("Katie", "Grant", "kgrant@school.edu", "IT Specialist", "Technology", "Main Campus"),
        ("Jordan", "Smith", "jsmith@school.edu", "Teacher", "Science", "Main Campus"),
        ("Maria", "Lopez", "mlopez@school.edu", "Teacher", "English", "North Campus"),
        ("David", "Nguyen", "dnguyen@school.edu", "Student", "Grade 10", "Main Campus"),
        ("Alicia", "Barnes", "abarnes@school.edu", "Assistant Principal", "Administration", "Main Campus")
    ]

    cursor.executemany(
        """
        INSERT INTO Users (FirstName, LastName, Email, Role, Department, Location)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        users
    )

    assets = [
        ("CB-1001", "SN-CB-87451", "Student Chromebook 1", "3100", "Dell", "2024-08-01", "2027-08-01", 1, 2, "Assigned to student"),
        ("CB-1002", "SN-CB-87452", "Student Chromebook 2", "3100", "Dell", "2024-08-01", "2027-08-01", 1, 1, "Ready for checkout"),
        ("LT-2001", "SN-LT-55231", "Staff Laptop 1", "Latitude 5420", "Dell", "2023-07-15", "2026-07-15", 2, 2, "Assigned to teacher"),
        ("LT-2002", "SN-LT-55232", "Staff Laptop 2", "EliteBook 840", "HP", "2023-07-20", "2026-07-20", 2, 3, "Charging issue reported"),
        ("PR-3001", "SN-PR-99210", "Library Projector", "PowerLite X49", "Epson", "2022-05-10", "2025-05-10", 4, 1, "Stored in library media room")
    ]

    cursor.executemany(
        """
        INSERT INTO Assets
        (AssetTag, SerialNumber, DeviceName, Model, Manufacturer, PurchaseDate, WarrantyExpiration, CategoryID, StatusID, Notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        assets
    )

    assignments = [
        (1, 4, "2026-02-01", None, "Good", None, "Issued to student for spring semester"),
        (3, 2, "2025-08-15", None, "Good", None, "Assigned to science teacher")
    ]

    cursor.executemany(
        """
        INSERT INTO AssetAssignments
        (AssetID, UserID, AssignedDate, ReturnedDate, ConditionOut, ConditionIn, AssignmentNotes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        assignments
    )

    repair_tickets = [
        (4, "Laptop only charges at an angle. Possible charging port issue.", "2026-03-01", None, "Open", "Awaiting diagnosis"),
        (1, "Keyboard key missing.", "2026-02-20", "2026-02-23", "Closed", "Replaced missing keycap")
    ]

    cursor.executemany(
        """
        INSERT INTO RepairTickets
        (AssetID, IssueDescription, DateReported, DateResolved, TicketStatus, ResolutionNotes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        repair_tickets
    )

    connection.commit()
    connection.close()
    print(f"Database created and seeded successfully at: {DB_PATH}")


if __name__ == "__main__":
    seed_database()
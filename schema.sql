DROP TABLE IF EXISTS RepairTickets;
DROP TABLE IF EXISTS AssetAssignments;
DROP TABLE IF EXISTS Assets;
DROP TABLE IF EXISTS Users;
DROP TABLE IF EXISTS AssetCategories;
DROP TABLE IF EXISTS AssetStatus;

CREATE TABLE AssetCategories (
    CategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
    CategoryName TEXT NOT NULL UNIQUE
);

CREATE TABLE AssetStatus (
    StatusID INTEGER PRIMARY KEY AUTOINCREMENT,
    StatusName TEXT NOT NULL UNIQUE
);

CREATE TABLE Users (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
    FirstName TEXT NOT NULL,
    LastName TEXT NOT NULL,
    Email TEXT NOT NULL UNIQUE,
    Role TEXT NOT NULL,
    Department TEXT,
    Location TEXT
);

CREATE TABLE Assets (
    AssetID INTEGER PRIMARY KEY AUTOINCREMENT,
    AssetTag TEXT NOT NULL UNIQUE,
    SerialNumber TEXT NOT NULL UNIQUE,
    DeviceName TEXT NOT NULL,
    Model TEXT NOT NULL,
    Manufacturer TEXT NOT NULL,
    PurchaseDate TEXT,
    WarrantyExpiration TEXT,
    CategoryID INTEGER NOT NULL,
    StatusID INTEGER NOT NULL,
    Notes TEXT,
    FOREIGN KEY (CategoryID) REFERENCES AssetCategories(CategoryID),
    FOREIGN KEY (StatusID) REFERENCES AssetStatus(StatusID)
);

CREATE TABLE AssetAssignments (
    AssignmentID INTEGER PRIMARY KEY AUTOINCREMENT,
    AssetID INTEGER NOT NULL,
    UserID INTEGER NOT NULL,
    AssignedDate TEXT NOT NULL,
    ReturnedDate TEXT,
    ConditionOut TEXT,
    ConditionIn TEXT,
    AssignmentNotes TEXT,
    FOREIGN KEY (AssetID) REFERENCES Assets(AssetID),
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
);

CREATE TABLE RepairTickets (
    TicketID INTEGER PRIMARY KEY AUTOINCREMENT,
    AssetID INTEGER NOT NULL,
    IssueDescription TEXT NOT NULL,
    DateReported TEXT NOT NULL,
    DateResolved TEXT,
    TicketStatus TEXT NOT NULL,
    ResolutionNotes TEXT,
    FOREIGN KEY (AssetID) REFERENCES Assets(AssetID)
);
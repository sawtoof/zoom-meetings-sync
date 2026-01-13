-- Create Registrants Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'MeetingRegistrants')
BEGIN
    CREATE TABLE MeetingRegistrants (
        Id INT IDENTITY(1,1) PRIMARY KEY,
        MeetingKey VARCHAR(50) NOT NULL,
        MeetingId BIGINT NOT NULL,
        MeetingDate DATE NOT NULL,
        MeetingScheduledTime DATETIME NOT NULL,
        RegistrantEmail NVARCHAR(255) NOT NULL,
        RegistrantName NVARCHAR(255) NOT NULL,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        INDEX IX_MeetingKey (MeetingKey),
        INDEX IX_MeetingId (MeetingId),
        INDEX IX_RegistrantEmail (RegistrantEmail)
    );
END
GO

-- Create Attendees Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'MeetingAttendees')
BEGIN
    CREATE TABLE MeetingAttendees (
        Id INT IDENTITY(1,1) PRIMARY KEY,
        MeetingKey VARCHAR(50) NOT NULL,
        MeetingId BIGINT NOT NULL,
        MeetingDate DATE NOT NULL,
        MeetingScheduledTime DATETIME NOT NULL,
        AttendeeEmail NVARCHAR(255) NOT NULL,
        AttendeeName NVARCHAR(255) NOT NULL,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        INDEX IX_MeetingKey (MeetingKey),
        INDEX IX_MeetingId (MeetingId),
        INDEX IX_AttendeeEmail (AttendeeEmail)
    );
END
GO

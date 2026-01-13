# Zoom Meetings Sync to SQL Server

Retrieve registrants and attendees for all meetings under a Zoom account and save them to a SQL Server reporting database.

## Features

- Retrieves all meetings from all users in a Zoom account
- Fetches meeting registrants and attendees (participants)
- Generates meeting keys in format: `OEM-YYYYMMDD-HHMM`
- Prevents duplicate entries in the database
- Supports both SQL Server authentication and Windows authentication

## Prerequisites

- Python 3.7 or higher
- SQL Server with ODBC Driver 17 installed
- Zoom Server-to-Server OAuth app credentials
- SQL Server database with appropriate permissions

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Zoom API Credentials

You need to create a Server-to-Server OAuth app in Zoom:

1. Go to [Zoom App Marketplace](https://marketplace.zoom.us/)
2. Click "Develop" → "Build App"
3. Choose "Server-to-Server OAuth"
4. Fill in the app information
5. Add required scopes:
   - `meeting:read:admin`
   - `meeting:read:list_past_participants:admin`
   - `user:read:admin`
6. Copy the Account ID, Client ID, and Client Secret

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# Zoom API Credentials
ZOOM_ACCOUNT_ID=your_account_id
ZOOM_CLIENT_ID=your_client_id
ZOOM_CLIENT_SECRET=your_client_secret

# SQL Server Configuration
SQL_SERVER=your_server_name
SQL_DATABASE=your_database_name
SQL_USERNAME=your_username
SQL_PASSWORD=your_password
SQL_TRUSTED_CONNECTION=False

# Meeting Key Prefix
MEETING_KEY_PREFIX=OEM
```

### 4. Create Database Tables

Run the `schema.sql` script on your SQL Server database:

```bash
sqlcmd -S your_server -d your_database -i schema.sql
```

Or execute it manually in SQL Server Management Studio.

## Database Schema

### MeetingRegistrants Table

| Column | Type | Description |
|--------|------|-------------|
| Id | INT | Primary key (auto-increment) |
| MeetingKey | VARCHAR(50) | Generated key (e.g., OEM-20260113-1400) |
| MeetingId | BIGINT | Zoom meeting ID |
| MeetingDate | DATE | Date of the meeting |
| MeetingScheduledTime | DATETIME | Scheduled start time of the meeting |
| RegistrantEmail | NVARCHAR(255) | Email of the registrant |
| RegistrantName | NVARCHAR(255) | Name of the registrant |
| CreatedAt | DATETIME | Record creation timestamp |
| UpdatedAt | DATETIME | Record update timestamp |

### MeetingAttendees Table

| Column | Type | Description |
|--------|------|-------------|
| Id | INT | Primary key (auto-increment) |
| MeetingKey | VARCHAR(50) | Generated key (e.g., OEM-20260113-1400) |
| MeetingId | BIGINT | Zoom meeting ID |
| MeetingDate | DATE | Date of the meeting |
| MeetingScheduledTime | DATETIME | Scheduled start time of the meeting |
| AttendeeEmail | NVARCHAR(255) | Email of the attendee |
| AttendeeName | NVARCHAR(255) | Name of the attendee |
| CreatedAt | DATETIME | Record creation timestamp |
| UpdatedAt | DATETIME | Record update timestamp |

## Usage

Run the sync script:

```bash
python main.py
```

The script will:
1. Connect to Zoom API and SQL Server
2. Retrieve all users in the Zoom account
3. For each user, get all scheduled and previous meetings
4. For each meeting, retrieve registrants and attendees
5. Insert new records into the database (skipping duplicates)
6. Display progress and summary

## Meeting Key Format

The meeting key is generated in the format: `PREFIX-YYYYMMDD-HHMM`

- **PREFIX**: Configurable via `MEETING_KEY_PREFIX` (default: OEM)
- **YYYYMMDD**: Meeting date (e.g., 20260113 for January 13, 2026)
- **HHMM**: Military time of scheduled start (e.g., 1400 for 2:00 PM)

Example: `OEM-20260113-1400`

## Notes

- The script prevents duplicate entries by checking existing MeetingId + Email combinations
- Registrant data is available for meetings with registration enabled
- Attendee data is only available for past meetings
- The script processes all users in the Zoom account
- Meeting times are based on the scheduled start time, not actual start time

## Troubleshooting

### ODBC Driver Error

If you get an ODBC driver error, install the driver:
- Windows: [Download ODBC Driver 17](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)
- Linux: Follow [Microsoft's installation guide](https://docs.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server)

### Zoom API Authentication Error

Ensure your Server-to-Server OAuth app has the required scopes and is activated.

### Database Connection Error

Verify your SQL Server credentials and ensure the server allows remote connections.

## Scheduling

To run this script automatically, you can:

- **Windows**: Use Task Scheduler
- **Linux/macOS**: Use cron

Example cron job (daily at 2 AM):
```
0 2 * * * cd /path/to/zoom-meetings-sync && /usr/bin/python3 main.py >> sync.log 2>&1
```

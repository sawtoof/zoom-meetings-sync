"""
SQL Server database connection and operations
"""
import pyodbc
from typing import List, Dict
from datetime import datetime


class DatabaseManager:
    """Manage SQL Server connections and data operations"""

    def __init__(self, server: str, database: str, username: str = None,
                 password: str = None, trusted_connection: bool = False):
        self.server = server
        self.database = database
        self.username = username
        self.password = password
        self.trusted_connection = trusted_connection
        self.connection = None

    def connect(self):
        """Establish database connection"""
        if self.trusted_connection:
            connection_string = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={self.server};"
                f"DATABASE={self.database};"
                f"Trusted_Connection=yes;"
            )
        else:
            connection_string = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={self.server};"
                f"DATABASE={self.database};"
                f"UID={self.username};"
                f"PWD={self.password};"
            )

        self.connection = pyodbc.connect(connection_string)
        return self.connection

    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()

    def upsert_registrants(self, registrants: List[Dict]):
        """Insert or update registrants in database"""
        if not registrants:
            return {"inserted": 0, "updated": 0}

        cursor = self.connection.cursor()

        # Use MERGE statement for efficient upsert
        merge_query = """
        MERGE INTO MeetingRegistrants AS target
        USING (SELECT ? AS MeetingKey, ? AS MeetingId, ? AS MeetingDate,
                      ? AS MeetingScheduledTime, ? AS RegistrantEmail, ? AS RegistrantName) AS source
        ON (target.MeetingId = source.MeetingId AND target.RegistrantEmail = source.RegistrantEmail)
        WHEN MATCHED THEN
            UPDATE SET
                MeetingKey = source.MeetingKey,
                MeetingDate = source.MeetingDate,
                MeetingScheduledTime = source.MeetingScheduledTime,
                RegistrantName = source.RegistrantName,
                UpdatedAt = GETDATE()
        WHEN NOT MATCHED THEN
            INSERT (MeetingKey, MeetingId, MeetingDate, MeetingScheduledTime, RegistrantEmail, RegistrantName)
            VALUES (source.MeetingKey, source.MeetingId, source.MeetingDate,
                    source.MeetingScheduledTime, source.RegistrantEmail, source.RegistrantName)
        OUTPUT $action;
        """

        inserted_count = 0
        updated_count = 0

        for registrant in registrants:
            cursor.execute(
                merge_query,
                registrant["meeting_key"],
                registrant["meeting_id"],
                registrant["meeting_date"],
                registrant["meeting_scheduled_time"],
                registrant["email"],
                registrant["name"]
            )

            # Get the action performed (INSERT or UPDATE)
            result = cursor.fetchone()
            if result:
                action = result[0]
                if action == "INSERT":
                    inserted_count += 1
                elif action == "UPDATE":
                    updated_count += 1

        self.connection.commit()
        cursor.close()
        return {"inserted": inserted_count, "updated": updated_count}

    def insert_registrants(self, registrants: List[Dict]):
        """Legacy method - calls upsert_registrants for backwards compatibility"""
        result = self.upsert_registrants(registrants)
        return result["inserted"]

    def upsert_attendees(self, attendees: List[Dict]):
        """Insert or update attendees in database"""
        if not attendees:
            return {"inserted": 0, "updated": 0}

        cursor = self.connection.cursor()

        # Use MERGE statement for efficient upsert
        merge_query = """
        MERGE INTO MeetingAttendees AS target
        USING (SELECT ? AS MeetingKey, ? AS MeetingId, ? AS MeetingDate,
                      ? AS MeetingScheduledTime, ? AS AttendeeEmail, ? AS AttendeeName) AS source
        ON (target.MeetingId = source.MeetingId AND target.AttendeeEmail = source.AttendeeEmail)
        WHEN MATCHED THEN
            UPDATE SET
                MeetingKey = source.MeetingKey,
                MeetingDate = source.MeetingDate,
                MeetingScheduledTime = source.MeetingScheduledTime,
                AttendeeName = source.AttendeeName,
                UpdatedAt = GETDATE()
        WHEN NOT MATCHED THEN
            INSERT (MeetingKey, MeetingId, MeetingDate, MeetingScheduledTime, AttendeeEmail, AttendeeName)
            VALUES (source.MeetingKey, source.MeetingId, source.MeetingDate,
                    source.MeetingScheduledTime, source.AttendeeEmail, source.AttendeeName)
        OUTPUT $action;
        """

        inserted_count = 0
        updated_count = 0

        for attendee in attendees:
            cursor.execute(
                merge_query,
                attendee["meeting_key"],
                attendee["meeting_id"],
                attendee["meeting_date"],
                attendee["meeting_scheduled_time"],
                attendee["email"],
                attendee["name"]
            )

            # Get the action performed (INSERT or UPDATE)
            result = cursor.fetchone()
            if result:
                action = result[0]
                if action == "INSERT":
                    inserted_count += 1
                elif action == "UPDATE":
                    updated_count += 1

        self.connection.commit()
        cursor.close()
        return {"inserted": inserted_count, "updated": updated_count}

    def insert_attendees(self, attendees: List[Dict]):
        """Legacy method - calls upsert_attendees for backwards compatibility"""
        result = self.upsert_attendees(attendees)
        return result["inserted"]

    def get_existing_meeting_ids(self) -> set:
        """Get set of meeting IDs that already have data"""
        cursor = self.connection.cursor()

        query = """
        SELECT DISTINCT MeetingId FROM MeetingRegistrants
        UNION
        SELECT DISTINCT MeetingId FROM MeetingAttendees
        """

        cursor.execute(query)
        meeting_ids = {row[0] for row in cursor.fetchall()}
        cursor.close()

        return meeting_ids

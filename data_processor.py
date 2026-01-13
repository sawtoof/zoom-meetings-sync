"""
Data processing and transformation logic
"""
from datetime import datetime
from typing import Dict, List


class DataProcessor:
    """Process and transform Zoom API data for database storage"""

    def __init__(self, meeting_key_prefix: str = "OEM"):
        self.meeting_key_prefix = meeting_key_prefix

    def generate_meeting_key(self, meeting_datetime: datetime) -> str:
        """
        Generate meeting key in format: PREFIX-YYYYMMDD-HHMM
        Example: OEM-20260113-1400
        """
        date_part = meeting_datetime.strftime("%Y%m%d")
        time_part = meeting_datetime.strftime("%H%M")
        return f"{self.meeting_key_prefix}-{date_part}-{time_part}"

    def parse_meeting_datetime(self, start_time_str: str) -> datetime:
        """
        Parse Zoom's ISO 8601 datetime string to datetime object
        Example: "2024-01-13T14:00:00Z"
        """
        # Remove timezone info for simplicity, or convert to local if needed
        if start_time_str.endswith('Z'):
            start_time_str = start_time_str[:-1]

        # Handle timezone offsets like +00:00
        if '+' in start_time_str or start_time_str.count('-') > 2:
            # Parse with timezone
            from datetime import timezone
            dt = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            return dt.replace(tzinfo=None)

        return datetime.fromisoformat(start_time_str)

    def process_registrants(self, meeting: Dict, registrants: List[Dict]) -> List[Dict]:
        """
        Transform Zoom registrants data for database insertion

        Args:
            meeting: Meeting object from Zoom API
            registrants: List of registrant objects from Zoom API

        Returns:
            List of dictionaries ready for database insertion
        """
        if not registrants:
            return []

        meeting_datetime = self.parse_meeting_datetime(meeting["start_time"])
        meeting_key = self.generate_meeting_key(meeting_datetime)
        meeting_date = meeting_datetime.date()

        processed = []

        for registrant in registrants:
            processed.append({
                "meeting_key": meeting_key,
                "meeting_id": meeting["id"],
                "meeting_date": meeting_date,
                "meeting_scheduled_time": meeting_datetime,
                "email": registrant.get("email", ""),
                "name": f"{registrant.get('first_name', '')} {registrant.get('last_name', '')}".strip()
            })

        return processed

    def process_attendees(self, meeting: Dict, participants: List[Dict]) -> List[Dict]:
        """
        Transform Zoom participants (attendees) data for database insertion

        Args:
            meeting: Meeting object from Zoom API
            participants: List of participant objects from Zoom API

        Returns:
            List of dictionaries ready for database insertion
        """
        if not participants:
            return []

        meeting_datetime = self.parse_meeting_datetime(meeting["start_time"])
        meeting_key = self.generate_meeting_key(meeting_datetime)
        meeting_date = meeting_datetime.date()

        processed = []

        for participant in participants:
            # Participants may have user_email or email field
            email = participant.get("user_email") or participant.get("email", "")

            processed.append({
                "meeting_key": meeting_key,
                "meeting_id": meeting["id"],
                "meeting_date": meeting_date,
                "meeting_scheduled_time": meeting_datetime,
                "email": email,
                "name": participant.get("name", "")
            })

        return processed

    def is_valid_meeting(self, meeting: Dict) -> bool:
        """
        Check if meeting has required fields for processing

        Args:
            meeting: Meeting object from Zoom API

        Returns:
            True if meeting is valid for processing
        """
        required_fields = ["id", "start_time"]
        return all(field in meeting for field in required_fields)

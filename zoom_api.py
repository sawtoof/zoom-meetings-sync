"""
Zoom API Client for retrieving meetings, registrants, and attendees
"""
import requests
import time
from datetime import datetime
from typing import List, Dict, Optional


class ZoomAPIClient:
    """Client for interacting with Zoom API using Server-to-Server OAuth"""

    def __init__(self, account_id: str, client_id: str, client_secret: str):
        self.account_id = account_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = "https://api.zoom.us/v2"
        self.access_token = None
        self.token_expiry = 0

    def _get_access_token(self) -> str:
        """Get or refresh OAuth access token"""
        # Check if token is still valid (with 5 minute buffer)
        if self.access_token and time.time() < self.token_expiry - 300:
            return self.access_token

        # Request new token
        url = "https://zoom.us/oauth/token"
        params = {
            "grant_type": "account_credentials",
            "account_id": self.account_id
        }

        response = requests.post(
            url,
            params=params,
            auth=(self.client_id, self.client_secret),
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        response.raise_for_status()

        data = response.json()
        self.access_token = data["access_token"]
        self.token_expiry = time.time() + data["expires_in"]

        return self.access_token

    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make authenticated request to Zoom API"""
        token = self._get_access_token()
        url = f"{self.base_url}{endpoint}"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()

        return response.json()

    def _paginate_request(self, endpoint: str, params: Optional[Dict] = None) -> List[Dict]:
        """Handle paginated API requests"""
        if params is None:
            params = {}

        params["page_size"] = 300  # Max page size
        all_items = []

        while True:
            data = self._make_request(endpoint, params)

            # Determine the key containing items
            if "meetings" in data:
                items = data["meetings"]
            elif "registrants" in data:
                items = data["registrants"]
            elif "participants" in data:
                items = data["participants"]
            else:
                items = []

            all_items.extend(items)

            # Check for next page
            next_page_token = data.get("next_page_token")
            if not next_page_token:
                break

            params["next_page_token"] = next_page_token

        return all_items

    def get_user_id(self) -> str:
        """Get the primary user ID for the account (usually 'me')"""
        # For account-level operations, we'll use 'me' or get first user
        try:
            data = self._make_request("/users", {"page_size": 1})
            if data.get("users"):
                return data["users"][0]["id"]
            return "me"
        except Exception:
            return "me"

    def get_all_meetings(self, user_id: str = "me", meeting_type: str = "scheduled") -> List[Dict]:
        """
        Get all meetings for a user
        meeting_type: scheduled, live, upcoming, previous_meetings
        """
        return self._paginate_request(f"/users/{user_id}/meetings", {"type": meeting_type})

    def get_meeting_registrants(self, meeting_id: int) -> List[Dict]:
        """Get all registrants for a meeting"""
        try:
            return self._paginate_request(f"/meetings/{meeting_id}/registrants")
        except requests.exceptions.HTTPError as e:
            # Meeting may not have registration enabled
            if e.response.status_code in [400, 404]:
                return []
            raise

    def get_meeting_participants(self, meeting_id: int) -> List[Dict]:
        """Get all participants (attendees) for a past meeting"""
        try:
            return self._paginate_request(f"/past_meetings/{meeting_id}/participants")
        except requests.exceptions.HTTPError as e:
            # Meeting may not have occurred yet or data not available
            if e.response.status_code in [400, 404]:
                return []
            raise

    def get_all_users(self) -> List[Dict]:
        """Get all users in the account"""
        return self._paginate_request("/users", {"status": "active", "page_size": 300})

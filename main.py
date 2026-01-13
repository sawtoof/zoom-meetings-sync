"""
Main script to sync Zoom meeting registrants and attendees to SQL Server
"""
import os
import sys
from dotenv import load_dotenv
from zoom_api import ZoomAPIClient
from database import DatabaseManager
from data_processor import DataProcessor


def load_config():
    """Load configuration from environment variables"""
    load_dotenv()

    config = {
        "zoom": {
            "account_id": os.getenv("ZOOM_ACCOUNT_ID"),
            "client_id": os.getenv("ZOOM_CLIENT_ID"),
            "client_secret": os.getenv("ZOOM_CLIENT_SECRET"),
        },
        "database": {
            "server": os.getenv("SQL_SERVER"),
            "database": os.getenv("SQL_DATABASE"),
            "username": os.getenv("SQL_USERNAME"),
            "password": os.getenv("SQL_PASSWORD"),
            "trusted_connection": os.getenv("SQL_TRUSTED_CONNECTION", "False").lower() == "true",
        },
        "meeting_key_prefix": os.getenv("MEETING_KEY_PREFIX", "OEM"),
    }

    # Validate required config
    if not all(config["zoom"].values()):
        raise ValueError("Missing Zoom API credentials in environment variables")

    if not config["database"]["server"] or not config["database"]["database"]:
        raise ValueError("Missing SQL Server configuration in environment variables")

    return config


def sync_meeting_data(meeting, zoom_client, db_manager, processor):
    """Sync registrants and attendees for a single meeting"""
    meeting_id = meeting["id"]
    meeting_topic = meeting.get("topic", "Untitled")

    print(f"\nProcessing meeting: {meeting_topic} (ID: {meeting_id})")

    stats = {"registrants": {"inserted": 0, "updated": 0}, "attendees": {"inserted": 0, "updated": 0}}

    # Get and process registrants
    registrants = zoom_client.get_meeting_registrants(meeting_id)
    if registrants:
        processed_registrants = processor.process_registrants(meeting, registrants)
        result = db_manager.upsert_registrants(processed_registrants)
        stats["registrants"] = result
        print(f"  - Registrants: {len(registrants)} retrieved, {result['inserted']} inserted, {result['updated']} updated")
    else:
        print(f"  - Registrants: 0 (registration may not be enabled)")

    # Get and process attendees (participants)
    participants = zoom_client.get_meeting_participants(meeting_id)
    if participants:
        processed_attendees = processor.process_attendees(meeting, participants)
        result = db_manager.upsert_attendees(processed_attendees)
        stats["attendees"] = result
        print(f"  - Attendees: {len(participants)} retrieved, {result['inserted']} inserted, {result['updated']} updated")
    else:
        print(f"  - Attendees: 0 (meeting may not have occurred yet)")

    return stats


def main():
    """Main execution function"""
    print("=== Zoom Meetings Sync ===\n")

    try:
        # Load configuration
        print("Loading configuration...")
        config = load_config()
        print("Configuration loaded successfully")

        # Initialize components
        print("\nInitializing Zoom API client...")
        zoom_client = ZoomAPIClient(
            account_id=config["zoom"]["account_id"],
            client_id=config["zoom"]["client_id"],
            client_secret=config["zoom"]["client_secret"]
        )

        processor = DataProcessor(meeting_key_prefix=config["meeting_key_prefix"])

        # Connect to database
        print("Connecting to SQL Server...")
        with DatabaseManager(
            server=config["database"]["server"],
            database=config["database"]["database"],
            username=config["database"]["username"],
            password=config["database"]["password"],
            trusted_connection=config["database"]["trusted_connection"]
        ) as db_manager:
            print("Database connected successfully")

            # Get all users in the account
            print("\nRetrieving users from Zoom account...")
            users = zoom_client.get_all_users()
            print(f"Found {len(users)} active users")

            total_meetings_processed = 0
            total_meetings_with_data = 0
            total_stats = {
                "registrants_inserted": 0,
                "registrants_updated": 0,
                "attendees_inserted": 0,
                "attendees_updated": 0
            }

            # Process meetings for each user
            for user in users:
                user_id = user["id"]
                user_email = user.get("email", "Unknown")
                print(f"\n--- Processing meetings for user: {user_email} ---")

                # Get scheduled and upcoming meetings
                print("  Retrieving scheduled meetings...")
                scheduled_meetings = zoom_client.get_all_meetings(user_id, "scheduled")
                print(f"  Found {len(scheduled_meetings)} scheduled meetings")

                # Get previous meetings (for attendee data)
                print("  Retrieving previous meetings...")
                previous_meetings = zoom_client.get_all_meetings(user_id, "previous_meetings")
                print(f"  Found {len(previous_meetings)} previous meetings")

                # Combine all meetings
                all_meetings = scheduled_meetings + previous_meetings

                # Process each meeting
                for meeting in all_meetings:
                    if not processor.is_valid_meeting(meeting):
                        print(f"  Skipping invalid meeting (missing required fields)")
                        continue

                    total_meetings_processed += 1

                    try:
                        stats = sync_meeting_data(meeting, zoom_client, db_manager, processor)
                        total_meetings_with_data += 1

                        # Accumulate statistics
                        total_stats["registrants_inserted"] += stats["registrants"]["inserted"]
                        total_stats["registrants_updated"] += stats["registrants"]["updated"]
                        total_stats["attendees_inserted"] += stats["attendees"]["inserted"]
                        total_stats["attendees_updated"] += stats["attendees"]["updated"]
                    except Exception as e:
                        print(f"  Error processing meeting {meeting['id']}: {str(e)}")
                        continue

            # Summary
            print("\n=== Sync Complete ===")
            print(f"Total meetings processed: {total_meetings_processed}")
            print(f"Meetings with data synced: {total_meetings_with_data}")
            print(f"\nRegistrants:")
            print(f"  - Inserted: {total_stats['registrants_inserted']}")
            print(f"  - Updated: {total_stats['registrants_updated']}")
            print(f"Attendees:")
            print(f"  - Inserted: {total_stats['attendees_inserted']}")
            print(f"  - Updated: {total_stats['attendees_updated']}")

    except ValueError as e:
        print(f"Configuration error: {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

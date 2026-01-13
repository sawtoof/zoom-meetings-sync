# Periodic Sync and Update Behavior

This document explains how the Zoom meeting sync handles periodic/scheduled runs and updates to existing data.

## Overview

The sync uses **UPSERT** logic (UPDATE or INSERT) to handle data intelligently when run multiple times. This ensures data stays current without creating duplicates.

## How Updates Work

### Unique Key Identification

Records are uniquely identified by the combination of:
- **MeetingId** + **Email Address**

When the sync runs, it checks if a record with this combination already exists in the database.

### UPSERT Behavior

For each registrant/attendee:

1. **If record does NOT exist** (MeetingId + Email combination is new):
   - **INSERT** a new record with all fields
   - Set `CreatedAt` to current timestamp

2. **If record ALREADY exists** (MeetingId + Email found):
   - **UPDATE** the existing record
   - Update: `MeetingKey`, `MeetingDate`, `MeetingScheduledTime`, `Name`
   - Update: `UpdatedAt` timestamp to current time
   - Keep: Original `CreatedAt` timestamp

### What Gets Updated

When an existing record is updated, these fields are refreshed:

| Field | Updated? | Reason |
|-------|----------|---------|
| MeetingKey | Yes | In case meeting time changes |
| MeetingId | No | Used as key, never changes |
| MeetingDate | Yes | In case meeting is rescheduled |
| MeetingScheduledTime | Yes | In case meeting is rescheduled |
| Email | No | Used as key, never changes |
| Name | Yes | User may have updated their name |
| CreatedAt | No | Preserves original registration/attendance time |
| UpdatedAt | Yes | Tracks when record was last synced |

## Use Cases

### Use Case 1: User Updates Their Name

**Scenario**: Sarah registers as "Sarah Smith", then changes her Zoom profile to "Dr. Sarah Smith"

**First Sync**:
```
INSERT: MeetingId=123, Email=sarah@example.com, Name="Sarah Smith"
```

**Second Sync** (after name change):
```
UPDATE: MeetingId=123, Email=sarah@example.com, Name="Dr. Sarah Smith"
Result: Name updated, UpdatedAt refreshed
```

### Use Case 2: Meeting Is Rescheduled

**Scenario**: Meeting originally scheduled for 2:00 PM is rescheduled to 3:00 PM

**First Sync**:
```
MeetingKey: OEM-20260113-1400
MeetingScheduledTime: 2026-01-13 14:00:00
```

**Second Sync** (after reschedule):
```
MeetingKey: OEM-20260113-1500
MeetingScheduledTime: 2026-01-13 15:00:00
Result: Key and time updated to reflect new schedule
```

### Use Case 3: New Registrant Joins

**Scenario**: Running sync daily, new person registers between syncs

**First Sync**: 5 registrants
**Second Sync**: 6 registrants (1 new)

**Result**:
- 5 existing records: UPDATED (names/times refreshed)
- 1 new record: INSERTED
- Summary: "5 updated, 1 inserted"

### Use Case 4: Meeting Has Occurred

**Scenario**: Scheduled meeting completes, attendee data now available

**First Sync** (before meeting):
```
Registrants: 10 retrieved, 10 inserted
Attendees: 0 (meeting hasn't occurred)
```

**Second Sync** (after meeting):
```
Registrants: 10 retrieved, 0 inserted, 10 updated
Attendees: 8 retrieved, 8 inserted (2 registrants didn't show up)
```

## Sync Statistics

Each sync run displays detailed statistics:

```
=== Sync Complete ===
Total meetings processed: 15
Meetings with data synced: 15

Registrants:
  - Inserted: 45 (new registrations since last sync)
  - Updated: 120 (existing records refreshed)

Attendees:
  - Inserted: 98 (new attendance records)
  - Updated: 50 (name/time updates)
```

## Running Periodic Syncs

### Recommended Frequency

- **Daily**: Good for most use cases, captures all new data
- **Hourly**: For time-sensitive reporting needs
- **After Each Meeting**: For real-time attendance tracking

### Windows Task Scheduler Example

```powershell
# Run daily at 2:00 AM
$action = New-ScheduledTaskAction -Execute "python" -Argument "d:\Work\zoom-meetings-sync\main.py" -WorkingDirectory "d:\Work\zoom-meetings-sync"
$trigger = New-ScheduledTaskTrigger -Daily -At 2:00AM
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "ZoomMeetingSync" -Description "Daily sync of Zoom meeting data"
```

### Linux Cron Example

```bash
# Add to crontab (crontab -e)
0 2 * * * cd /path/to/zoom-meetings-sync && python3 main.py >> /var/log/zoom-sync.log 2>&1
```

## Performance Considerations

### Optimization for Large Datasets

The current implementation processes records one by one. For better performance with large datasets:

1. **Batch Processing**: Process multiple records in a single MERGE statement
2. **Incremental Sync**: Only fetch meetings updated since last sync
3. **Parallel Processing**: Process multiple meetings concurrently

### Database Impact

- **MERGE** statements are efficient but lock rows during update
- Indexes on `MeetingId` and `Email` columns ensure fast lookups
- `UpdatedAt` timestamp allows tracking of stale data

## Data Integrity

### No Duplicates

The UPSERT logic prevents duplicate records. Even if sync runs multiple times, you'll never have:
- Multiple rows for the same person in the same meeting

### Historical Tracking

- `CreatedAt`: Shows when person first registered/attended
- `UpdatedAt`: Shows when record was last verified/refreshed
- Use `UpdatedAt` to identify stale records if sync fails

### Audit Queries

```sql
-- Find records not updated in last 7 days
SELECT * FROM MeetingRegistrants
WHERE UpdatedAt < DATEADD(day, -7, GETDATE());

-- Find new registrations today
SELECT * FROM MeetingRegistrants
WHERE CAST(CreatedAt AS DATE) = CAST(GETDATE() AS DATE);

-- Find records updated today (name changes, reschedules)
SELECT * FROM MeetingRegistrants
WHERE CAST(UpdatedAt AS DATE) = CAST(GETDATE() AS DATE)
  AND CAST(CreatedAt AS DATE) < CAST(GETDATE() AS DATE);
```

## Handling Deletions

### What Happens If Someone Cancels Registration?

**Current behavior**: Records are NOT deleted from the database

**Rationale**: Maintains historical record of who registered, even if they cancelled

**If you need to track cancellations**:
1. Add a `Status` column (Active, Cancelled)
2. Modify sync to mark missing records as Cancelled
3. Query only Active records for current registrants

### Implementation for Deletion Tracking

```sql
-- Add status column
ALTER TABLE MeetingRegistrants
ADD Status VARCHAR(20) DEFAULT 'Active';

ALTER TABLE MeetingAttendees
ADD Status VARCHAR(20) DEFAULT 'Active';
```

Then modify the sync logic to mark records not found in Zoom API as 'Cancelled'.

## Troubleshooting

### Issue: All Records Showing as Updated

**Cause**: Running sync multiple times processes all existing records

**Expected**: This is normal behavior - UPSERT refreshes all records

**Solution**: Check `CreatedAt` vs `UpdatedAt` to distinguish truly new records

### Issue: No Updates Detected

**Cause**: Data hasn't changed in Zoom

**Expected**: Sync will still UPDATE records (refresh timestamps)

**Solution**: Verify by checking `UpdatedAt` timestamps in database

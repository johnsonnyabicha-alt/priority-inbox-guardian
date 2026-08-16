from datetime import date, datetime
from zoneinfo import ZoneInfo

from memory.deadline_repository import (
    list_due_reminders,
    mark_reminder_sent,
)


def build_reminder_message(
    email_id,
    task_description,
    due_date,
    current_date,
):
    due = date.fromisoformat(due_date)
    days_remaining = (due - current_date).days

    if days_remaining < 0:
        timing = f"Overdue by {abs(days_remaining)} day(s)"
    elif days_remaining == 0:
        timing = "Due today"
    elif days_remaining == 1:
        timing = "Due tomorrow"
    else:
        timing = f"Due in {days_remaining} days"

    return (
        "Deadline reminder\n"
        f"Email ID: {email_id}\n"
        f"Task: {task_description}\n"
        f"Due date: {due_date}\n"
        f"Status: {timing}\n\n"
        "Available actions:\n"
        f"full {email_id}\n"
        f"draft {email_id}"
    )


def send_due_reminders(
    send_message,
    conversation_id,
    timezone_name="Africa/Nairobi",
):
    if not conversation_id:
        return 0

    current_date = datetime.now(
        ZoneInfo(timezone_name)
    ).date()

    reminders = list_due_reminders(
        current_date.isoformat()
    )

    sent_count = 0

    for (
        task_id,
        email_id,
        task_description,
        due_date,
        _,
    ) in reminders:
        reminder_text = build_reminder_message(
            email_id=email_id,
            task_description=task_description,
            due_date=due_date,
            current_date=current_date,
        )

        try:
            result = send_message(
                conversation_id,
                text=reminder_text,
            )

            provider_status = result.get(
                "status",
                "unknown",
            )

            print(
                f"Reminder {task_id} status:",
                provider_status,
            )

            if provider_status not in {
                "queued",
                "sent",
                "delivered",
            }:
                continue

            if mark_reminder_sent(task_id):
                sent_count += 1

        except Exception as error:
            print(
                f"Reminder {task_id} failed:",
                repr(error),
            )

    return sent_count

# Run the service wi
if __name__ == '__main__':
    build_reminder_message()
    send_due_reminders()
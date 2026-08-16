import os


from dotenv import load_dotenv
from caspian_sdk import CommClient

from agent.orchestrator import (
    get_telegram_conversation_id,
    initialize_application, 
    process_incoming_email,
    register_telegram_conversation,
    telegram_command,
)
import threading 
import time
from services.reminder_service import send_due_reminders


load_dotenv()
initialize_application()

print(
    "Caspian key loaded:",
    os.getenv("CASPIAN_API_KEY") is not None,
)

client = CommClient()

email = client.connect_email(username="priorityguardian")
print("Agent email:", email["address"])

client.connect_telegram(
    bot_token=os.getenv("TELEGRAM_BOT_TOKEN")
)

REMINDER_CHECK_SECONDS = int(
    os.getenv("REMINDER_CHECK_SECONDS", "300")
)


def reminder_worker():
    while True:
        try:
            conversation_id = (
                get_telegram_conversation_id()
            )

            if conversation_id:
                sent_count = send_due_reminders(
                    send_message=client.send_message,
                    conversation_id=conversation_id,
                    timezone_name=os.getenv(
                        "APP_TIMEZONE",
                        "Africa/Nairobi",
                    ),
                )

                if sent_count:
                    print(
                        f"Sent {sent_count} deadline reminder(s)."
                    )

        except Exception as error:
            print(
                "Reminder worker failed:",
                repr(error),
            )

        time.sleep(REMINDER_CHECK_SECONDS)

@client.on_message
def handle(message):
    """
    One shared handler for all Caspian channels.
    """

    # Email messages have a channel attribute
    if getattr(message, "channel",None) == "email":
        print("=== NEW EMAIL ===")
        print(message.sender)
        print(type(message.sender))

        sender = message.sender

        # Caspian supplies the sender as a dictionary.
        if isinstance(sender, dict):
            sender_name = sender.get("name", "Unknown")
            sender_email = sender.get("address", "")
        else:
            sender_name = str(sender)
            sender_email = str(sender)

        email_event = {
            "message_id": message.id,
            "sender_name": sender_name,
            "sender_email": sender_email,
            "subject": message.subject or "(No subject)",
            "body": message.text or "",
            "conversation_id":getattr(message, "conversation_id", None),
        }

        result = process_incoming_email(email_event)
        print("Processing result:", result)

        # Do not send another reply for a duplicate delivery.
        if result.get("reason") == "duplicate email":
            print("Duplicate ignored; no second reply sent.")
            return

        if result.get("stored"):
            print(
                "Email processed successfully:",
                result.get("summary")
            )
            if result.get("urgency") == "action":
                telegram_conversation_id = (get_telegram_conversation_id())
                if telegram_conversation_id:
                    alert_lines = [
                        "Action required",
                        f"Email ID: {result['email_id']}",
                        f"Subject: {result['subject']}",
                        f"Summary: {result['summary']}",
                        f"Tag: {result['tag']}"
                    ]
                    if result.get("due_date"):
                        alert_lines.append(
                            f"Due date: {result['due_date']}"
                        )
                    alert_lines.extend(
                        [
                            "",
                            "Available actions:",
                            f"full {result['email_id']}",
                            f"draft {result['email_id']}"
                        ]
                    )
                    alert_text = "\n".join(alert_lines)
                    try:
                        send_result = client.send_message(
                            telegram_conversation_id,
                            text=alert_text
                        )
                        print(
                            "Telegram alert sent: ",
                            send_result
                        )
                    except Exception as error:
                        print(
                            "Telegram alert failed: ",
                            repr(error)
                        )
                else:
                    print(
                        "Telegram alert skipped: "
                        "no conversation ID registered."
                    )
        else:
            print(
                "Email could not be processed.\n",
                result.get("reason", "unknown error")
            )
        return 
    
    # Telegram text commands
    if getattr(message, "channel", None) == "telegram":
        telegram_conversation_id = getattr(
            message, 
            "conversation_id",
            None
        )
        register_telegram_conversation(
            telegram_conversation_id
        )
        reply = telegram_command(message.text or "", reply_message=client.reply)
        message.reply(reply)
        return
    print(
        "Unsupported channel:",
        getattr(message, "channel", None)
    )


if __name__ == "__main__":
    print("Listening for email and Telegram messages...")
    reminder_thread = threading.Thread(
        target=reminder_worker,
        name="deadline-reminder-worker",
        daemon=True,
    )

    reminder_thread.start()
    client.listen()
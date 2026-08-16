import traceback
from memory.settings_repository import(
    initialize_database as initialize_settings_database,
    get_setting,
    save_setting
)
from memory.email_repository import (
    initialize_database,
    email_exists,
    save_email,
    get_email_summary,
    get_email
)
from memory.draft_repository import (
    initialize_database as initialize_draft_database,
    save_draft, 
    get_draft, 
    update_draft_status
)
from memory.deadline_repository import(
    initialize_database as initialize_deadline_database,
    save_deadline,
    list_upcoming_deadlines 
)
from services.featherless_service import(
    classify_email_with_llm, generate_reply_draft
)
from datetime import datetime, UTC ,timedelta
def initialize_application():
    initialize_database()
    initialize_deadline_database()
    initialize_draft_database()
    initialize_settings_database()
TELEGRAM_CONVERSATION_KEY="telegram_conversation_id"
def register_telegram_conversation(conversation_id):
    if not conversation_id:
        return False
    save_setting(
        TELEGRAM_CONVERSATION_KEY, 
        conversation_id
    )
    return True 
def get_telegram_conversation_id():
    return get_setting(TELEGRAM_CONVERSATION_KEY)
def calculate_remind_date(due_date_str):
    due_date = datetime.strptime(due_date_str, "%Y-%m-%d")
    remind_date = due_date - timedelta(days=3)
    return remind_date.strftime("%Y-%m-%d")
# stimulating workflow using Python logic
def process_incoming_email(email_event):
    message_id = email_event["message_id"]
    subject = email_event["subject"]
    body = email_event["body"]
    
    if email_exists(message_id):
        return {
            "reason": "duplicate email",
            "stored": False
        }
    classification = classify_email_with_llm(subject, body)
    now = datetime.now(UTC).isoformat()
    email_id = save_email(
        message_id=message_id,
        sender_name=email_event["sender_name"],
        sender_email=email_event["sender_email"],
        subject=subject,
        body=body,
        summary=classification["summary"],
        tag=classification["tag"],
        urgency=classification["urgency"],
        status=classification["status"],
        received_at=now,
        processed_at=now,
        conversation_id = email_event.get("conversation_id")
    )
    if (
        classification["urgency"] == "action" 
        and classification.get("task_description") 
        and classification.get("due_date")
    ):
        remind_at = calculate_remind_date(
        classification["due_date"]
        )
        save_deadline(
            email_id=email_id,
            task_description=classification["task_description"],
            due_date=classification["due_date"],
            remind_at=remind_at,
            current_tag="future_action",
            status="pending"
        )
    return {
        "stored": True,
        "email_id":email_id,
        "subject":subject,
        "summary": classification["summary"],
        "urgency": classification["urgency"],
        "tag": classification["tag"],
        "task_description":classification.get("task_description"),
        "due_date":classification.get("due_date")
    }
    
def telegram_command(command_text, reply_message=None):
    parts = command_text.split()
    # Handle empty inputs
    if not parts:
        return "Empty command"
    # First word in the command 
    command = parts[0].lower()
    # summary <email_id>
    if command == "summary":
        if len(parts) != 2:
            return "Usage: summary <email_id>"
        
        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number."
        email = get_email_summary(email_id)

        if not email:
            return "Email not found."
        
        subject, summary, tag, urgency = email 
        return (
            f"Subject: {subject}\n"
            f"Summary: {summary}\n"
            f"Tag: {tag}\n"
            f"Urgency: {urgency}"
        )
    # deadlines
    if command == "deadlines":
        deadlines = list_upcoming_deadlines()
        if not deadlines:
            return "No upcoming deadlines."
        
        return "\n".join(
            f"[{email_id}] {description} - {due_date}"
            for email_id, description, due_date, _ in deadlines
        )
    # full email
    if command == "full":
        if len(parts) != 2:
            return "Usage: full <email_id>"
        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number."
        
        email = get_email(email_id)
        
        if not email:
            return "Email not Found."
        
        sender_name=email["sender_name"]
        sender_email=email["sender_email"]
        subject = email["subject"]
        body = email["body"]
        return(
            f"From: {email["sender_name"]} <{email["sender_email"]}>\n"
            f"Subject: {email["subject"]}\n\n"
            f"Body:\n{email["body"]}"
            )
    if command == "draft":
        if len(parts) != 2:
            return "Usage: draft <email_id>"

        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number."

        email = get_email(email_id)

        if not email:
            return "Email not found."

        sender_name = email["sender_name"]
        sender_email = email["sender_email"]
        subject = email["subject"]
        body = email["body"]

        draft = generate_reply_draft(sender_name=sender_name, subject=subject, body=body)
        save_draft(email_id=email_id, draft_text=draft)
        return (
            f"To: {sender_name} <{sender_email}>\n"
            f"Subject: Re: {subject}\n\n"
            f"{draft}\n\n"
            "Draft status: pending"
        )
    if command == "refine":
        if len(parts) < 3:
            return "Usage: refine <email_id> <instructions>"
        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number."
        refinement_instructions = " ".join(parts[2:])
        email = get_email(email_id)
        if not email:
            return "Email not found."
        sender_name = email["sender_name"]
        sender_email = email["sender_email"]
        subject = email["subject"]
        body = email["body"]
        existing_draft = get_draft(email_id)
        if not existing_draft:
            return(
                "No draft exists for this email. "
                f"Create one first with: draft {email_id}"
            )
        if existing_draft["status"] == "sent":
            return "This draft has already been sent and cannot be refined."
        refined_draft = generate_reply_draft(
            sender_name=sender_name,
            subject=subject,
            body=body,
            refinement_instructions=refinement_instructions
        )
        save_draft(
            email_id=email_id,
            draft_text=refined_draft
        )
        return(
            f"To: {sender_name} <{sender_email}>\n"
            f"Subject: Re: {subject}\n\n"
            f"{refined_draft}\n\n"
            "Draft status: pending\n"
            f"Refinement applied: {refinement_instructions}"
        )
    if command == "approve":
        if len(parts)!= 2:
            return "Usage: approve <email_id>"
        try:
            email_id = int(parts[1])
        except:
            return "Email ID  must be a number."
        draft = get_draft(email_id)
        if not draft:
            return(
                "No draft exists for this email. "
                f"Create one first with: draft{email_id}"
            )
        if draft["status"] == "sent":
            return "This draft has already been sent."
        if draft["status"] == "approve":
            return "This draft is already approved."
        updated = update_draft_status(email_id, "approved")
        if not updated:
            return "The draft could not be approved. "
        return(
            f"Draft for email {email_id} approved.\n"
            "It has not been sent yet."
        )
    if command == "cancel":
        if len(parts)!=2:
            return "Usage:cancel <email_id>"
        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number. "
        draft=get_draft(email_id)
        
        if not draft:
            return "No draft exists for this email. "
        if draft["status"] == "sent":
            return "A sent draft cannot be cancelled."
        if draft["status"] == "cancelled":
            return "This draft is already cancelled."
        updated = update_draft_status(email_id, "cancelled")
        if not updated:
            return "The draft could not be cancelled."
        return f"Draft for email {email_id} cancelled."
    if command == "send":
        if len(parts) != 2:
            return "Usage: send <email_id>"

        try:
            email_id = int(parts[1])
        except ValueError:
            return "Email ID must be a number."

        draft_record = get_draft(email_id)

        if not draft_record:
            return (
                "No draft exists for this email. "
                f"Use draft {email_id} first."
            )

        draft_status = draft_record["status"]

        if draft_status == "pending":
            return (
                "This draft is still pending approval. "
                f"Use approve {email_id} first."
            )

        if draft_status == "cancelled":
            return "This draft is cancelled and cannot be sent."

        if draft_status == "sent":
            return "This draft has already been sent."

        if draft_status != "approved":
            return f"This draft cannot be sent because its status is {draft_status}."

        email_record = get_email(email_id)

        if not email_record:
            return "Original email not found."

        original_message_id= email_record["message_id"]

        if not original_message_id:
            return (
                "This email has no Caspian message ID, "
                "so the reply cannot be sent."
            )

        if reply_message is None:
            return "Email sending is not available."

        try:
            send_result = reply_message(
                original_message_id,
                text=draft_record["draft_text"],
            )

            print("Caspian send result:", send_result)

        except Exception as error:
            print("=== SEND FAILED ===")
            print("Error type:", type(error).__name__)
            print("Error details:", repr(error))
            traceback.print_exc()

            return (
                "This email could not be sent. "
                "The draft remains approved so you can try again."
            )

        updated = update_draft_status(email_id, "sent")

        if not updated:
            return (
                "The email was sent, but the stored draft status "
                "could not be updated."
            )
        provider_status = send_result.get(
            "status",
            "approved"
        )
        return (
            f"Approved draft for email {email_id} "
            f"submitted for delivery. \n"
            f"Caspian status: {provider_status} ")
    if command == "help":
        return(
            "Available commands:\n"
            "summary <email_id> - Show email summary\n"
            "full <email_id> - Show full email body\n"
            "draft <email_id> - Generate and save a reply draft\n"
            "refine <email_id> <instructions> - Revise a draft\n"
            "approve <email_id> - Approve a draft\n"
            "cancel <email_id> - Cancel a draft\n"
            "deadlines - List upcoming deadlines\n"
            "send <email_id> - Send an approved draft\n"
            "help - Show this message"
        )        
    return "Unknown command."
    

if __name__ == '__main__':
    # initializing database 
    initialize_database()
    initialize_deadline_database()
    # stimulating incoming email
    test_email = {
        "message_id": "msg_200",
        "sender_name": "University of Exeter",
        "sender_email": "news@exeter.ac.uk",
        "subject": "Welcome to the Computer Science Society",
        "body": "We are excited to have you join our society this term."
    }
    
    result = process_incoming_email(test_email)
    print("=== Workflow Result ===")
    print(result)
    # telegram command test
    print("\n=== Telegram Command Tests ===")
    print(telegram_command("summary 1"))
    print()
    print(telegram_command("deadlines"))
    print()
    print(telegram_command("full 1"))
    print()
    print(telegram_command("help"))
    # interactive console
    print("\n=== Interactive Telegram Console ===")
    print("Type a command (summary <id>, full <id>, deadlines, help, exit)")

    while True:
        try:
            command = input("> ")

            if command.lower() == "exit":
                print("Goodbye!")
                break
            print()
            print(telegram_command(command))
            print()
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
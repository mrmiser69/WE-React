import os
import time
import json
import requests
from html import escape

# =========================
# CONFIG
# =========================
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DEVELOPER_URL = "tg://user?id=5942810488"
CHANNEL_URL = "https://t.me/MMTelegramBotss"
REACTION_EMOJI = "❤️"
START_IMAGE = "https://i.postimg.cc/8z84LpJY/IMG-4556.png"
POLL_TIMEOUT = 25

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN env var မရှိဘူး")

BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

session = requests.Session()
offset = 0
BOT_USERNAME = ""

# =========================
# TELEGRAM API HELPER
# =========================
def api_request(method, data=None, use_get=False):
    url = f"{BASE_URL}/{method}"
    try:
        if use_get:
            response = session.get(url, params=data, timeout=POLL_TIMEOUT + 10)
        else:
            response = session.post(url, data=data, timeout=POLL_TIMEOUT + 10)

        result = response.json()
        if not result.get("ok"):
            print(f"[{method}] Error:", result.get("description"))

        return result

    except Exception as e:
        print(f"[{method}] Exception:", e)
        return {"ok": False, "description": str(e)}


def delete_webhook():
    # getUpdates မလုပ်ခင် webhook ဖျက်ထား
    api_request("deleteWebhook", {"drop_pending_updates": "false"})


def get_me():
    result = api_request("getMe")
    if not result.get("ok"):
        raise RuntimeError("Bot token မှားနေလား စစ်ပါ")
    return result["result"]


# =========================
# START MESSAGE
# =========================
def build_group_link(username):
    # Group add link
    return f"https://t.me/{username}?startgroup=add"


def build_channel_link(username):
    # Channel add link (official style requires admin parameter)
    return f"https://t.me/{username}?startchannel&admin=post_messages"


def get_full_name(user):
    first_name = user.get("first_name", "") or ""
    last_name = user.get("last_name", "") or ""
    full_name = f"{first_name} {last_name}".strip()
    return full_name if full_name else "Friend"


def build_start_text(user):
    user_id = user.get("id")
    full_name = escape(get_full_name(user))
    mention_name = f'<a href="tg://user?id={user_id}">{full_name}</a>'

    return (
        f"👋 မင်္ဂလာပါ {mention_name}\n\n"
        "သင့်ရဲ့ Telegram Group များနှင့် Channel များတွင် Auto Reaction ပေးသည့် Bot ဖြစ်ပါတယ်။\n\n"
        "<blockquote>"
        "📌 Group ထဲထည့်ရန် 👉 𝗔𝗗𝗗 𝗠𝗘 𝗧𝗢 𝗬𝗢𝗨𝗥 𝐆𝐑𝐎𝐔𝐏\n"
        "( Bot ကို Admin ပေးပါ )\n\n"
        "📌 Channel ထဲထည့်ရန် 👉 𝗔𝗗𝗗 𝗠𝗘 𝗧𝗢 𝗬𝗢𝗨𝗥 𝐂𝐇𝐀𝐍𝐍𝐄𝐋\n"
        "( Bot ကို Admin ပေးပါ )"
        "</blockquote>"
    )


def build_start_keyboard(username):
    return {
        "inline_keyboard": [
            [
                {
                    "text": "𝗔𝗗𝗗 𝗠𝗘 𝗧𝗢 𝗬𝗢𝗨𝗥 𝐆𝐑𝐎𝐔𝐏",
                    "url": build_group_link(username),
                }
            ],
            [
                {
                    "text": "𝗔𝗗𝗗 𝗠𝗘 𝗧𝗢 𝗬𝗢𝗨𝗥 𝐂𝐇𝐀𝐍𝐍𝐄𝐋",
                    "url": build_channel_link(username),
                }
            ],
            [
                {
                    "text": "👨‍💻 𝐃𝐞𝐯𝐞𝐥𝐨𝐩𝐞𝐫",
                    "url": DEVELOPER_URL,
                },
                {
                    "text": "📢 𝐂𝐡𝐚𝐧𝐧𝐞𝐥",
                    "url": CHANNEL_URL,
                },
            ],
        ]
    }


def send_start(chat_id, user):
    text = build_start_text(user)
    keyboard = build_start_keyboard(BOT_USERNAME)

    api_request(
        "sendPhoto",
        {
            "chat_id": chat_id,
            "photo": START_IMAGE,
            "caption": text,
            "parse_mode": "HTML",
            "reply_markup": json.dumps(keyboard, ensure_ascii=False),
        },
    )


# =========================
# REACTION
# =========================
def set_reaction(chat_id, message_id):
    reaction = [
        {
            "type": "emoji",
            "emoji": REACTION_EMOJI,
        }
    ]

    result = api_request(
        "setMessageReaction",
        {
            "chat_id": chat_id,
            "message_id": message_id,
            "reaction": json.dumps(reaction, ensure_ascii=False),
            "is_big": "true",
        },
    )

    print("setMessageReaction =>", result)


# =========================
# MESSAGE CHECK
# =========================
def get_message_text(message):
    return (message.get("text") or "").strip()


def is_start_command(text):
    if not text.startswith("/start"):
        return False

    command = text.split()[0]

    if command == "/start":
        return True

    if BOT_USERNAME and command.lower() == f"/start@{BOT_USERNAME.lower()}":
        return True

    return False


def is_service_message(message):
    service_keys = [
        "new_chat_members",
        "left_chat_member",
        "new_chat_title",
        "new_chat_photo",
        "delete_chat_photo",
        "group_chat_created",
        "supergroup_chat_created",
        "channel_chat_created",
        "message_auto_delete_timer_changed",
        "migrate_to_chat_id",
        "migrate_from_chat_id",
        "pinned_message",
        "invoice",
        "successful_payment",
        "forum_topic_created",
        "forum_topic_closed",
        "forum_topic_reopened",
        "video_chat_started",
        "video_chat_ended",
        "video_chat_participants_invited",
    ]

    for key in service_keys:
        if key in message:
            return True

    return False


def should_react_to_group_message(message):
    if not isinstance(message, dict):
        return False

    if "message_id" not in message:
        return False

    if is_service_message(message):
        return False

    sender = message.get("from", {})
    if sender.get("is_bot"):
        return False

    return True


def should_react_to_channel_post(message):
    if not isinstance(message, dict):
        return False

    if "message_id" not in message:
        return False

    if is_service_message(message):
        return False

    return True


# =========================
# UPDATE HANDLER
# =========================
def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    chat_type = chat.get("type", "")
    text = get_message_text(message)
    user = message.get("from", {})

    print("GROUP MESSAGE:", chat_type, chat_id, message.get("message_id"), text)

    # /start
    if is_start_command(text):
        send_start(chat_id, user)

    # Group / Supergroup reaction
    if chat_type in ("group", "supergroup"):
        if should_react_to_group_message(message):
            set_reaction(chat_id, message["message_id"])


def handle_channel_post(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")

    print(
        "CHANNEL POST:",
        chat_id,
        message.get("message_id"),
        message.get("text") or message.get("caption") or "[non-text]",
    )

    if should_react_to_channel_post(message):
        set_reaction(chat_id, message["message_id"])


def handle_update(update):
    if "message" in update:
        handle_message(update["message"])
    elif "channel_post" in update:
        handle_channel_post(update["channel_post"])


# =========================
# LONG POLLING
# =========================
def get_updates(current_offset):
    allowed_updates = ["message", "channel_post"]

    return api_request(
        "getUpdates",
        {
            "offset": current_offset,
            "timeout": POLL_TIMEOUT,
            "allowed_updates": json.dumps(allowed_updates),
        },
        use_get=True,
    )


def main():
    global BOT_USERNAME
    global offset

    delete_webhook()
    me = get_me()
    BOT_USERNAME = me.get("username", "")

    print("Bot started as:", BOT_USERNAME)

    while True:
        try:
            result = get_updates(offset)

            if not result.get("ok"):
                time.sleep(3)
                continue

            updates = result.get("result", [])
            for update in updates:
                offset = update["update_id"] + 1
                handle_update(update)

        except KeyboardInterrupt:
            print("Stopped by user.")
            break

        except Exception as e:
            print("Main loop error:", e)
            time.sleep(3)


if __name__ == "__main__":
    main()
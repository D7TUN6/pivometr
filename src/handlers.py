import random
from collections import defaultdict

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.ext import ContextTypes

from botcommon import FORCE_REPLY, stats_message

from . import db
from . import i18n

ADD_RATE_LIMIT = 10

BOT_USERNAME = ""
PENDING_ADDS: dict[tuple[int, int], None] = defaultdict(lambda: None)


def set_bot_username(name: str):
    global BOT_USERNAME
    BOT_USERNAME = name


def strip_bot_suffix(text: str, bot_username: str) -> tuple[str, bool]:
    trimmed = text.strip()
    if not trimmed.startswith("/"):
        return trimmed, True

    at_pos = trimmed.find("@")
    if at_pos != -1:
        after_at = trimmed[at_pos + 1:]
        space_pos = after_at.find(" ")
        if space_pos != -1:
            username = after_at[:space_pos]
            rest = after_at[space_pos:].strip()
        else:
            username = after_at
            rest = ""
        if username.lower() == bot_username.lower():
            cmd_part = trimmed[:at_pos]
            if rest:
                return f"{cmd_part} {rest}", True
            return cmd_part, True
        return trimmed, False

    return trimmed, True


def random_amount() -> float:
    int_part = random.randint(0, 20)
    frac_part = random.randint(0, 9)
    return int_part + frac_part / 10.0


def start_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[
            InlineKeyboardButton("english", callback_data="lang:en"),
            InlineKeyboardButton("русский", callback_data="lang:ru"),
        ]]
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if msg is None or msg.text is None:
        return

    db_conn = context.bot_data["db"]
    text = msg.text
    chat_id = msg.chat.id
    user = msg.from_user
    if user is None:
        return
    user_id = user.id
    username = user.username or ""

    await db.ensure_chat(db_conn, chat_id)

    clean_text, is_targeted = strip_bot_suffix(text, BOT_USERNAME)
    if not is_targeted:
        return

    lower = clean_text.lower()
    first_word = lower.split()[0] if lower.split() else ""

    if first_word == "/force":
        await msg.reply_text(FORCE_REPLY)
        return

    if first_word == "/stats":
        await msg.reply_text(stats_message("pivometr"))
        return

    pending_key = (chat_id, user_id)
    if pending_key in PENDING_ADDS:
        del PENDING_ADDS[pending_key]
        drink_name = clean_text.strip().lower()
        lang = await db.get_lang(db_conn, chat_id)
        if not drink_name:
            await msg.reply_text(i18n.t("add_custom_empty", lang))
            return
        count = await db.get_add_count_today(db_conn, chat_id, user_id)
        if count >= ADD_RATE_LIMIT:
            await msg.reply_text(
                i18n.t_fmt("add_rate_limit", lang, {
                    "{count}": str(count),
                    "{limit}": str(ADD_RATE_LIMIT),
                })
            )
            return
        added = await db.add_drink(db_conn, chat_id, drink_name)
        if added:
            await db.increment_add_count(db_conn, chat_id, user_id)
            await msg.reply_text(
                i18n.t_fmt("add_custom_success", lang, {"{drink}": drink_name})
            )
        else:
            await msg.reply_text(i18n.t("drink_already_exists", lang))
        return

    if lower in ("/start", "/help"):
        lang = await db.get_lang(db_conn, chat_id)
        if lower == "/start":
            await msg.reply_text(i18n.t("welcome", lang), reply_markup=start_keyboard())
        else:
            await msg.reply_text(i18n.t("help", lang))
        return

    if lower == "/drinks":
        lang = await db.get_lang(db_conn, chat_id)
        await msg.reply_text(await _handle_drinks(db_conn, chat_id, lang))
        return

    if lower == "/top":
        lang = await db.get_lang(db_conn, chat_id)
        await msg.reply_text(await _handle_top(db_conn, chat_id, lang))
        return

    if lower.startswith("/lang "):
        new_lang = lower[len("/lang "):].strip()
        lang = await db.get_lang(db_conn, chat_id)
        if new_lang in ("en", "ru"):
            await db.set_lang(db_conn, chat_id, new_lang)
            await msg.reply_text(i18n.t("lang_set", new_lang))
        else:
            await msg.reply_text(i18n.t("lang_invalid", "ru"))
        return

    if lower == "/add":
        lang = await db.get_lang(db_conn, chat_id)
        text_reply, kb = await _handle_add_menu(db_conn, chat_id, user_id, lang)
        await msg.reply_text(text_reply, reply_markup=kb)
        return

    if lower == "/delete":
        lang = await db.get_lang(db_conn, chat_id)
        reply = await _handle_delete_menu(context.bot, db_conn, chat_id, user_id, msg, lang)
        if reply.keyboard:
            await msg.reply_text(reply.text, reply_markup=reply.keyboard)
        else:
            await msg.reply_text(reply.text)
        return

    if lower.startswith("/delete "):
        drink_name = lower[len("/delete "):].strip()
        lang = await db.get_lang(db_conn, chat_id)
        reply = await _handle_delete_text(context.bot, db_conn, chat_id, user_id, drink_name, lang)
        if reply.keyboard:
            await msg.reply_text(reply.text, reply_markup=reply.keyboard)
        else:
            await msg.reply_text(reply.text)
        return

    if lower.startswith("/top "):
        drink_name = lower[len("/top "):].strip()
        lang = await db.get_lang(db_conn, chat_id)
        canonical = await db.resolve_drink(db_conn, chat_id, drink_name)
        await msg.reply_text(await _handle_top_drink(db_conn, chat_id, canonical, lang))
        return

    if lower.startswith("хочу выпить ") or lower.startswith("хочу бахнуть ") or lower.startswith("i want "):
        if lower.startswith("хочу выпить "):
            drink_name = lower[len("хочу выпить "):].strip()
        elif lower.startswith("хочу бахнуть "):
            drink_name = lower[len("хочу бахнуть "):].strip()
        else:
            drink_name = lower[len("i want "):].strip()
        lang = await db.get_lang(db_conn, chat_id)
        await msg.reply_text(
            await _handle_drink(db_conn, chat_id, user_id, username, drink_name, lang)
        )
        return


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query is None or query.data is None:
        return

    db_conn = context.bot_data["db"]
    data = query.data
    chat_id = query.message.chat.id if query.message else 0
    user_id = query.from_user.id

    if data.startswith("lang:"):
        lang = data[len("lang:"):]
        if lang in ("en", "ru"):
            await db.set_lang(db_conn, chat_id, lang)
            if query.message:
                await query.edit_message_text(i18n.t("lang_chosen", lang))
            await query.answer()
        return

    if data.startswith("add:"):
        payload = data[len("add:"):]
        lang = await db.get_lang(db_conn, chat_id)

        if payload == "custom":
            if query.message:
                await query.edit_message_text(i18n.t("add_custom_placeholder", lang))
            PENDING_ADDS[(chat_id, user_id)] = None
            await query.answer()
            return

        if payload == "back":
            if query.message:
                text_reply, kb = await _handle_add_menu(db_conn, chat_id, user_id, lang)
                await query.edit_message_text(text_reply, reply_markup=kb)
            await query.answer()
            return

        try:
            drink_id = int(payload)
        except ValueError:
            await query.answer("not found", show_alert=True)
            return

        drink_name = await db.get_drink_by_id(db_conn, drink_id)
        if drink_name is None:
            await query.answer("not found", show_alert=True)
            return

        count = await db.get_add_count_today(db_conn, chat_id, user_id)
        if count >= ADD_RATE_LIMIT:
            await query.answer(
                i18n.t_fmt("add_rate_limit", lang, {
                    "{count}": str(count),
                    "{limit}": str(ADD_RATE_LIMIT),
                }),
                show_alert=True,
            )
            return

        await db.increment_add_count(db_conn, chat_id, user_id)
        amount = random_amount()
        user = query.from_user
        uname = user.username if user else ""
        await db.log_drink(db_conn, chat_id, user_id, uname or "", drink_name, amount)
        amount_str = f"{amount:.1f}"
        msg_text = i18n.t_fmt("drank", lang, {
            "{username}": uname or "",
            "{amount}": amount_str,
            "{drink}": drink_name,
        })
        if query.message:
            await query.edit_message_text(msg_text)
        await query.answer(msg_text)
        return

    if data.startswith("del:"):
        payload = data[len("del:"):]
        lang = await db.get_lang(db_conn, chat_id)

        if payload == "back":
            if query.message:
                reply = await _handle_delete_menu(context.bot, db_conn, chat_id, user_id, query.message, lang)
                kb = reply.keyboard or InlineKeyboardMarkup([[]])
                await query.edit_message_text(reply.text, reply_markup=kb)
            await query.answer()
            return

        try:
            drink_id = int(payload)
        except ValueError:
            await query.answer("not found", show_alert=True)
            return

        name = await db.delete_drink_by_id(db_conn, chat_id, drink_id)
        if name:
            msg_text = i18n.t_fmt("delete_done", lang, {"{drink}": name})
            if query.message:
                await query.edit_message_text(msg_text)
            await query.answer(msg_text)
        else:
            await query.answer(i18n.t("delete_not_found", lang), show_alert=True)
        return


async def _handle_drink(
    db_conn, chat_id: int, user_id: int, username: str, drink_name: str, lang: str
) -> str:
    if not username:
        return i18n.t("no_username", lang)

    if not await db.drink_exists(db_conn, chat_id, drink_name):
        return i18n.t("unknown_drink", lang)

    canonical = await db.resolve_drink(db_conn, chat_id, drink_name)
    amount = random_amount()
    await db.log_drink(db_conn, chat_id, user_id, username, canonical, amount)
    amount_str = f"{amount:.1f}"
    return i18n.t_fmt("drank", lang, {
        "{username}": username,
        "{amount}": amount_str,
        "{drink}": canonical,
    })


async def _handle_drinks(db_conn, chat_id: int, lang: str) -> str:
    drinks = await db.get_drinks(db_conn, chat_id)
    if not drinks:
        return i18n.t("drinks_empty", lang)

    result = f"{i18n.t('drinks_title', lang)}\n"
    for _, name in drinks:
        result += f"- {name}\n"

    return result.strip()


async def _handle_add_menu(db_conn, chat_id: int, user_id: int, lang: str):
    count = await db.get_add_count_today(db_conn, chat_id, user_id)
    limit_text = i18n.t_fmt("add_rate_limit", lang, {
        "{count}": str(count),
        "{limit}": str(ADD_RATE_LIMIT),
    })

    drinks = await db.get_drinks(db_conn, chat_id)
    rows = []

    for i in range(0, len(drinks), 3):
        chunk = drinks[i:i + 3]
        row = [InlineKeyboardButton(name, callback_data=f"add:{did}") for did, name in chunk]
        rows.append(row)

    rows.append([
        InlineKeyboardButton(i18n.t("add_custom_placeholder", lang), callback_data="add:custom"),
    ])

    kb = InlineKeyboardMarkup(rows)
    text = f"{i18n.t('add_menu_title', lang)}\n\n{limit_text}"
    return text, kb


class _Reply:
    def __init__(self, text: str, keyboard=None):
        self.text = text
        self.keyboard = keyboard


async def _handle_delete_menu(bot, db_conn, chat_id: int, user_id: int, msg, lang: str) -> _Reply:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        is_admin = member.status in ("administrator", "creator")
    except Exception:
        is_admin = False

    if not is_admin:
        return _Reply(i18n.t("delete_forbidden", lang))

    drinks = await db.get_custom_drinks(db_conn, chat_id)
    if not drinks:
        return _Reply(i18n.t("delete_empty", lang))

    rows = []
    for i in range(0, len(drinks), 3):
        chunk = drinks[i:i + 3]
        row = [InlineKeyboardButton(name, callback_data=f"del:{did}") for did, name in chunk]
        rows.append(row)

    kb = InlineKeyboardMarkup(rows)
    return _Reply(i18n.t("delete_menu_title", lang), kb)


async def _handle_delete_text(bot, db_conn, chat_id: int, user_id: int, drink_name: str, lang: str) -> _Reply:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        is_admin = member.status in ("administrator", "creator")
    except Exception:
        is_admin = False

    if not is_admin:
        return _Reply(i18n.t("delete_forbidden", lang))

    name = await db.delete_drink_by_name(db_conn, chat_id, drink_name)
    if name:
        return _Reply(i18n.t_fmt("delete_done", lang, {"{drink}": name}))
    return _Reply(i18n.t("delete_not_found", lang))


async def _handle_top(db_conn, chat_id: int, lang: str) -> str:
    top = await db.get_top(db_conn, chat_id, 10)
    if not top:
        return i18n.t("top_empty", lang)

    result = f"{i18n.t('top_title', lang)}\n\n"
    for i, (username, total) in enumerate(top):
        total_str = f"{total:.1f}"
        result += i18n.t_fmt("top_entry", lang, {
            "{rank}": str(i + 1),
            "{username}": username,
            "{total}": total_str,
        })
        result += "\n"

    return result.strip()


async def _handle_top_drink(db_conn, chat_id: int, drink_name: str, lang: str) -> str:
    top = await db.get_top_by_drink(db_conn, chat_id, drink_name, 10)
    if not top:
        return i18n.t("top_empty", lang)

    result = f"{i18n.t_fmt('top_drink_title', lang, {'{drink}': drink_name})}\n\n"
    for i, (username, total) in enumerate(top):
        total_str = f"{total:.1f}"
        result += i18n.t_fmt("top_entry", lang, {
            "{rank}": str(i + 1),
            "{username}": username,
            "{total}": total_str,
        })
        result += "\n"

    return result.strip()

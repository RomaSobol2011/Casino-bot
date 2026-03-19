import random
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "..."

bot = telebot.TeleBot(BOT_TOKEN)

users = {}
jackpot = 0
SYMBOLS = ["💎", "🍒", "🔔", "⭐", "7️⃣"]
MIN_BET = 10


def get_balance(user_id):
    if user_id not in users:
        users[user_id] = 100
    return users[user_id]


def get_menu():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("10$", callback_data="play_10"),
        InlineKeyboardButton("20$", callback_data="play_20"),
        InlineKeyboardButton("50$", callback_data="play_50"),
        InlineKeyboardButton("100$", callback_data="play_100"),
    )
    kb.add(
        InlineKeyboardButton("Своя ставка", callback_data="custom_bet"),
        InlineKeyboardButton("Баланс", callback_data="balance"),
    )
    kb.add(
        InlineKeyboardButton("Правила", callback_data="help"),
    )
    return kb


def spin():
    return [random.choice(SYMBOLS) for _ in range(3)]


def calc_win(result, bet):
    if result == ["7️⃣", "7️⃣", "7️⃣"]:
        return bet * 10
    if len(set(result)) == 1:
        return bet * 4
    if len(set(result)) == 2:
        return bet * 1
    return 0


def play_game(user_id, bet):
    global jackpot

    balance = get_balance(user_id)

    if bet < MIN_BET:
        return None, f"Минимальная ставка {MIN_BET}$"

    if balance < bet:
        return None, "Не хватает денег"

    balance -= bet
    jackpot += bet // 5

    result = spin()
    win = calc_win(result, bet)

    if result == ["7️⃣", "7️⃣", "7️⃣"]:
        win += jackpot
        jackpot = 0

    balance += win
    users[user_id] = balance

    text = (
        f"🎰 <b>Slot</b>\n\n"
        f"Ставка: <b>{bet}$</b>\n"
        f"Результат: {result}\n"
        f"Выигрыш: <b>{win}$</b>\n"
        f"Баланс: <b>{balance}$</b>\n"
        f"Джекпот: <b>{jackpot}$</b>"
    )
    return text, None


@bot.message_handler(commands=["start"])
def start(message):
    user_id = message.from_user.id
    text = (
        f"🎰 <b>Slot</b>\n\n"
        f"Привет, {message.from_user.full_name}\n"
        f"Баланс: <b>{get_balance(user_id)}$</b>\n"
        f"Джекпот: <b>{jackpot}$</b>"
    )
    bot.send_message(
        message.chat.id,
        text,
        reply_markup=get_menu(),
        parse_mode="HTML"
    )


def process_custom_bet(message, user_id):
    if message.from_user.id != user_id:
        return

    text = message.text.strip()

    if text.lower() in ["отмена", "/cancel", "cancel"]:
        bot.send_message(message.chat.id, "Ставка отменена.", reply_markup=get_menu())
        return

    try:
        bet = int(text)
    except ValueError:
        msg = bot.send_message(
            message.chat.id,
            f"Введи число от {MIN_BET} и выше."
            f"Или напиши: отмена"
        )
        bot.register_next_step_handler(msg, process_custom_bet, user_id)
        return

    result_text, error = play_game(user_id, bet)

    if error:
        msg = bot.send_message(
            message.chat.id,
            f"{error}"
                 f"Попробуй ещё раз или напиши: отмена"
        )
        bot.register_next_step_handler(msg, process_custom_bet, user_id)
        return

    bot.send_message(
        message.chat.id,
        result_text,
        reply_markup=get_menu(),
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    user_id = call.from_user.id
    data = call.data

    if data == "balance":
        bot.edit_message_text(
            f"Баланс: <b>{get_balance(user_id)}$</b>"
            f"Джекпот: <b>{jackpot}$</b>",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=get_menu(),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)
        return

    if data == "help":
        bot.edit_message_text(
            "Правила:\n"
            "7️⃣7️⃣7️⃣ = x10 + джекпот\n"
            "Любая тройка = x4\n"
            "Любая пара = x1\n"
            f"Минимальная ставка = {MIN_BET}$",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=get_menu(),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)
        return

    if data == "custom_bet":
        msg = bot.send_message(
            call.message.chat.id,
            f"Введи свою ставку.\nМинимум: {MIN_BET}$\nДля отмены напиши: отмена"
        )
        bot.register_next_step_handler(msg, process_custom_bet, user_id)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("play_"):
        bet = int(data.split("_")[1])

        result_text, error = play_game(user_id, bet)

        if error:
            bot.answer_callback_query(call.id, error, show_alert=True)
            return

        bot.edit_message_text(
            result_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=get_menu(),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)
        return


bot.infinity_polling()

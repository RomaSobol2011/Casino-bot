import random
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "8644613369:AAHYozk7czmVhBFRp4w_VNXx3ln8hspDs5k"

bot = telebot.TeleBot(BOT_TOKEN)

users = {}
jackpot = 0
SYMBOLS = ["💎", "🍒", "🔔", "⭐", "7️⃣"]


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
        InlineKeyboardButton("Баланс", callback_data="balance"),
        InlineKeyboardButton("Правила", callback_data="help"),
    )
    return kb


def spin():
    return [random.choice(SYMBOLS) for _ in range(3)]


def calc_win(result, bet):
    if result == ["7️⃣", "7️⃣", "7️⃣"]:
        return bet * 10
    if len(set(result)) == 1:
        return bet * 5
    if len(set(result)) == 2:
        return bet * 2
    return 0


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


@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    global jackpot

    user_id = call.from_user.id
    data = call.data

    if data == "balance":
        bot.edit_message_text(
            f"Баланс: <b>{get_balance(user_id)}$</b>\n"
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
            "Любая тройка = x5\n"
            "Любая пара = x2",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=get_menu(),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("play_"):
        bet = int(data.split("_")[1])
        balance = get_balance(user_id)

        if balance < bet:
            bot.answer_callback_query(call.id, "Не хватает денег", show_alert=True)
            return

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
            f"Ставка: <b>{bet}$</b>\n"
            f"{' | '.join(result)}\n\n"
            f"Выигрыш: <b>{win}$</b>\n"
            f"Баланс: <b>{balance}$</b>\n"
            f"Джекпот: <b>{jackpot}$</b>"
        )

        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=get_menu(),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)


bot.infinity_polling()
import telebot
from datetime import datetime
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = "8080712535:AAFG_pTlxIDZ7ZzUCBisUNcla3yjTBTwyzU"
RESTAURANT_CHAT_ID = 535245856

bot = telebot.TeleBot(TOKEN)
user_data = {}

# БАЗА ЗАВЕДЕНИЙ
restaurants = [
    {
        "id": 1,
        "name": "Место, кальян-бар",
        "address": "Санкт-Петербург, Гороховая ул., 45Б",
        "phone": "+7 (812) 123-45-67",
        "map_link": "https://yandex.com/profile/39866099644"
    }
]

# -------------------------------------------------------------------
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_data[message.chat.id] = {}
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add('🎯 Забронировать стол', '📞 Контакты')
    bot.send_message(message.chat.id, "Выберите действие:", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == '🎯 Забронировать стол')
def choose_restaurant(message):
    markup = InlineKeyboardMarkup()
    for r in restaurants:
        markup.add(InlineKeyboardButton(text=r["name"], callback_data=f"rest_{r['id']}"))
    bot.send_message(message.chat.id, "Выберите заведение:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("rest_"))
def restaurant_chosen(call):
    rest_id = int(call.data.split("_")[1])
    rest = next((r for r in restaurants if r["id"] == rest_id), None)
    if not rest:
        bot.send_message(call.message.chat.id, "Ошибка, попробуйте снова.")
        return

    user_data[call.message.chat.id]["restaurant"] = rest
    bot.send_message(call.message.chat.id,
                     f"Вы выбрали: *{rest['name']}*\n{rest['address']}\n\nТеперь введите ваше имя:",
                     parse_mode="Markdown",
                     reply_markup=telebot.types.ReplyKeyboardRemove())
    bot.register_next_step_handler(call.message, process_name)

def process_name(message):
    chat_id = message.chat.id
    user_data[chat_id]['name'] = message.text

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    contact_btn = telebot.types.KeyboardButton('📱 Отправить номер', request_contact=True)
    markup.add(contact_btn)

    msg = bot.send_message(chat_id, "Теперь введите номер телефона или нажмите кнопку:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_phone)

def process_phone(message):
    chat_id = message.chat.id

    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text

    user_data[chat_id]['phone'] = phone

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    for i in range(1, 7):
        markup.add(str(i))
    markup.add('7+')

    msg = bot.send_message(chat_id, "На сколько человек бронируем?", reply_markup=markup)
    bot.register_next_step_handler(msg, process_people)

def process_people(message):
    chat_id = message.chat.id
    user_data[chat_id]['people'] = message.text

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add('Без комментария')

    msg = bot.send_message(chat_id, "Добавьте комментарий (например, 'у окна', 'детский стул'):", reply_markup=markup)
    bot.register_next_step_handler(msg, finalize_booking)

def finalize_booking(message):
    chat_id = message.chat.id
    comment = message.text if message.text != 'Без комментария' else 'Нет комментария'
    rest = user_data[chat_id].get("restaurant", {})

    # Сообщение клиенту
    booking_info = (
        f"✅ БРОНЬ ОТПРАВЛЕНА!\n\n"
        f"🏠 Заведение: {rest.get('name', 'Не указано')}\n"
        f"📌 Адрес: {rest.get('address', '')}\n"
        f"👤 Имя: {user_data[chat_id]['name']}\n"
        f"📞 Телефон: {user_data[chat_id]['phone']}\n"
        f"👥 Гостей: {user_data[chat_id]['people']}\n"
        f"💬 Комментарий: {comment}\n"
        f"🕐 Время заявки: {datetime.now().strftime('%H:%M %d.%m.%Y')}\n\n"
        f"Скоро с вами свяжутся!"
    )

    markup_menu = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup_menu.add('🎯 Забронировать стол', '📞 Контакты')
    bot.send_message(chat_id, booking_info, reply_markup=markup_menu)

    # Сообщение администратору с кнопками
    admin_info = (
        f"🆕 НОВАЯ ЗАЯВКА\n"
        f"🏠 Заведение: {rest.get('name', 'Не указано')}\n"
        f"📌 Адрес: {rest.get('address', '')}\n"
        f"👤 Имя: {user_data[chat_id]['name']}\n"
        f"📞 Телефон: {user_data[chat_id]['phone']}\n"
        f"👥 Гостей: {user_data[chat_id]['people']}\n"
        f"💬 Комментарий: {comment}\n"
        f"🆔 ID: {chat_id}\n"
        f"🕐 Время: {datetime.now().strftime('%H:%M %d.%m.%Y')}"
    )

    markup_admin = InlineKeyboardMarkup()
    markup_admin.add(InlineKeyboardButton("✅ Подтвердить бронь", callback_data=f"confirm_{chat_id}"))
    markup_admin.add(InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_{chat_id}"))

    bot.send_message(RESTAURANT_CHAT_ID, admin_info, reply_markup=markup_admin)

# Обработчик нажатия на кнопки подтверждения/отклонения
@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_") or call.data.startswith("reject_"))
def handle_confirmation(call):
    action, client_id = call.data.split("_")
    client_id = int(client_id)

    if action == "confirm":
        bot.send_message(client_id, "✅ Ваша бронь ПОДТВЕРЖДЕНА! Ждём вас.")
        bot.answer_callback_query(call.id, "Бронь подтверждена ✅")
    else:
        bot.send_message(client_id, "❌ Бронь ОТКЛОНЕНА. Приносим извинения.")
        bot.answer_callback_query(call.id, "Бронь отклонена ❌")
    
    # Убираем кнопки, чтобы нельзя было нажать дважды
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

@bot.message_handler(func=lambda message: message.text == '📞 Контакты')
def show_contacts(message):
    bot.send_message(message.chat.id,
                     "📞 Контакты ресторана:\n"
                     "Телефон: +7 (812) 770-09-55\n"
                     "Адрес: Санкт-Петербург, Гороховая ул., 45Б\n"
                     "Часы работы: круглосуточно")

if __name__ == "__main__":
    print("Бот запущен! Заявки будут приходить в ID:", RESTAURANT_CHAT_ID)
    bot.polling(none_stop=True)
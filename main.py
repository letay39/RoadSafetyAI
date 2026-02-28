import asyncio
import logging
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from ultralytics import YOLO
from pathlib import Path
from datetime import datetime

# ================= ЗАГРУЗКА ПЕРЕМЕННЫХ ОКРУЖЕНИЯ =================
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("❌ Токен не найден! Проверь файл .env")

# Путь к модели нейросети (YOLOv8x - самая точная)
MODEL_PATH = "yolov8x.pt"

# Папка для сохраненных фото
Downloads_DIR = Path("загрузки")
Downloads_DIR.mkdir(exist_ok=True)

# ================= СЛОВАРЬ ПЕРЕВОДА =================
CLASS_TRANSLATIONS = {
    'person': 'человек',
    'bicycle': 'велосипед',
    'car': 'автомобиль',
    'motorcycle': 'мотоцикл',
    'airplane': 'самолет',
    'bus': 'автобус',
    'train': 'поезд',
    'truck': 'грузовик',
    'boat': 'лодка',
    'traffic light': 'светофор',
    'fire hydrant': 'пожарный гидрант',
    'stop sign': 'дорожный знак',
    'parking meter': 'паркомат',
    'bench': 'скамейка',
    'bird': 'птица',
    'cat': 'кошка',
    'dog': 'собака',
    'horse': 'лошадь',
    'sheep': 'овца',
    'cow': 'корова',
    'elephant': 'слон',
    'bear': 'медведь',
    'zebra': 'зебра',
    'giraffe': 'жираф',
    'backpack': 'рюкзак',
    'umbrella': 'зонт',
    'handbag': 'сумка',
    'tie': 'галстук',
    'suitcase': 'чемодан',
    'frisbee': 'фрисби',
    'skis': 'лыжи',
    'snowboard': 'сноуборд',
    'sports ball': 'спортивный мяч',
    'kite': 'воздушный змей',
    'baseball bat': 'бейсбольная бита',
    'baseball glove': 'бейсбольная перчатка',
    'skateboard': 'скейтборд',
    'surfboard': 'серф',
    'tennis racket': 'теннисная ракетка',
    'bottle': 'бутылка',
    'wine glass': 'бокал',
    'cup': 'чашка',
    'fork': 'вилка',
    'knife': 'нож',
    'spoon': 'ложка',
    'bowl': 'миска',
    'banana': 'банан',
    'apple': 'яблоко',
    'sandwich': 'сэндвич',
    'orange': 'апельсин',
    'broccoli': 'брокколи',
    'carrot': 'морковь',
    'hot dog': 'хот-дог',
    'pizza': 'пицца',
    'donut': 'пончик',
    'cake': 'торт',
    'chair': 'стул',
    'couch': 'диван',
    'potted plant': 'растение в горшке',
    'bed': 'кровать',
    'dining table': 'обеденный стол',
    'toilet': 'туалет',
    'tv': 'телевизор',
    'laptop': 'ноутбук',
    'mouse': 'мышь',
    'remote': 'пульт',
    'keyboard': 'клавиатура',
    'cell phone': 'мобильный телефон',
    'microwave': 'микроволновка',
    'oven': 'духовка',
    'toaster': 'тостер',
    'sink': 'раковина',
    'refrigerator': 'холодильник',
    'book': 'книга',
    'clock': 'часы',
    'vase': 'ваза',
    'scissors': 'ножницы',
    'teddy bear': 'плюшевый мишка',
    'hair drier': 'фен',
    'toothbrush': 'зубная щетка',
}

# Дорожные классы
ROAD_CLASSES = ['car', 'bus', 'truck', 'motorcycle', 'bicycle',
                'traffic light', 'stop sign', 'person']

# ================= ГЛОБАЛЬНАЯ СТАТИСТИКА =================
STATS = {
    'total_photos': 0,
    'total_objects': 0,
    'dangerous_situations': 0,
    'last_analysis': None
}


# ================= КЛАВИАТУРЫ =================

# Главное меню (кнопки внизу)
def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📊 Статистика"),
                KeyboardButton(text="ℹ️ О проекте")
            ],
            [
                KeyboardButton(text="📸 Как использовать"),
                KeyboardButton(text="🚗 Примеры анализа")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard


# Inline кнопки (под сообщением)
def get_inline_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="stats"),
                InlineKeyboardButton(text="ℹ️ О проекте", callback_data="about")
            ],
            [
                InlineKeyboardButton(text="📸 Как использовать", callback_data="help"),
                InlineKeyboardButton(text="🔧 Команды", callback_data="commands")
            ]
        ]
    )
    return keyboard


# ================= ЛОГГЕР =================
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ================= ИНИЦИАЛИЗАЦИЯ =================
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Загрузка модели ИИ
logging.info(f"🧠 Загрузка нейросети {MODEL_PATH}... (первый раз может занять время)")
try:
    model = YOLO(MODEL_PATH)
    logging.info("✅ Нейросеть готова к работе!")
except Exception as e:
    logging.error(f"❌ Ошибка загрузки модели: {e}")
    model = None


# ================= ОБРАБОТЧИКИ =================

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Команда /start"""
    await message.answer(
        "👋 <b>Привет! Я Дорожный Инспектор ИИ .</b>\n\n"
        "🚗 Я использую искусственный интеллект для анализа дорожной безопасности.\n"
        "📸 <b>Отправь мне фото</b> дороги, перекрёстка или парковки,\n"
        "и я обнаружу транспорт, пешеходов и дорожные объекты.\n\n"
        "🎯 <b>Что я распознаю:</b>\n"
        "• Автомобили, автобусы, грузовики\n"
        "• Мотоциклы, велосипеды\n"
        "• Светофоры и дорожные знаки\n"
        "• Пешеходов и людей\n\n"
        "👇 <b>Выберите действие:</b>",
        parse_mode="HTML",
        reply_markup=get_inline_keyboard()
    )


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Команда /help"""
    await message.answer(
        "📖 <b>Как использовать бота:</b>\n\n"
        "1️⃣ <b>Отправьте фото</b> — просто перетащите или выберите фото\n"
        "2️⃣ <b>Подождите</b> — я проанализирую его нейросетью\n"
        "3️⃣ <b>Получите результат</b> — список объектов и рекомендации\n\n"
        "📸 <b>Советы для лучшего результата:</b>\n"
        "• Фото должно быть чётким\n"
        "• Хорошее освещение (днём лучше)\n"
        "• Несколько объектов на фото\n\n"
        "🎯 <b>Что отправлять:</b>\n"
        "• Дороги и перекрёстки\n"
        "• Парковки\n"
        "• Улицы с людьми\n"
        "• Транспортные развязки",
        parse_mode="HTML"
    )


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Команда /stats - Статистика"""
    await message.answer(
        "📊 <b>Статистика работы бота</b>\n\n"
        f"📸 Проанализировано фото: <b>{STATS['total_photos']}</b>\n"
        f"🎯 Обнаружено объектов: <b>{STATS['total_objects']}</b>\n"
        f"⚠️ Опасных ситуаций: <b>{STATS['dangerous_situations']}</b>\n"
        f"🕐 Последний анализ: <b>{STATS['last_analysis'] or 'Не было'}</b>\n\n"
        "📈 <i>Статистика обновляется в реальном времени.</i>",
        parse_mode="HTML"
    )


@dp.message(Command("about"))
async def cmd_about(message: types.Message):
    """Команда /about"""
    await message.answer(
        "🤖 <b>О проекте БезДорога ИИ</b>\n\n"
        "Система мониторинга дорожной безопасности на базе компьютерного зрения.\n\n"
        "🔧 <b>Технологии:</b>\n"
        "• YOLOv8x — нейросеть для обнаружения объектов\n"
        "• Python + Aiogram — Telegram бот\n"
        "• Ultralytics — фреймворк для ИИ\n\n"
        "🎯 <b>Применение:</b>\n"
        "• Мониторинг опасных перекрёстков\n"
        "• Контроль людных зон\n"
        "• Анализ парковок\n"
        "• Учёт транспорта\n\n"
        "🏆 <i>Проект для конкурса по безопасности дорожного движения.</i>",
        parse_mode="HTML"
    )


# Обработка нажатий на inline кнопки
@dp.callback_query(lambda c: c.data)
async def process_callback_query(callback_query: types.CallbackQuery):
    """Обработка inline кнопок"""
    if callback_query.data == "stats":
        await cmd_stats(callback_query.message)
    elif callback_query.data == "about":
        await cmd_about(callback_query.message)
    elif callback_query.data == "help":
        await cmd_help(callback_query.message)
    elif callback_query.data == "commands":
        await callback_query.message.answer(
            "📋 <b>Доступные команды:</b>\n\n"
            "/start - Запустить бота\n"
            "/help - Как использовать\n"
            "/stats - Статистика\n"
            "/about - О проекте\n\n"
            "📸 <i>Или просто отправьте фото!</i>",
            parse_mode="HTML"
        )

    await callback_query.answer()


# Обработка текстовых кнопок
@dp.message(F.text == "📊 Статистика")
async def button_stats(message: types.Message):
    await cmd_stats(message)


@dp.message(F.text == "ℹ️ О проекте")
async def button_about(message: types.Message):
    await cmd_about(message)


@dp.message(F.text == "📸 Как использовать")
async def button_help(message: types.Message):
    await cmd_help(message)


@dp.message(F.text == "🚗 Примеры анализа")
async def button_examples(message: types.Message):
    await message.answer(
        "📸 <b>Примеры анализа:</b>\n\n"
        "1️⃣ <b>Дорога с машинами:</b>\n"
        "   → Распознает: автомобили, грузовики\n"
        "   → Если >8 машин: ⚠️ ЗАТОР\n\n"
        "2️⃣ <b>Пешеходная зона:</b>\n"
        "   → Распознает: людей, велосипеды\n"
        "   → Если ≥5 людей: ⚠️ ЛЮДНАЯ ЗОНА\n\n"
        "3️⃣ <b>Парковка:</b>\n"
        "   → Распознает: все автомобили\n"
        "   → Если ≥10 машин: 🅿️ ПАРКОВКА ЗАПОЛНЕНА\n\n"
        "4️⃣ <b>Перекрёсток:</b>\n"
        "   → Распознает: машины + люди\n"
        "   → Если и те и другие: 🚨 ОПАСНАЯ СИТУАЦИЯ\n\n"
        "🎯 <b>Отправьте фото и проверьте!</b>",
        parse_mode="HTML"
    )


@dp.message(F.photo)
async def handle_photo(message: types.Message):
    """Обработка фотографий"""
    if model is None:
        await message.answer("❌ Ошибка: Нейросеть не загружена.")
        return

    # 1. Скачиваем фото
    photo = message.photo[-1]
    file_id = photo.file_id
    file = await bot.get_file(file_id)
    file_path = file.file_path

    local_path = Downloads_DIR / f"{message.message_id}.jpg"
    await bot.download_file(file_path, local_path)

    # 2. Статус "Думаю"
    wait_msg = await message.answer("🔍 <b>Анализирую изображение нейросетью...</b>", parse_mode="HTML")

    try:
        # 3. ЗАПУСК НЕЙРОСЕТИ
        results = model(local_path)
        result = results[0]
        boxes = result.boxes

        detections = []
        road_objects = []
        people_count = 0
        cars_count = 0
        other_objects = []

        # 4. Разбор результатов
        for box in boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            class_name_en = model.names[cls]

            class_name_ru = CLASS_TRANSLATIONS.get(class_name_en, class_name_en)

            if conf > 0.4:
                obj_info = f"🔹 {class_name_ru} ({conf:.2f})"
                detections.append(obj_info)

                # Считаем людей и машины
                if class_name_en == 'person':
                    people_count += 1
                    road_objects.append(obj_info)
                elif class_name_en in ['car', 'bus', 'truck', 'motorcycle']:
                    cars_count += 1
                    road_objects.append(obj_info)
                elif class_name_en in ROAD_CLASSES:
                    road_objects.append(obj_info)
                else:
                    other_objects.append(obj_info)

                logging.info(f"Detected: {class_name_en} (confidence: {conf:.2f})")

        # 5. Обновляем статистику
        STATS['total_photos'] += 1
        STATS['total_objects'] += len(detections)
        STATS['last_analysis'] = datetime.now().strftime("%d.%m.%Y %H:%M")

        # 6. Формируем ответ
        text = ""
        warnings = []
        recommendations = []

        if road_objects:
            text += "🚗 <b>Дорожные объекты:</b>\n" + "\n".join(road_objects) + "\n\n"

        if other_objects:
            text += "📦 <b>Другие объекты:</b>\n" + "\n".join(other_objects) + "\n\n"

        # 7. УМНЫЕ ПРЕДУПРЕЖДЕНИЯ И РЕКОМЕНДАЦИИ

        # Людная зона
        if people_count >= 5:
            warnings.append("⚠️ <b>ЛЮДНАЯ ЗОНА!</b>\nСледует уменьшить скорость и быть внимательнее!")
            STATS['dangerous_situations'] += 1
            recommendations.append("💡 Рекомендуется установить дополнительные пешеходные переходы")

        # Пробка
        if cars_count >= 8:
            warnings.append("🚦 <b>ЗАТОР!</b>\nВысокая загруженность дороги!")
            recommendations.append("💡 Рекомендуется альтернативный маршрут")

        # Опасная ситуация (люди + машины рядом)
        if people_count >= 3 and cars_count >= 3:
            warnings.append("🚨 <b>ОПАСНАЯ СИТУАЦИЯ!</b>\nЛюди и транспорт в непосредственной близости!")
            STATS['dangerous_situations'] += 1
            recommendations.append("💡 Требуется регулирование движения")

        # Парковка заполнена
        if cars_count >= 10:
            warnings.append("🅿️ <b>ПАРКОВКА ЗАПОЛНЕНА!</b>\nСвободных мест мало!")
            recommendations.append("💡 Рекомендуется расширить парковочную зону")

        # Мало объектов
        if len(detections) == 0:
            text = "✅ <b>Объекты не обнаружены.</b>\nПопробуйте отправить другое фото."

        # Добавляем предупреждения
        if warnings:
            text += "\n" + "\n\n".join(warnings) + "\n"

        # Добавляем рекомендации
        if recommendations:
            text += "\n\n💡 <b>Рекомендации:</b>\n" + "\n".join(recommendations)

        # Итоговая статистика
        if detections:
            text += f"\n\n✅ <b>Всего обнаружено: {len(detections)} объектов</b>"
            text += f"\n👥 Людей: {people_count} | 🚗 Машин: {cars_count}"

        await message.answer(text, parse_mode="HTML", reply_markup=get_inline_keyboard())

    except Exception as e:
        logging.error(f"Ошибка анализа: {e}")
        await message.answer("❌ Произошла ошибка при анализе фото.")

    finally:
        await wait_msg.delete()


@dp.message()
async def echo_all(message: types.Message):
    """Ответ на текст"""
    await message.answer(
        "🤖 <b>Я понимаю команды и фото!</b>\n\n"
        "👇 <b>Выберите действие:</b>",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


# ================= ЗАПУСК =================
async def main():
    logging.info("🚀 Запуск бота БезДорога ИИ...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("🛑 Бот остановлен пользователем")
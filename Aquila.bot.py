import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import Command
from aiogram import Router, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
import requests

logging.basicConfig(level=logging.INFO)

API_TOKEN = "8510614530:AAFHMdmvxQcy2o3glgyhX3ChsK8zFcz1cLE"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

main_router = Router()
dp.include_router(main_router)

# Хранилище для сообщений пользователей
user_messages = {}


def create_page_navigation_buttons(current_page, total_pages):
    kb = InlineKeyboardBuilder()

    if current_page > 1:
        kb.button(text='⬅️ Назад', callback_data=f'page_{current_page - 1}')

    kb.button(text=f'{current_page}/{total_pages}', callback_data='current_page')

    if current_page < total_pages:
        kb.button(text='➡️ Вперед', callback_data=f'page_{current_page + 1}')

    kb.adjust(3)
    return kb.as_markup()


def prepare_messages_for_user(user_id, movie_data):
    """Подготавливает сообщения для пользователя"""
    messages = []

    # Сообщение 1: Основная информация о фильме
    first_movie = movie_data['results'][0]
    movie_title = first_movie.get('title', 'Название не указано')
    movie_overview = first_movie.get('overview', 'Описание отсутствует')
    release_date = first_movie.get('release_date', 'Дата выхода не указана')
    vote_average = first_movie.get('vote_average', 'Рейтинг не указан')
    movie_id = first_movie.get('id', '')

    message1 = (
        f"🎬 **{movie_title}**\n\n"
        f"📅 **Год выпуска:** {release_date}\n"
        f"⭐ **Рейтинг:** {vote_average}/10\n"
        f"📖 **Описание:** {movie_overview}\n"
        f"🆔 **ID:** {movie_id}"
    )
    messages.append(message1)

    # Сообщение 2: Похожие фильмы
    similar_text = "🎭 **Похожие фильмы:**\n\n"
    similar_movies = []
    for i, similar_movie in enumerate(movie_data.get('similar', [])[:5], 1):
        title = similar_movie.get('title', 'Название не указано')
        similar_movies.append(f"{i}. {title}")

    if similar_movies:
        similar_text += "\n".join(similar_movies)
    else:
        similar_text += "Нет информации о похожих фильмах"

    messages.append(similar_text)

    # Сообщение 3: Дополнительная информация
    message3 = (
        "📊 **Дополнительная информация:**\n\n"
        f"• Всего найдено фильмов: {movie_data['total_results']}\n"
        f"• Популярность: {first_movie.get('popularity', 'Неизвестно')}\n"
        f"• Язык оригинала: {first_movie.get('original_language', 'Неизвестно')}\n"
        f"• Статус: {first_movie.get('status', 'Неизвестно')}"
    )
    messages.append(message3)

    # Сообщение 4: Рекомендации
    message4 = (
        "💡 **Рекомендации:**\n\n"
        "Если вам понравился этот фильм, попробуйте поискать:\n"
        "• Фильмы того же режиссера\n"
        "• Фильмы в том же жанре\n"
        "• Фильмы с тем же актерским составом"
    )
    messages.append(message4)

    # Сообщение 5: Инструкция
    message5 = (
        "🔍 **Как использовать бот:**\n\n"
        "1. Используйте /searching <название> для поиска\n"
        "2. Листайте страницы кнопками ниже\n"
        "3. Для нового поиска просто введите новую команду"
    )
    messages.append(message5)

    # Сохраняем сообщения для пользователя
    user_messages[user_id] = {
        'messages': messages,
        'current_page': 1,
        'total_pages': len(messages)
    }


@main_router.message(Command('searching'))
async def searching(message: types.Message):
    try:
        data = message.text.split()
        if len(data) < 2:
            await message.answer("Ты не написал, чё за фильм. Используйте: /searching <название фильма>")
            return

        movie = " ".join(data[1:])
        user_id = message.from_user.id

        # Поиск фильма
        search_url = f'https://api.themoviedb.org/3/search/movie?api_key=77620095cc55cf1cfd8d345ab8219811&query={movie}&language=ru-RU'
        search_response = requests.get(search_url)
        search_data = search_response.json()

        if not search_data['results']:
            await message.answer("Фильм не найден")
            return

        # Получаем похожие фильмы для первого найденного фильма
        first_movie = search_data['results'][0]
        movie_id = first_movie['id']

        similar_url = f'https://api.themoviedb.org/3/movie/{movie_id}/similar?api_key=77620095cc55cf1cfd8d345ab8219811&language=ru-RU'
        similar_response = requests.get(similar_url)
        similar_data = similar_response.json()

        # Добавляем похожие фильмы в данные
        search_data['similar'] = similar_data.get('results', [])
        search_data['total_results'] = search_data.get('total_results', 0)

        # Подготавливаем сообщения
        prepare_messages_for_user(user_id, search_data)

        # Показываем первую страницу
        current_page = 1
        total_pages = user_messages[user_id]['total_pages']
        current_message = user_messages[user_id]['messages'][0]

        await message.answer(
            f"{current_message}\n\n📄 Страница {current_page} из {total_pages}",
            reply_markup=create_page_navigation_buttons(current_page, total_pages)
        )

    except Exception as e:
        logging.error(f'Ошибка поиска: {e}')
        await message.answer("Произошла ошибка при поиске фильма")


@main_router.callback_query(F.data.startswith('page_'))
async def page_callback(call: types.CallbackQuery):
    try:
        user_id = call.from_user.id
        requested_page = int(call.data.split('_')[1])

        # Проверяем, есть ли сообщения для пользователя
        if user_id not in user_messages:
            await call.answer("Данные устарели. Выполните новый поиск.")
            return

        user_data = user_messages[user_id]
        messages = user_data['messages']
        total_pages = user_data['total_pages']

        # Проверяем валидность запрашиваемой страницы
        if 1 <= requested_page <= total_pages:
            # Обновляем текущую страницу
            user_data['current_page'] = requested_page

            # Получаем сообщение для запрашиваемой страницы
            current_message = messages[requested_page - 1]

            # Редактируем сообщение
            await call.message.edit_text(
                f"{current_message}\n\n📄 Страница {requested_page} из {total_pages}",
                reply_markup=create_page_navigation_buttons(requested_page, total_pages)
            )
        else:
            await call.answer("Неверная страница")

        await call.answer()

    except Exception as e:
        logging.error(f'Ошибка в page_callback: {e}')
        await call.answer("Произошла ошибка")


@main_router.callback_query(F.data == 'current_page')
async def current_page_callback(call: types.CallbackQuery):
    """Обработчик нажатия на кнопку с номером текущей страницы"""
    await call.answer("Вы на текущей странице")


@main_router.message(Command('start'))
async def start(message: types.Message):
    welcome_text = (
        "Привет! Я бот для поиска фильмов.\n\n"
        "🔍 **Команды:**\n"
        "/searching <название> - поиск фильмов\n\n"
        "📖 **Как использовать:**\n"
        "1. Введите /searching и название фильма\n"
        "2. Используйте кнопки для навигации по страницам\n"
        "3. Каждая страница содержит разную информацию"
    )
    await message.answer(welcome_text)


@main_router.message(Command('help'))
async def help_command(message: types.Message):
    help_text = (
        "📋 **Справка по использованию бота:**\n\n"
        "**Страница 1:** Основная информация о фильме\n"
        "**Страница 2:** Список похожих фильмов\n"
        "**Страница 3:** Дополнительная информация\n"
        "**Страница 4:** Рекомендации\n"
        "**Страница 5:** Инструкция по использованию\n\n"
        "Используйте кнопки '⬅️ Назад' и '➡️ Вперед' для навигации."
    )
    await message.answer(help_text)


@main_router.message(F.text)
async def handle_text_messages(message: types.Message):
    if not message.text.startswith('/'):
        await message.answer("Для поиска фильмов используйте команду /searching <название фильма>")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
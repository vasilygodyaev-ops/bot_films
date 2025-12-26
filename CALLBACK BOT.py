import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import Command
from aiogram import Router, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
import requests
import aiogram
from aiogram.filters.command import Command, Filter
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram import Bot, Dispatcher
from aiogram import types, Router, F

logging.basicConfig(level=logging.INFO)

API_TOKEN = "8510614530:AAFHMdmvxQcy2o3glgyhX3ChsK8zFcz1cLE"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

main_router = Router()
dp.include_router(main_router)


class SearchStates(StatesGroup):
    waiting_for_movie = State()
    showing_results = State()

page = 1


def navigator_buttons():
    kb = InlineKeyboardBuilder()
    kb.button(text='⬅️Назад', callback_data='back')
    kb.button(text='➡️Вперед', callback_data='forward')
    kb.adjust(2)
    return kb.as_markup()


class SearchStates(StatesGroup):
    waiting_for_movie = State()
    showing_results = State()

user_search_data = {}


def create_navigation_buttons(page, total_pages, movie_id=None):
    kb = InlineKeyboardBuilder()

    if page > 1:
        kb.button(text='⬅️ Назад', callback_data=f'back_{page - 1}_{movie_id}')

    if page < total_pages:
        kb.button(text='➡️ Вперед', callback_data=f'forward_{page + 1}_{movie_id}')

    kb.adjust(2)
    return kb.as_markup()


@main_router.message(Command('search'))
async def search_command(message: types.Message, state: FSMContext):
    await message.answer("Введите название фильма для поиска:")
    await state.set_state(SearchStates.waiting_for_movie)

@main_router.message(Command('search'))
async def search_command(message: types.Message, state: FSMContext):
    await message.answer("Введите название фильма для поиска:")
    await state.set_state(SearchStates.waiting_for_movie)


@main_router.message(Command('searching'))
async def searching(message: types.Message, state: FSMContext):
    try:
        data = message.text.split()
        if len(data) < 2:
            await message.answer("Ты не написал, чё за фильм. Используйте команду: /searching <название фильма>")
            return

        movie = " ".join(data[1:])
        await perform_search(message, movie, 1)

    except Exception as e:
        logging.error(f'Ошибка поиска: {e}')
        await message.answer("Произошла ошибка при поиске фильма")


async def perform_search(message: types.Message, movie: str, page: int):
    try:
        # Поиск фильма
        search_url = f'https://api.themoviedb.org/3/search/movie?api_key=77620095cc55cf1cfd8d345ab8219811&query={movie}&language=ru-RU&page={page}'
        search_response = requests.get(search_url)
        search_data = search_response.json()

        if not search_data['results']:
            await message.answer("Фильмы не найдены")
            return

        total_pages = min(search_data['total_pages'], 5)  # Ограничим максимальное количество страниц
        movies = search_data['results']

        # Формируем сообщение с результатами
        result_text = f"Результаты поиска '{movie}' (Страница {page}/{total_pages}):\n\n"

        for i, movie_data in enumerate(movies, 1):
            title = movie_data.get('title', 'Название не указано')
            release_date = movie_data.get('release_date', 'Дата выхода не указана')
            vote_average = movie_data.get('vote_average', 'Рейтинг не указан')

            result_text += f"{i}. {title}\n"
            result_text += f"   Год: {release_date[:4] if release_date else 'Неизвестно'}\n"
            result_text += f"   Рейтинг: {vote_average}/10\n\n"

        # Сохраняем данные поиска для пользователя
        user_id = message.from_user.id
        user_search_data[user_id] = {
            'movie': movie,
            'current_page': page,
            'total_pages': total_pages
        }
        keyboard = create_navigation_buttons(page, total_pages)

        await message.answer(result_text, reply_markup=keyboard)

    except Exception as e:
        logging.error(f'Ошибка выполнения поиска: {e}')
        await message.answer("Произошла ошибка при выполнении поиска")


@main_router.callback_query(F.data.startswith('forward_'))
async def forward_callback(call: types.CallbackQuery):
    try:
        data_parts = call.data.split('_')
        if len(data_parts) >= 3:
            page = int(data_parts[1])
            user_id = call.from_user.id

            if user_id in user_search_data:
                search_info = user_search_data[user_id]
                await perform_search(call.message, search_info['movie'], page)
            else:
                await call.answer("Данные поиска устарели. Выполните поиск заново.")

        await call.answer()
    except Exception as e:
        logging.error(f'Ошибка в forward_callback: {e}')
        await call.answer("Произошла ошибка")


@main_router.callback_query(F.data.startswith('back_'))
async def back_callback(call: types.CallbackQuery):
    try:
        data_parts = call.data.split('_')
        if len(data_parts) >= 3:
            page = int(data_parts[1])
            user_id = call.from_user.id

            if user_id in user_search_data:
                search_info = user_search_data[user_id]
                await perform_search(call.message, search_info['movie'], page)
            else:
                await call.answer("Данные поиска устарели. Выполните поиск заново.")

        await call.answer()
    except Exception as e:
        logging.error(f'Ошибка в back_callback: {e}')
        await call.answer("Произошла ошибка")


@main_router.message(Command('start'))
async def start(message: types.Message):
    await message.answer('Привет, я новый чат-бот', reply_markup=navigator_buttons())



@main_router.callback_query(F.data == 'forward')
async def forward(call: types.CallbackQuery):
    # сделал запрос на сервер для получения новых фильмов следующий страницы
    await call.message.edit_text(text='Вы нажали вперед', reply_markup=navigator_buttons())
    await call.answer()


@main_router.callback_query(F.data == 'back')
async def forward(call: types.CallbackQuery):
    # сделал запрос на сервер для получения новых фильмов следующий страницы
    await call.message.edit_text(text='Вы нажали назад', reply_markup=navigator_buttons())
    await call.answer()


@main_router.message(F.text)
async def only_text_message(message: types.Message):
    await message.answer('Этот роутер реагирует только на текст')


@main_router.message()
async def all_messages(message: types.Message):
    await message.answer('Этот роутер реагирует на любые сообщения')


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

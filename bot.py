import asyncio
import logging
import math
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
bot = Bot(token='8283854586:AAE1LeQoU4OwBK5pWghw5u3GnwI2PIwJxUs')
dp = Dispatcher(storage=MemoryStorage())

inline_keyboard = InlineKeyboardMarkup(inline_keyboard=[

    [InlineKeyboardButton(text=" Нравится", callback_data="rate:like"),

     InlineKeyboardButton(text="4 Не нравится", callback_data="rate:dislike")],

    [InlineKeyboardButton(text=" Открыть сайт", url="https://rutube.ru/video/c6cc4d620b1d4338901770a44b3e82f4/"),

     InlineKeyboardButton(text=" Случайное число", url="https://google.com")]

])

reply_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(
        text="если ты хочешь посмотреть классный фильм на вечер, то советую этот: https://rutube.ru/search/?suggest=1&query=%D1%81%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D0%B5%D1%80%202012")],
              [KeyboardButton(text="лучше не нажимай")]
              ],
    resize_keyboard=True,  # подгоняет высоту
    one_time_keyboard=False
)


@dp.message(Command('start'))
async def start(message: types.Message):
    username = message.from_user.first_name or message.from_user.username or 'друг'
    (await message.answer(f'Привет, {username}. Как дела?')
@dp.message(Command('погода')))
async def weather(message: types.Message):
    try:
        data = message.text.split()
        city = data[1]
        lang = data[2]
        url = f'https://api.openweathermap.org/data/2.5/weather?q={city}&appid=03fd05740131862de30cd107efc25d59&lang={lang}'
        answer = requests.get(url)
        dict_data = answer.json()
        dict_data2 = answer.json()
        temp = round(dict_data['main']['temp'] - 273)
        description = (dict_data['weather'][0]['description'])
        humidity = dict_data['main']['humidity']
        pressure = dict_data['main']['pressure']
        wind_speed = dict_data2['wind']['speed']
        await message.answer(
            f"Погода в городе:\n"
            f" Температура: {temp}°C\n"
            f"Влажность: {humidity}%\n"
            f" Описание: {description}\n"
            f"Давление: {pressure} гПа\n"
            f"Скорость ветра: {wind_speed} м/c\n"
        )

    except Exception as e:
        await message.answer(f'Ошибка запроса {e}' )

@dp.message(Command('culc'))
async def sum_func(message: types.Message):
    data = message.text.split()
    try:
        if len(data) == 6:
            num1 = int(data[1])
            sign1 = data[2]
            num2 = int(data[3])
            sign2 = data[4]
            num3 = int(data[5])
            result = 0
            if sign1 == '+' and sign2 == '-':
                result = num1 + num2 - num3
            elif sign1 == '+' and sign2 == '*':
                result = (num1 + num2) * num3
            elif sign1 == '-' and sign2 == '/':
                result = (num1 - num2) / num3
            await message.answer(f'Ответ: {result}')
    except Exception:
        await message.answer('Указаны неверные данные')
main_router = Router()
page = 1


def navigator_buttons():
    kb = InlineKeyboardBuilder()
    kb.button(text='⬅️Назад', callback_data='back')
    kb.button(text='➡️Вперед', callback_data='forward')
    kb.adjust(2)
    return kb.as_markup()



@dp.message(Command('searching'))
async def searching(message: types.Message):
    try:
        data = message.text.split()
        if len(data) < 2:
            await message.answer("Ты не написал, чё за фильм. Для это юзани вот эту команду: /search")
            return

        movie = data[1:]

        # Поиск фильма
        search_url = f'https://api.themoviedb.org/3/search/movie?api_key=77620095cc55cf1cfd8d345ab8219811&query={movie}&language=ru-RU'
        search_response = requests.get(search_url)




        search_data = search_response.json()

        if not search_data['results']:
            await message.answer("Фильм не найден")
            return


        first_movie = search_data['results'][0]
        movie_id = first_movie['id']
        movie_title = first_movie.get('title', 'Название не указано')
        movie_overview = first_movie.get('overview', 'Описание отсутствует')
        release_date = first_movie.get('release_date', 'Дата выхода не указана')
        vote_average = first_movie.get('vote_average', 'Рейтинг не указан')

        # Формируем информацию о фильме
        movie_info = (
            f"{movie_title}\n"
            f" Год выпуска: {release_date}\n"
            f" Рейтинг: {vote_average}/10\n"
            f" Описание: {movie_overview}\n"
            f" ID: {movie_id}"
        )

        await message.answer(movie_info)


        similar_url = f'https://api.themoviedb.org/3/movie/{movie_id}/similar?api_key=77620095cc55cf1cfd8d345ab8219811&page=1&language=ru-RU'


        similar_data = requests.get(similar_url)

        similar_data = similar_data.json()

        if similar_data['results']:
            similar_movies = []
            for similar_movie in similar_data['results'][:5]:
                title = similar_movie.get('title', 'Название не указано')
                similar_movies.append(f"• {title}")

            similar_text = "\n".join(similar_movies)
            await message.answer(f"Похожие фильмы: \n{similar_text}")
        else:
            await message.answer("Ну подумай, почему я тебе это пишу.")

    except Exception as e:
        print('Ошибка запроса', e)
        await message.answer("Произошла ошибка при поиске фильма")


@dp.callback_query(F.data == 'forward')
async def forward(call: types.CallbackQuery):
    # сделал запрос на сервер для получения новых фильмов следующий страницы
    await call.message.edit_text(text='Вы нажали вперед', reply_markup=navigator_buttons())
    await call.answer()


async def main():
    await dp.start_polling(bot)


asyncio.run(main())

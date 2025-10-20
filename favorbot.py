import requests
import json
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from datetime import datetime
import logging
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import aiohttp
from aiohttp_socks import ProxyConnector
import random
from fake_useragent import UserAgent
import uuid

# Настройка логирования
logging.basicConfig(
    filename='handball_bot.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Конфигурация
TELEGRAM_BOT_TOKEN = "7595596644:AAETan_Y4RESF3jeV9M8tuXdlUDDboISIjY"
FONBET_API_URLS = [
    "https://line01.bk-fonbet.com/live/currentLine/ru",
    "https://line02.bk-fonbet.com/live/currentLine/ru",
    "https://line03.bk-fonbet.com/live/currentLine/ru"
]
CHAT_ID = "5288157809"

# Добавляем список прокси
PROXIES = [
    "http://45.67.212.234:8000",
    "http://45.67.212.235:8000",
    "http://45.67.212.236:8000"
]

class HandballBot:
    def __init__(self):
        self.bot = Bot(token=TELEGRAM_BOT_TOKEN)
        self.dp = Dispatcher()
        self.matches = {}
        self.register_handlers()

    def register_handlers(self):
        @self.dp.message(Command("start"))
        async def start_cmd(message: types.Message):
            await message.reply("Бот запущен! Мониторинг матчей начат.")
            print("\n=== Бот запущен! ===")
            await self.show_today_schedule()

    async def show_today_schedule(self):
        for attempt in range(3):  # Пробуем 3 раза
            for api_url in FONBET_API_URLS:
                try:
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                        "Accept": "application/json",
                        "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
                        "Connection": "keep-alive",
                        "Referer": "https://www.fonbet.ru/",
                        "Origin": "https://www.fonbet.ru"
                    }
                    
                    print(f"\nПопытка {attempt + 1}, использую API URL: {api_url}")
                    response = requests.get(api_url, headers=headers, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        today = datetime.now().date()
                        today_matches = []
                        
                        for event in data.get('events', []):
                            if event.get('sport') == 'Гандбол' and event.get('startTime'):
                                start_time = datetime.fromtimestamp(event.get('startTime'))
                                if start_time.date() == today:
                                    today_matches.append((start_time, event))
                        
                        if today_matches:
                            today_matches.sort(key=lambda x: x[0])
                            print(f"\n{'='*50}")
                            print(f"РАСПИСАНИЕ МАТЧЕЙ НА {today.strftime('%d.%m.%Y')}:")
                            print(f"{'='*50}")
                            for match_time, match in today_matches:
                                print(f"{match_time.strftime('%H:%M')} | {match['team1']} - {match['team2']}")
                            print(f"{'='*50}")
                            print(f"Всего матчей на сегодня: {len(today_matches)}")
                            return
                        else:
                            print("\nНа сегодня матчей не найдено")
                            return
                    else:
                        print(f"API ве��нул статус {response.status_code}")
                        
                except requests.exceptions.RequestException as e:
                    print(f"Ошибка запроса к {api_url}: {e}")
                except Exception as e:
                    print(f"Неизвестн��������я оши��������ка: {e}")
                
            print(f"Повторная попытка через 5 секунд...")
            await asyncio.sleep(5)
        
        print("Не удалось получить расписание после всех попыток")

    async def get_live_matches(self):
        try:
            print("\nЗапрос данных с API...")
            
            ua = UserAgent()
            device_id = str(uuid.uuid4())
            
            headers = {
                'User-Agent': ua.random,
                'Accept': 'application/json',
                'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
                'X-Device-Id': device_id,
                'X-App-Version': '1.0.0',
                'X-Platform': 'web',
                'Origin': 'https://www.fonbet.ru',
                'Referer': 'https://www.fonbet.ru/live/handball',
            }
            
            # Куки для авторизации
            cookies = {
                'device_id': device_id,
                'lang': 'ru',
                'timezone': 'Europe/Moscow',
                'currency': 'RUB'
            }
            
            # Новые API endpoints
            api_urls = [
                'https://www.fonbet.ru/api/live/sports/handball',
                'https://www.fonbet.ru/api/v2/events/live?sport=handball',
                'https://www.fonbet.ru/api/v3/live/events?sport=handball'
            ]
            
            async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
                for api_url in api_urls:
                    try:
                        print(f"\nПробуем получить данные с {api_url}")
                        
                        # Сначала получаем CSRF токен
                        async with session.get('https://www.fonbet.ru/api/csrf') as csrf_response:
                            if csrf_response.status == 200:
                                csrf_data = await csrf_response.json()
                                csrf_token = csrf_data.get('token')
                                if csrf_token:
                                    headers['X-CSRF-Token'] = csrf_token
                        
                        async with session.get(api_url, timeout=30) as response:
                            if response.status == 200:
                                try:
                                    text = await response.text()
                                    print(f"Ответ сервера: {text[:200]}")
                                    
                                    data = json.loads(text)
                                    
                                    events = []
                                    if isinstance(data, dict):
                                        events = (data.get('events', []) or 
                                                data.get('sports', {}).get('handball', {}).get('events', []) or
                                                data.get('data', {}).get('events', []))
                                    elif isinstance(data, list):
                                        events = data
                                    
                                    handball_matches = []
                                    for event in events:
                                        try:
                                            if isinstance(event, dict):
                                                match_data = {
                                                    'team1': event.get('team1', '').strip(),
                                                    'team2': event.get('team2', '').strip(),
                                                    'live': True,
                                                    'sport': 'Гандбол',
                                                    'score1': event.get('score1') or event.get('scores', {}).get('home'),
                                                    'score2': event.get('score2') or event.get('scores', {}).get('away'),
                                                    'time': event.get('matchTime') or event.get('time', {}).get('current')
                                                }
                                                
                                                if match_data['team1'] and match_data['team2']:
                                                    handball_matches.append(match_data)
                                                    print(f"Найден матч: {match_data['team1']} vs {match_data['team2']}")
                                        except Exception as e:
                                            print(f"Ошибка при обработке события: {e}")
                                            continue
                                    
                                    if handball_matches:
                                        print(f"Всего найдено матчей: {len(handball_matches)}")
                                        return handball_matches
                                        
                                except json.JSONDecodeError as e:
                                    print(f"Ошибка декодирования JSON: {e}")
                                    continue
                            else:
                                print(f"Ошибка {response.status} при запросе к {api_url}")
                                print(f"Ответ: {await response.text()[:200]}")
                                
                    except Exception as e:
                        print(f"Ошибка при запросе к {api_url}: {e}")
                        continue
            
            print("Не удалось получить данные ни с одного API")
            return []
            
        except Exception as e:
            print(f"Общая ошибка: {e}")
            return []

    def parse_fonbet_data(self, data):
        try:
            handball_matches = []
            events = data.get('events', [])
            
            for event in events:
                if event.get('sport') == 'Гандбол':
                    if event.get('live'):
                        handball_matches.append(event)
                        print(f"Найден матч: {event.get('team1')} vs {event.get('team2')}")
            
            print(f"Всего найдено матчей: {len(handball_matches)}")
            return handball_matches
            
        except Exception as e:
            print(f"Ошибка при парсинге данных: {e}")
            return []

    def is_favorite(self, match):
        try:
            handicap = float(match.get('handicap1', 0))
            return handicap <= -2.5 and handicap >= -27.5
        except:
            return False

    async def check_match_conditions(self, match):
        match_id = match['id']
        current_time = match.get('current_time', 0)
        
        print(f"\nПроверка матча: {match['team1']} vs {match['team2']}")
        print(f"Текущее время матча: {current_time}")
        
        # Проверка времени 9:30-10:30
        if 9.5 <= current_time <= 10.5:
            score1 = match.get('score1', 0)
            score2 = match.get('score2', 0)
            print(f"Проверка на 9:30-10:30 | Счёт: {score1}:{score2}")
            
            if score1 <= score2:
                print("Фаворит проигрывает или ничья - матч добавлен в отслеживание")
                self.matches[match_id] = {
                    'first_check': True,
                    'first_score': (score1, score2),
                    'time': current_time
                }
        
        # Проверка времени 19-21 минута
        elif 19 <= current_time <= 21 and match_id in self.matches:
            score1 = match.get('score1', 0)
            score2 = match.get('score2', 0)
            print(f"Проверка на 19-21 мин | Счёт: {score1}:{score2}")
            
            if self.matches[match_id].get('first_check'):
                if score1 >= score2:
                    print("Фаворит ведёт - отправка сигнала A")
                    await self.place_bet(match, 'A')
                    
        # Пр��ерка времени 29-30 минута
        elif 29 <= current_time <= 30 and match_id in self.matches:
            score1 = match.get('score1', 0)
            score2 = match.get('score2', 0)
            print(f"Проверка на 29-30 мин | Счёт: {score1}:{score2}")
            
            if score1 >= score2 or score1 == score2:
                print("Фаворит ведёт - отправка сигнала B")
                await self.place_bet(match, 'B')

    async def place_bet(self, match, variant):
        try:
            total = match.get('individual_total1', 30.5)
            coef = match.get('coef', 1.8)
            
            if 1.65 <= coef <= 2.3:
                message = (
                    f"🎯 Найдена ставка!\n"
                    f"Матч: {match['team1']} - {match['team2']}\n"
                    f"Вариант: {variant}\n"
                    f"Ставка: ИТБ1 {total}\n"
                    f"Коэффициент: {coef}\n"
                    f"Текущий счет: {match['score1']}:{match['score2']}"
                )
                
                await self.bot.send_message(chat_id=CHAT_ID, text=message)
                
        except Exception as e:
            logging.error(f"Ошибка размещения ставки: {e}")

    async def monitor_matches(self):
        # Показываем расписание при запуске
        await self.show_today_schedule()
        
        while True:
            try:
                print("\nПоиск новых live-матчей...")
                matches = await self.get_live_matches()
                print(f"\n{'='*50}")
                print(f"Время проверки: {datetime.now().strftime('%H:%M:%S')}")
                print(f"Найдено live-матчей: {len(matches)}")
                
                for match in matches:
                    if self.is_favorite(match):
                        print(f"\nНайден матч с фаворитом: {match['team1']} vs {match['team2']}")
                        print(f"Гандикап: {match.get('handicap1')}")
                        await self.check_match_conditions(match)
                
                print(f"\nСледующая проверка через 30 секунд...")        
                await asyncio.sleep(30)
                
            except Exception as e:
                print(f"Ошибка мониторинга: {e}")
                logging.error(f"Ошибка мо��иторинга: {e}")
                await asyncio.sleep(60)

async def main():
    bot = HandballBot()
    await asyncio.gather(
        bot.dp.start_polling(bot.bot),
        bot.monitor_matches()
    )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Бот остановлен')

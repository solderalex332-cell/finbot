#!/usr/bin/env python3
"""
Полный тестовый скрипт для API che300.com
Включает тестирование эндпоинтов с подписью
"""

import requests
import base64
import json
import hashlib
from typing import Dict, Any
from urllib.parse import urlencode


class Che300ApiFullTester:
    def __init__(self, secret_key: str = ""):
        self.base_url = "https://dingjia.ceshi.che300.com"
        self.secret_key = secret_key
        self.session = requests.Session()
        # Добавляем стандартные заголовки
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive'
        })
    
    def create_sn(self, data: Dict[str, Any], secret: str = '', undate: bool = True) -> str:
        """
        Создает подпись согласно документации
        1. Удалить из параметров sn
        2. Сортировать по ключу в порядке возрастания
        3. Использовать k=v конкатенацию & для формирования строки
        4. Ключ, объединенный в конце SECRET
        5. md5 После вычислений переведите в нижний регистр, чтобы получить sn
        """
        # Удаляем sn если есть
        data_copy = data.copy()
        if 'sn' in data_copy:
            del data_copy['sn']
        
        # Сортируем по ключу
        sorted_items = sorted(data_copy.items())
        
        # Формируем строку k=v&k=v
        query_string = '&'.join([f"{k}={v}" for k, v in sorted_items])
        
        # Добавляем секретный ключ
        sign_string = query_string + secret
        
        # Добавляем дату если нужно
        if not undate:
            from datetime import datetime
            sign_string += datetime.now().strftime('%Y-%m-%d')
        
        # Вычисляем MD5 и переводим в нижний регистр
        return hashlib.md5(sign_string.encode('utf-8')).hexdigest().lower()
    
    def create_test_image_base64(self) -> str:
        """Создает тестовое изображение в формате base64"""
        # Создаем простое тестовое изображение (1x1 пиксель PNG)
        png_data = (
            b'\x89PNG\r\n\x1a\n'  # PNG signature
            b'\x00\x00\x00\rIHDR'  # IHDR chunk
            b'\x00\x00\x00\x01'  # width: 1
            b'\x00\x00\x00\x01'  # height: 1
            b'\x08\x02'  # bit depth: 8, color type: 2 (RGB)
            b'\x00\x00\x00'  # compression, filter, interlace
            b'\x90wS\xde'  # CRC
            b'\x00\x00\x00\nIDAT'  # IDAT chunk
            b'x\x9cc```\x00\x00\x00\x04\x00\x01'  # compressed image data
            b'\xdd\x8d\xb4\x1c'  # CRC
            b'\x00\x00\x00\x00IEND'  # IEND chunk
            b'\xaeB`\x82'  # CRC
        )
        return base64.b64encode(png_data).decode('utf-8')
    
    def test_upload_img(self) -> Dict[str, Any]:
        """Тестирует эндпоинт загрузки изображения (без подписи)"""
        url = f"{self.base_url}/outside/v1/business/upload_img"
        test_image_base64 = self.create_test_image_base64()
        
        data = {'img_base64': test_image_base64}
        
        return self._make_request("POST", url, data=data, requires_signature=False)
    
    def test_create_ins(self, tel_enc: str = "test_phone", vin: str = "TEST123456789VIN", 
                       vin_pic: str = "", callback_url: str = "http://example.com/callback") -> Dict[str, Any]:
        """Тестирует создание протокола о ДТП (требует подпись)"""
        url = f"{self.base_url}/outside/v1/business/createins"
        
        data = {
            'tel_enc': tel_enc,
            'vin': vin,
            'vin_pic': vin_pic,
            'callback_url': callback_url
        }
        
        return self._make_request("POST", url, data=data, requires_signature=True)
    
    def test_create_mta(self, tel_enc: str = "test_phone", vin: str = "TEST123456789VIN", 
                       vin_pic: str = "", callback_url: str = "http://example.com/callback") -> Dict[str, Any]:
        """Тестирует создание заявки на техническое обслуживание (требует подпись)"""
        url = f"{self.base_url}/outside/v1/business/createmta"
        
        data = {
            'tel_enc': tel_enc,
            'vin': vin,
            'vin_pic': vin_pic,
            'callback_url': callback_url
        }
        
        return self._make_request("POST", url, data=data, requires_signature=True)
    
    def _make_request(self, method: str, url: str, data: Dict[str, Any] = None, 
                     params: Dict[str, Any] = None, requires_signature: bool = False) -> Dict[str, Any]:
        """Универсальный метод для выполнения запросов"""
        
        request_data = data or params or {}
        
        # Добавляем подпись если требуется
        if requires_signature and self.secret_key:
            signature = self.create_sn(request_data, self.secret_key)
            request_data['sn'] = signature
        
        print(f"🔄 Отправляем {method} запрос на: {url}")
        if requires_signature:
            if self.secret_key:
                print(f"🔐 Подпись добавлена: {request_data.get('sn', 'N/A')}")
            else:
                print("⚠️ Требуется подпись, но секретный ключ не предоставлен")
        
        try:
            if method.upper() == "POST":
                response = self.session.post(url, data=request_data, timeout=30)
            else:
                response = self.session.get(url, params=request_data, timeout=30)
            
            result = {
                'url': url,
                'method': method,
                'status_code': response.status_code,
                'headers': dict(response.headers),
                'response_time': response.elapsed.total_seconds(),
                'success': False,
                'data': None,
                'error': None,
                'raw_response': response.text[:1000]
            }
            
            print(f"📡 HTTP статус: {response.status_code}")
            print(f"📋 Content-Type: {response.headers.get('content-type', 'не указан')}")
            print(f"📄 Размер ответа: {len(response.text)} символов")
            
            if response.text:
                print(f"📝 Начало ответа: {response.text[:200]}...")
            
            # Пытаемся парсить JSON ответ
            try:
                json_response = response.json()
                result['data'] = json_response
                
                if isinstance(json_response, dict):
                    code = json_response.get('code')
                    msg = json_response.get('msg')
                    data_field = json_response.get('data')
                    
                    if code == 2000:
                        result['success'] = True
                        print(f"✅ Успешный ответ: {msg}")
                        if data_field:
                            print(f"📊 Данные: {json.dumps(data_field, ensure_ascii=False, indent=2)}")
                    elif code == 6000:
                        result['error'] = f"Ошибка подписи: {msg}"
                        print(f"🔐 Ошибка подписи: {msg}")
                    elif code == 9000:
                        result['error'] = f"Ошибка системы: {msg}"
                        print(f"⚙️ Ошибка системы: {msg}")
                    else:
                        result['error'] = f"Код ошибки: {code}, Сообщение: {msg}"
                        print(f"❌ Ошибка API: {result['error']}")
                        
            except json.JSONDecodeError as e:
                result['error'] = f"Не удалось парсить JSON ответ: {str(e)}"
                print(f"⚠️ Ответ не является валидным JSON")
                if response.text:
                    print(f"📄 Полный текст ответа: {response.text}")
                    
        except requests.exceptions.RequestException as e:
            result = {
                'url': url,
                'method': method,
                'status_code': None,
                'headers': {},
                'response_time': None,
                'success': False,
                'data': None,
                'error': f"Ошибка запроса: {str(e)}",
                'raw_response': None
            }
            print(f"🚫 Ошибка запроса: {str(e)}")
            
        return result
    
    def run_all_tests(self):
        """Запускает все доступные тесты"""
        print("🚀 Начинаем полное тестирование API che300.com")
        print("=" * 60)
        
        results = {}
        
        # Тест 1: Загрузка изображения (без подписи)
        print("\n1️⃣ Тестируем загрузку изображения (без подписи)...")
        results['upload_img'] = self.test_upload_img()
        
        # Тест 2: Создание протокола о ДТП (с подписью)
        print("\n2️⃣ Тестируем создание протокола о ДТП (с подписью)...")
        results['create_ins'] = self.test_create_ins()
        
        # Тест 3: Создание заявки на техобслуживание (с подписью)
        print("\n3️⃣ Тестируем создание заявки на техобслуживание (с подписью)...")
        results['create_mta'] = self.test_create_mta()
        
        # Выводим сводку результатов
        print("\n" + "=" * 60)
        print("📊 СВОДКА РЕЗУЛЬТАТОВ ТЕСТИРОВАНИЯ")
        print("=" * 60)
        
        for test_name, result in results.items():
            status = "✅ УСПЕШНО" if result['success'] else "❌ ОШИБКА"
            print(f"{test_name:20} | {status:12} | HTTP {result['status_code']} | {result['response_time']:.2f}с")
            if result['error']:
                print(f"{'':20} | Ошибка: {result['error']}")
        
        print("\n" + "=" * 60)
        print("🏁 Тестирование завершено")
        
        return results


if __name__ == "__main__":
    # Можно указать секретный ключ для тестирования подписанных эндпоинтов
    # secret_key = "your_secret_key_here"
    secret_key = ""  # Оставляем пустым для демонстрации
    
    tester = Che300ApiFullTester(secret_key=secret_key)
    results = tester.run_all_tests()
    
    # Сохраняем результаты в файл
    with open('api_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Результаты сохранены в файл: api_test_results.json")
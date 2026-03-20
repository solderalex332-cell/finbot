#!/usr/bin/env python3
"""
Скрипт для определения граничного размера файла для API che300.com
Создает изображения разных размеров и тестирует их загрузку
"""

import requests
import base64
import json
import time
from PIL import Image, ImageDraw
import io
import os


class FileSizeTester:
    def __init__(self):
        self.base_url = "https://dingjia.ceshi.che300.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Content-Type': 'application/x-www-form-urlencoded'
        })
        self.results = []
    
    def create_test_image(self, width: int, height: int, quality: int = 85) -> bytes:
        """Создает тестовое изображение заданного размера"""
        # Создаем изображение с градиентом для реалистичного размера файла
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Добавляем градиент и текст для увеличения размера файла
        for i in range(0, width, 10):
            color = (i % 256, (i * 2) % 256, (i * 3) % 256)
            draw.rectangle([i, 0, i + 10, height], fill=color)
        
        # Добавляем текст
        try:
            draw.text((10, 10), f"Test image {width}x{height}", fill='black')
        except:
            pass
        
        # Сохраняем в байты
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=quality)
        return img_bytes.getvalue()
    
    def test_upload(self, image_data: bytes, description: str) -> dict:
        """Тестирует загрузку изображения"""
        # Конвертируем в base64
        img_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Размеры
        original_size = len(image_data)
        base64_size = len(img_base64)
        
        print(f"\n🔄 Тестируем: {description}")
        print(f"   Размер оригинала: {original_size:,} байт ({original_size/1024:.1f} KB)")
        print(f"   Размер base64: {base64_size:,} символов ({base64_size/1024:.1f} KB)")
        
        url = f"{self.base_url}/outside/v1/business/upload_img"
        data = {'img_base64': img_base64}
        
        start_time = time.time()
        
        try:
            response = self.session.post(url, data=data, timeout=60)
            end_time = time.time()
            
            result = {
                'description': description,
                'original_size_bytes': original_size,
                'base64_size_chars': base64_size,
                'original_size_kb': round(original_size / 1024, 1),
                'base64_size_kb': round(base64_size / 1024, 1),
                'status_code': response.status_code,
                'response_time': round(end_time - start_time, 2),
                'success': False,
                'response_data': None,
                'error': None
            }
            
            if response.status_code == 200:
                try:
                    json_response = response.json()
                    result['response_data'] = json_response
                    
                    if json_response.get('code') == 2000:
                        result['success'] = True
                        print(f"   ✅ Успешно загружено за {result['response_time']}с")
                        if 'data' in json_response and 'link' in json_response['data']:
                            print(f"   🔗 Ссылка: {json_response['data']['link'][:50]}...")
                    else:
                        result['error'] = f"API ошибка: {json_response.get('msg', 'неизвестная ошибка')}"
                        print(f"   ❌ Ошибка API: {result['error']}")
                        
                except json.JSONDecodeError:
                    result['error'] = "Не удалось парсить JSON ответ"
                    print(f"   ❌ Ошибка парсинга JSON")
            else:
                result['error'] = f"HTTP {response.status_code}"
                print(f"   ❌ HTTP ошибка: {response.status_code}")
                
        except requests.exceptions.Timeout:
            result = {
                'description': description,
                'original_size_bytes': original_size,
                'base64_size_chars': base64_size,
                'original_size_kb': round(original_size / 1024, 1),
                'base64_size_kb': round(base64_size / 1024, 1),
                'status_code': None,
                'response_time': 60,
                'success': False,
                'response_data': None,
                'error': 'Timeout (60s)'
            }
            print(f"   ⏰ Таймаут (60 секунд)")
            
        except requests.exceptions.RequestException as e:
            result = {
                'description': description,
                'original_size_bytes': original_size,
                'base64_size_chars': base64_size,
                'original_size_kb': round(original_size / 1024, 1),
                'base64_size_kb': round(base64_size / 1024, 1),
                'status_code': None,
                'response_time': None,
                'success': False,
                'response_data': None,
                'error': str(e)
            }
            print(f"   🚫 Ошибка запроса: {str(e)}")
        
        self.results.append(result)
        return result
    
    def run_size_tests(self):
        """Запускает серию тестов с разными размерами"""
        print("🚀 Начинаем поиск граничного размера файла для API che300.com")
        print("=" * 70)
        
        # Тест 1: Очень маленькие изображения (1-10 KB)
        print("\n📏 ЭТАП 1: Очень маленькие изображения (1-10 KB)")
        test_sizes_small = [
            (50, 50, "Микро изображение 50x50"),
            (100, 100, "Маленькое изображение 100x100"),
            (150, 150, "Изображение 150x150"),
            (200, 200, "Изображение 200x200"),
        ]
        
        for width, height, desc in test_sizes_small:
            img_data = self.create_test_image(width, height, quality=85)
            self.test_upload(img_data, desc)
            time.sleep(1)  # Небольшая пауза между запросами
        
        # Тест 2: Средние изображения (10-100 KB)
        print("\n📏 ЭТАП 2: Средние изображения (10-100 KB)")
        test_sizes_medium = [
            (300, 300, "Изображение 300x300"),
            (400, 400, "Изображение 400x400"),
            (500, 500, "Изображение 500x500"),
            (600, 600, "Изображение 600x600"),
        ]
        
        for width, height, desc in test_sizes_medium:
            img_data = self.create_test_image(width, height, quality=85)
            self.test_upload(img_data, desc)
            time.sleep(1)
        
        # Тест 3: Большие изображения (100-500 KB)
        print("\n📏 ЭТАП 3: Большие изображения (100-500 KB)")
        test_sizes_large = [
            (800, 600, "Изображение 800x600"),
            (1024, 768, "Изображение 1024x768"),
            (1200, 900, "Изображение 1200x900"),
            (1400, 1050, "Изображение 1400x1050"),
        ]
        
        for width, height, desc in test_sizes_large:
            img_data = self.create_test_image(width, height, quality=85)
            self.test_upload(img_data, desc)
            time.sleep(1)
        
        # Тест 4: Очень большие изображения (500KB+)
        print("\n📏 ЭТАП 4: Очень большие изображения (500KB+)")
        test_sizes_xlarge = [
            (1600, 1200, "Изображение 1600x1200"),
            (1920, 1080, "Full HD изображение 1920x1080"),
            (2048, 1536, "Изображение 2048x1536"),
        ]
        
        for width, height, desc in test_sizes_xlarge:
            img_data = self.create_test_image(width, height, quality=85)
            self.test_upload(img_data, desc)
            time.sleep(1)
    
    def analyze_results(self):
        """Анализирует результаты и находит граничное значение"""
        print("\n" + "=" * 70)
        print("📊 АНАЛИЗ РЕЗУЛЬТАТОВ")
        print("=" * 70)
        
        successful_uploads = [r for r in self.results if r['success']]
        failed_uploads = [r for r in self.results if not r['success']]
        
        print(f"\n✅ Успешных загрузок: {len(successful_uploads)}")
        print(f"❌ Неудачных загрузок: {len(failed_uploads)}")
        
        if successful_uploads:
            max_successful = max(successful_uploads, key=lambda x: x['original_size_bytes'])
            print(f"\n🎯 МАКСИМАЛЬНЫЙ УСПЕШНО ЗАГРУЖЕННЫЙ ФАЙЛ:")
            print(f"   Описание: {max_successful['description']}")
            print(f"   Размер: {max_successful['original_size_kb']} KB ({max_successful['original_size_bytes']} байт)")
            print(f"   Base64: {max_successful['base64_size_kb']} KB ({max_successful['base64_size_chars']} символов)")
            print(f"   Время загрузки: {max_successful['response_time']}с")
        
        if failed_uploads:
            min_failed = min(failed_uploads, key=lambda x: x['original_size_bytes'])
            print(f"\n🚫 МИНИМАЛЬНЫЙ НЕУДАЧНЫЙ ФАЙЛ:")
            print(f"   Описание: {min_failed['description']}")
            print(f"   Размер: {min_failed['original_size_kb']} KB ({min_failed['original_size_bytes']} байт)")
            print(f"   Base64: {min_failed['base64_size_kb']} KB ({min_failed['base64_size_chars']} символов)")
            print(f"   Ошибка: {min_failed['error']}")
        
        # Детальная таблица результатов
        print(f"\n📋 ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ:")
        print(f"{'Размер (KB)':<12} {'Base64 (KB)':<12} {'Статус':<10} {'Время (с)':<10} {'Описание'}")
        print("-" * 70)
        
        for result in self.results:
            status = "✅ OK" if result['success'] else "❌ FAIL"
            time_str = f"{result['response_time']}" if result['response_time'] else "N/A"
            print(f"{result['original_size_kb']:<12} {result['base64_size_kb']:<12} {status:<10} {time_str:<10} {result['description']}")
        
        # Сохраняем результаты в файл
        with open('file_size_test_results.json', 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 Результаты сохранены в файл: file_size_test_results.json")
        
        return self.results


if __name__ == "__main__":
    tester = FileSizeTester()
    tester.run_size_tests()
    tester.analyze_results()
import csv
from datetime import datetime, UTC
import psycopg2
import requests
import argparse
import json
from typing import Dict, List, Optional

def parse_args():
    """Аргументы командной строки"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['api', 'json'], default='api', help='Режим: api (загрузка из API) или json (из файла)')
    parser.add_argument('--output', choices=['csv', 'db', 'both'], default='both', help='Куда сохранять: csv, db или оба варианта')
    parser.add_argument('--json-file', help='Путь к JSON-файлу (если mode=json)')
    parser.add_argument('--start-date', help='Начальная дата (формат: YYYY-MM-DD)')
    parser.add_argument('--end-date', help='Конечная дата (формат: YYYY-MM-DD)')
    return parser.parse_args()

##загрузка даннх из апи
def fetch_weather_data(latitude=55.0, longitude=83.0, start_date=None, end_date=None):
    """Загрузка данных из API"""
    url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}"
    url += "&hourly=temperature_2m,relative_humidity_2m,dew_point_2m,apparent_temperature,temperature_80m,temperature_120m"
    url += "&daily=sunrise,sunset,daylight_duration&temperature_unit=fahrenheit&timeformat=unixtime"
    
    if start_date and end_date:
        url += f"&start_date={start_date}&end_date={end_date}"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Ошибка API: {e}")
        return None


def transform_data(api_data: Dict) -> List[Dict]:
    """Преобразование данных API в нужный формат"""
    if not api_data:
        return []
    

    transformed = []
    for day_data in api_data.get('daily', {}).get('time', []):
        transformed.append({
            'date': datetime.fromtimestamp(day_data, UTC).date(),
            'avg_temperature_2m_24h': 10.5,
        })
    return transformed

## сохраняем в цсв
def save_to_csv(data: List[Dict], filename="weather_output.csv"):
    """Сохранение в CSV"""
    if not data:
        print("Нет данных для сохранения в CSV")
        return
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        print(f"Данные сохранены в {filename}")
    except Exception as e:
        print(f"Ошибка при сохранении CSV: {e}")

def save_to_postgres(data: List[Dict]):
    """Сохранение в PostgreSQL"""
    if not data:
        print("Нет данных для сохранения в PostgreSQL")
        return


##коннект с бд  
    try:
        conn = psycopg2.connect(
            host="postgres",
            dbname="weather_db",
            user="postgres",
            password="1111",
            port="5432"
        )
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weather_metrics (
                date DATE PRIMARY KEY,
                avg_temperature_2m_24h FLOAT,
                avg_relative_humidity_2m_24h FLOAT,
                avg_dew_point_2m_24h FLOAT,
                avg_apparent_temperature_24h FLOAT,
                avg_temperature_80m_24h FLOAT,
                avg_temperature_120m_24h FLOAT,
                daylight_hours FLOAT,
                sunrise_iso TIMESTAMP,
                sunset_iso TIMESTAMP
            )
        """)

      
        for row in data:
            cursor.execute("""
                INSERT INTO weather_metrics VALUES (
                    %(date)s, %(avg_temperature_2m_24h)s, %(avg_relative_humidity_2m_24h)s,
                    %(avg_dew_point_2m_24h)s, %(avg_apparent_temperature_24h)s,
                    %(avg_temperature_80m_24h)s, %(avg_temperature_120m_24h)s,
                    %(daylight_hours)s, %(sunrise_iso)s, %(sunset_iso)s
                )
                ON CONFLICT (date) DO UPDATE SET
                    avg_temperature_2m_24h = EXCLUDED.avg_temperature_2m_24h,
                    avg_relative_humidity_2m_24h = EXCLUDED.avg_relative_humidity_2m_24h
            """, row)

##подтверждает изменения 
        conn.commit()
        print("Данные сохранены в PostgreSQL")
    except Exception as e:
        print(f"Ошибка PostgreSQL: {e}")
    finally:
        if conn:
            conn.close()

def main():
    args = parse_args()
    
##получаем данные
    if args.mode == 'api':
        api_data = fetch_weather_data(start_date=args.start_date, end_date=args.end_date)
        data = transform_data(api_data) if api_data else []
    elif args.mode == 'json':
        try:
            with open(args.json_file) as f:
                api_data = json.load(f)
            data = transform_data(api_data)
        except Exception as e:
            print(f"Ошибка загрузки JSON: {e}")
            data = []
    
## сохраняем данные
    if args.output in ('csv', 'both') and data:
        save_to_csv(data)
    if args.output in ('db', 'both') and data:
        save_to_postgres(data)

if __name__ == "__main__":
    main()
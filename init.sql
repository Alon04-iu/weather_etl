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
);
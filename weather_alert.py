# weather_alert.py
import os
import requests
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
import csv
from datetime import datetime

load_dotenv()

API_KEY = os.getenv("OWM_API_KEY")
CITY = os.getenv("CITY", "Hyderabad,IN")
EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_PASS = os.getenv("EMAIL_PASS")
EMAIL_TO = os.getenv("EMAIL_TO")

LOG_FILE = "logs/weather_log.csv"

def fetch_weather(api_key, city):
    # Using OpenWeatherMap current weather API (metric units)
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    # Extract useful fields
    temp = data["main"]["temp"]
    humidity = data["main"]["humidity"]
    weather_main = data["weather"][0]["main"]    # e.g., Rain, Clear, Clouds
    weather_desc = data["weather"][0]["description"]
    return {
        "temp": temp,
        "humidity": humidity,
        "main": weather_main,
        "description": weather_desc,
        "raw": data
    }

def send_email(subject, body, to_addr=EMAIL_TO):
    msg = EmailMessage()
    msg["From"] = EMAIL_FROM
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)
    # Using Gmail SMTP
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_FROM, EMAIL_PASS)
        smtp.send_message(msg)

def log_weather(city, record):
    # Ensure logs folder exists
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    exists = os.path.isfile(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["timestamp", "city", "temp_c", "humidity", "condition", "description"])
        writer.writerow([
            datetime.utcnow().isoformat(),
            city,
            record["temp"],
            record["humidity"],
            record["main"],
            record["description"]
        ])

def main():
    try:
        weather = fetch_weather(API_KEY, CITY)
        log_weather(CITY, weather)

        # Prepare daily summary
        subject = f"Weather Report for {CITY} - {datetime.now().date()}"
        body = (
            f"City: {CITY}\n"
            f"Temperature: {weather['temp']} °C\n"
            f"Humidity: {weather['humidity']} %\n"
            f"Condition: {weather['main']} ({weather['description']})\n\n"
            f"This is an automated message."
        )
        send_email(subject, body)  # daily report

        # Rain alert logic
        # If weather main says 'Rain' OR description contains 'rain' OR if precipitation fields exist
        rain_keywords = ["rain", "shower", "thunderstorm"]
        cond = weather["main"].lower() + " " + weather["description"].lower()
        if any(k in cond for k in rain_keywords):
            alert_sub = f"Rain Alert for {CITY} 🌧️"
            alert_body = (
                f"Rain expected in {CITY}.\n\n"
                f"Current Temp: {weather['temp']} °C\n"
                f"Humidity: {weather['humidity']} %\n"
                f"Condition: {weather['main']} - {weather['description']}\n\n"
                "Please carry umbrella / take precautions."
            )
            send_email(alert_sub, alert_body)
            print("Rain alert sent.")
        else:
            print("No rain detected.")

    except Exception as e:
        # Send error email (optional) or print
        print("Error:", e)
        try:
            send_email(f"Weather Script Error for {CITY}", str(e), to_addr=EMAIL_TO)
        except Exception:
            pass

if __name__ == "__main__":
    main()

import requests
import json
import time
import datetime
import os
from config import (
    NTFY_TOPIC, START_TIME, END_TIME, CHECK_INTERVAL_MINS,
    DEPARTURE_STATION, DESTINATION_STATION, NS_API_URL,
    NS_API_KEY, DEPARTURE_STATION_CODE, DESTINATION_STATION_CODE, TEST_MODE
)

# File paths for state management
# Using absolute paths or relative to the script location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLANS_FILE = os.path.join(BASE_DIR, "plans.json")
ALERTS_FILE = os.path.join(BASE_DIR, "alerts.json")

def send_notification(title, message):
    """Sends a notification to ntfy.sh."""
    try:
        requests.post(f"https://ntfy.sh/{NTFY_TOPIC}",
                      data=message.encode('utf-8'),
                      headers={"Title": title})
        print(f"Notification sent: {title}")
    except Exception as e:
        print(f"Error sending notification: {e}")

def load_json(path, default=None):
    if not os.path.exists(path):
        return default if default is not None else {}
    with open(path, 'r') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

def fetch_trips(now):
    """Fetches today's planned trips from the start of the window via the NS trip planner."""
    # The API returns nothing unless dateTime carries a UTC offset, so make it timezone-aware
    start = datetime.datetime(now.year, now.month, now.day, *START_TIME).astimezone()
    try:
        response = requests.get(NS_API_URL, timeout=10,
                                params={"fromStation": DEPARTURE_STATION_CODE,
                                        "toStation": DESTINATION_STATION_CODE,
                                        "dateTime": start.isoformat(timespec="seconds")},
                                headers={"Ocp-Apim-Subscription-Key": NS_API_KEY})
        response.raise_for_status()
        # shortcut: only the first page (~5 trips), enough for 06:30-08:00; page with scrollRequestForwardContext if the window grows
        return response.json().get('trips', [])
    except Exception as e:
        print(f"Error fetching trips: {e}")
        return []

def main():
    print(f"Starting train alert monitor for {DEPARTURE_STATION} -> {DESTINATION_STATION}")
    if not NS_API_KEY:
        print("Warning: NS_API_KEY not set; departures requests will be rejected.")
    
    while True:
        now = datetime.datetime.now()
        current_time = (now.hour, now.minute)

        # Check if we are in the active window
        if START_TIME <= current_time <= END_TIME:
            trips = fetch_trips(now)

            # Keep direct trains that leave within the window
            end = f"{END_TIME[0]:02d}:{END_TIME[1]:02d}"
            relevant_trains = []
            for trip in trips:
                legs = trip.get('legs', [])
                if trip.get('transfers') != 0 or not legs:
                    continue
                leg = legs[0]
                dep_time = leg.get('origin', {}).get('plannedDateTime', '')[11:16]
                if dep_time > end:
                    continue
                product = leg.get('product', {})
                relevant_trains.append({
                    'id': product.get('number'),
                    'time': dep_time,
                    'cancelled': trip.get('status') == 'CANCELLED' or leg.get('cancelled', False),
                    'name': f"{product.get('categoryCode', '')} {product.get('number', '')}".strip() or 'Train'
                })

            today = now.date().isoformat()
            plans = load_json(PLANS_FILE)
            if not isinstance(plans, dict):  # old list format from before the per-day baseline
                plans = {}

            # Baseline: first check of the day (not an exact minute, so a late start or restart still gets one)
            if plans.get('date') != today:
                save_json(ALERTS_FILE, [])  # new day: forget yesterday's alerts
                if relevant_trains:
                    summary = " Today's planned trains to " + DESTINATION_STATION + ":\n"
                    for t in relevant_trains:
                        summary += f"- {t['time']}: {t['name']} (ID: {t['id']})\n"

                    send_notification("Train Plan: " + DEPARTURE_STATION, summary)
                    save_json(PLANS_FILE, {'date': today, 'trains': relevant_trains})
                else:
                    print("No trains found for baseline; retrying next check.")

            # Monitoring: compare later checks against today's baseline
            else:
                alerts = load_json(ALERTS_FILE, [])

                if plans.get('trains'):
                    for plan in plans['trains']:
                        # Check if this planned train is now cancelled
                        # We match by ID
                        current_data = next((t for t in relevant_trains if t['id'] == plan['id']), None)

                        if current_data and current_data['cancelled']:
                            if plan['id'] not in alerts:
                                msg = f"⚠️ ALERT: Train {plan['id']} at {plan['time']} is CANCELLED."
                                send_notification("Train Cancellation", msg)
                                
                                # Update alerted list
                                alerts.append(plan['id'])
                                save_json(ALERTS_FILE, alerts)
                
            time.sleep(CHECK_INTERVAL_MINS * 60)

        else:
            # Not in window, sleep for 1 minute and check again
            time.sleep(60)

if __name__ == "__main__":
    main()

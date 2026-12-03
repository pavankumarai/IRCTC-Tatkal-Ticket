"""Rank the saved trip's trains and select the first with a confirmed berth."""
import argparse
import json
import time
import webbrowser
from datetime import date, datetime, time as clock_time, timedelta, timezone
from pathlib import Path

from tatkal_launcher import URL


IST = timezone(timedelta(hours=5, minutes=30))


def journey_date(value, today):
    relative = {"today": today, "tomorrow": today + timedelta(days=1)}
    value = value.strip().lower()
    day = relative[value] if value in relative else date.fromisoformat(value)
    if day < today:
        raise ValueError("Journey date has already passed in India.")
    return day


def opening_time(train, day, travel_class):
    opening_day = day - timedelta(days=train["boarding_days_after_origin"] + 1)
    return datetime.combine(opening_day, clock_time({"SL": 11, "3A": 10}[travel_class]), IST)


def priority(train, day):
    departure = datetime.combine(day, clock_time.fromisoformat(train["departure"]))
    arrival = datetime.combine(day + timedelta(days=train["arrival_days_later"]),
                               clock_time.fromisoformat(train["arrival"]))
    duration = arrival - departure
    if duration.total_seconds() <= 0 or train["distance_km"] <= 0:
        raise ValueError(f"Invalid schedule or distance for train {train['number']}")
    return train["distance_km"], duration, arrival, train["number"]


def select_train(trains, quota, travel_class):
    print(f"Check the displayed {quota} {travel_class} status on IRCTC.")
    for train in trains:
        while True:
            status = input(f"{train['number']} {train['name']} — confirmed berth available? "
                           "[yes/no/unknown/quit] ").strip().lower()
            if status == "yes":
                return train
            if status == "no":
                break
            if status in ("unknown", "quit"):
                return None
            print("Use yes for a confirmed berth, no for RAC, waitlist or sold out, "
                  "or unknown to stop until availability is verified.")
    return None


def wait_until(target):
    while (remaining := (target - datetime.now(IST)).total_seconds()) > 0:
        time.sleep(min(remaining, 30))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="Only display ranked trains")
    parser.add_argument("--date", help="Delhi boarding date: today, tomorrow, or YYYY-MM-DD (IST)")
    parser.add_argument("--class", dest="travel_class", type=str.upper, choices=["SL", "3A"])
    parser.add_argument("--quota", choices=["general", "tatkal"])
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument("--keep-tab", action="store_true", help="Use your already-open IRCTC tab and alert in this terminal at Tatkal opening")
    timing.add_argument("--prepare", action="store_true", help="Open a fresh IRCTC tab two minutes early and alert at opening")
    timing.add_argument("--wait", action="store_true", help="Open IRCTC at the first-ranked train's Tatkal opening")
    args = parser.parse_args()
    trip = json.loads(Path(__file__).with_name("delhi_to_secunderabad.json").read_text())
    travel_class = args.travel_class or trip["travel_class"]
    quota = args.quota or trip["quota"]
    if (args.wait or args.keep_tab or args.prepare) and (args.list or quota != "tatkal"):
        parser.error("Timed modes require Tatkal booking mode and cannot be combined with --list")
    try:
        value = args.date or input("Delhi boarding date (today, tomorrow, or YYYY-MM-DD): ")
        day = journey_date(value, datetime.now(IST).date())
    except (EOFError, ValueError) as error:
        parser.error(f"Provide a current or future boarding date using --date. {error}")
    running = [t for t in trip["scheduled_trains"] if day.isoweekday() in t["boarding_weekdays"]]
    ranked = sorted(running, key=lambda t: priority(t, day))
    if trip.get("preferred_train"):
        ranked.sort(key=lambda train: train["number"] != trip["preferred_train"])
    print(f"{trip['origin']} to {trip['destination']} on {day} "
          f"({travel_class}, {quota} quota)")
    for rank, train in enumerate(ranked, 1):
        distance, duration, arrival, _ = priority(train, day)
        hours, minutes = divmod(int(duration.total_seconds() // 60), 60)
        print(f"{rank}. {train['number']} {train['name']} | {distance} km | "
              f"{hours}h {minutes:02d}m | {train['station']} {train['departure']} "
              f"→ {trip['destination']} {arrival:%Y-%m-%d %H:%M} IST")
        if quota == "tatkal":
            opening = opening_time(train, day, travel_class)
            status = "opening time passed" if opening <= datetime.now(IST) else "upcoming"
            print(f"   Tatkal opening: {opening:%Y-%m-%d %H:%M} IST ({status})")
    if not ranked:
        print("No saved train is scheduled on this weekday.")
        return
    if args.list:
        return
    if args.prepare:
        opening = opening_time(ranked[0], day, travel_class)
        preparation = opening - timedelta(minutes=2)
        print(f"Opening a fresh IRCTC tab at {preparation:%Y-%m-%d %H:%M} IST "
              "or immediately if that time has passed.", flush=True)
        wait_until(preparation)
        if not webbrowser.open_new_tab(URL):
            print(f"Open IRCTC in your browser: {URL}", flush=True)
        print("Sign in and prepare your search in that tab. "
              f"Opening alert at {opening:%H:%M} IST.", flush=True)
        wait_until(opening)
    elif args.wait or args.keep_tab:
        opening = opening_time(ranked[0], day, travel_class)
        action = "Terminal alert" if args.keep_tab else "Browser launch"
        print(f"{action} scheduled for {opening:%Y-%m-%d %H:%M} IST, "
              "or immediately if already past. Keep the computer awake.", flush=True)
        wait_until(opening)
    if args.keep_tab or args.prepare:
        print("\aTatkal opening time has arrived. Continue in your existing IRCTC tab.", flush=True)
    elif not webbrowser.open_new_tab(URL):
        print(f"Open IRCTC in your browser: {URL}")
    try:
        selected = select_train(ranked, quota, travel_class)
    except EOFError:
        selected = None
    if selected:
        print(f"Selected {selected['number']} {selected['name']}. Choose the traveller from your Master List on IRCTC.")
        print(f"Review the fare and authorize payment with {trip['payment_preference']}.")
    else:
        print("No train selected.")


if __name__ == "__main__":
    main()

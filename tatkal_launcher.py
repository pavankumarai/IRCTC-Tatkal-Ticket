"""Open IRCTC's standard booking page and display your journey details."""
import argparse
import webbrowser
from datetime import date

URL = "https://www.irctc.co.in/nget/train-search"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="origin", metavar="STATION_CODE")
    parser.add_argument("--to", dest="destination", metavar="STATION_CODE")
    parser.add_argument("--date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--quota", choices=("general", "tatkal"), default="general")
    parser.add_argument("--class", dest="travel_class", metavar="CLASS")
    parser.add_argument("--train", metavar="TRAIN_NUMBER")
    args = parser.parse_args()
    print("Journey details to select on IRCTC:")
    for label, value in (
        ("From", args.origin), ("To", args.destination), ("Date", args.date),
        ("Train", args.train), ("Class", args.travel_class), ("Quota", args.quota),
    ):
        if value:
            print(f"  {label}: {str(value).upper()}")
    if not webbrowser.open_new_tab(URL):
        raise SystemExit(f"Open the standard booking page in your browser: {URL}")


if __name__ == "__main__":
    main()

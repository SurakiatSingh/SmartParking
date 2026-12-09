import csv
import os
from datetime import datetime
LOG_FILE = "parkinglog.csv"
_last = None
def log_state(slots, path=LOG_FILE):
    global _last
    slots = [int(x) for x in slots]
    if slots == _last:
        return
    _last = slots
    new_file = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp"] + [f"s{i+1}" for i in range(len(slots))])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S")] + slots)
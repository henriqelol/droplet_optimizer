import statistics
import time


def ts_now():
    return int(time.time())

def stats_for_values(values):
    if not values:
        return {"avg": None, "max": None, "count": 0}
    return {"avg": statistics.mean(values), "max": max(values), "count": len(values)}

def detect_peak_constancy(values, peak):
    if not values or peak is None:
        return False
    threshold = 0.8 * peak
    count_high = sum(1 for v in values if v >= threshold)
    return (count_high / len(values)) >= 0.10

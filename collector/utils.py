import statistics
import time


def ts_now():
    return int(time.time())


def stats_for_values(values):
    if not values:
        return {"avg": None, "max": None, "count": 0, "values": []}
    return {"avg": statistics.mean(values), "max": max(values), "count": len(values), "values": list(values)}


def detect_peak_constancy(values, peak):
    if not values or peak is None:
        return False
    threshold = 0.8 * peak
    count_high = sum(1 for v in values if v >= threshold)
    return (count_high / len(values)) >= 0.10


def cpu_percent_series(series):
    """
    Converte a métrica `cpu` da DigitalOcean em % de uso por intervalo.

    A API devolve uma série por modo (idle, user, system, ...) com os segundos de CPU
    acumulados desde o boot. O uso entre duas amostras é a parcela do tempo total que
    não foi `idle`. Intervalos com contador zerado (reboot) são descartados.
    """
    totals = {}
    idle = {}
    for s in series:
        mode = s["labels"].get("mode")
        for ts, v in s["points"]:
            totals[ts] = totals.get(ts, 0.0) + v
            if mode == "idle":
                idle[ts] = v

    timestamps = sorted(ts for ts in totals if ts in idle)
    percents = []
    for prev, cur in zip(timestamps, timestamps[1:]):
        delta_total = totals[cur] - totals[prev]
        delta_idle = idle[cur] - idle[prev]
        if delta_total <= 0 or delta_idle < 0:
            continue
        percents.append(max(0.0, min(100.0, (delta_total - delta_idle) / delta_total * 100.0)))
    return percents


def _points_by_ts(series):
    return {ts: v for s in series for ts, v in s["points"]}


def memory_percent_series(total_series, available_series):
    """% de memória usada por amostra: (total - disponível) / total."""
    total = _points_by_ts(total_series)
    available = _points_by_ts(available_series)
    return [
        (total[ts] - available[ts]) / total[ts] * 100.0
        for ts in sorted(total)
        if ts in available and total[ts] > 0
    ]


def filesystem_used_percent(size_series, free_series, mountpoint="/"):
    """
    % de disco usado na amostra mais recente do ponto de montagem informado.
    Retorna None se não houver dados.
    """

    def pick(series):
        chosen = [s for s in series if s["labels"].get("mountpoint") == mountpoint]
        return _points_by_ts(chosen or series[:1])

    size = pick(size_series)
    free = pick(free_series)
    common = sorted(ts for ts in size if ts in free and size[ts] > 0)
    if not common:
        return None
    last = common[-1]
    return (size[last] - free[last]) / size[last] * 100.0

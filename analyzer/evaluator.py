from collector import do_api_metrics as metrics
from collector.utils import ts_now, stats_for_values, detect_peak_constancy
from logger import get_logger

PERIODS = {
    "24h": 24 * 3600,
    "7d": 7 * 24 * 3600,
    "14d": 14 * 24 * 3600
}

logger = get_logger(__name__)

def evaluate_droplet(droplet):
    logger.debug(f"Iniciando avaliação do droplet {droplet.get('id')} ({droplet.get('name')})")
    host_id = droplet["id"]
    vcpus = droplet.get("vcpus") or 1
    results = {}
    now = ts_now()
    for period_name, seconds in PERIODS.items():
        start = now - seconds
        end = now
        period_res = {}
        for metric in ["cpu", "memory_total", "memory_free", "filesystem_size", "filesystem_free", "bandwidth"]:
            values = metrics.metric_query(host_id, metric, start, end)
            s = stats_for_values(values)
            s["peak_constant"] = detect_peak_constancy(values, s.get("max"))
            period_res[metric] = s
        # calcular memória usada %
        mt = period_res.get("memory_total", {})
        mf = period_res.get("memory_free", {})
        if mt.get("avg") and mf.get("avg"):
            used_avg = (mt["avg"] - mf["avg"]) / mt["avg"] * 100.0
            used_max = (mt["max"] - mf["max"]) / mt["max"] * 100.0 if mt.get("max") and mf.get("max") else None
        else:
            used_avg = None
            used_max = None
        period_res["memory_used_percent"] = {"avg": used_avg, "max": used_max}
        results[period_name] = period_res
        logger.debug(f"Período {period_name} avaliado")
    logger.info(f"Avaliação concluída para droplet {host_id}")
    return results

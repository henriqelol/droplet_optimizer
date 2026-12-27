from collector import do_api_metrics as metrics
from collector.utils import (
    cpu_percent_series,
    detect_peak_constancy,
    filesystem_used_percent,
    memory_percent_series,
    stats_for_values,
    ts_now,
)
from logger import get_logger

PERIODS = {
    "24h": 24 * 3600,
    "7d": 7 * 24 * 3600,
    "14d": 14 * 24 * 3600,
}

logger = get_logger(__name__)


def _stats(values):
    s = stats_for_values(values)
    s["peak_constant"] = detect_peak_constancy(values, s.get("max"))
    return s


def evaluate_droplet(droplet):
    logger.debug(f"Iniciando avaliação do droplet {droplet.get('id')} ({droplet.get('name')})")
    host_id = droplet["id"]
    results = {}
    now = ts_now()
    for period_name, seconds in PERIODS.items():
        start = now - seconds
        end = now

        def series(metric):
            return metrics.metric_series(host_id, metric, start, end)

        cpu = cpu_percent_series(series("cpu"))

        # memory_available desconta cache e buffers; memory_free superestima o uso
        mem_total = series("memory_total")
        mem_available = series("memory_available") or series("memory_free")
        memory = memory_percent_series(mem_total, mem_available)

        disk = filesystem_used_percent(series("filesystem_size"), series("filesystem_free"))

        bandwidth = metrics.metric_query(host_id, "bandwidth", start, end)

        results[period_name] = {
            "cpu_percent": _stats(cpu),
            "memory_used_percent": _stats(memory),
            "disk_used_percent": disk,
            "bandwidth": _stats(bandwidth),
        }
        logger.debug(f"Período {period_name} avaliado")
    logger.info(f"Avaliação concluída para droplet {host_id}")
    return results

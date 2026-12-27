import requests

from logger import get_logger

API_BASE = "https://api.digitalocean.com/v2"
HEADERS = None

logger = get_logger(__name__)

def set_token(token):
    global HEADERS
    HEADERS = {"Authorization": f"Bearer {token}"}

def metric_query(host_id, metric, start_ts, end_ts, extra_params=None):
    logger.info(f"Consultando métrica '{metric}' para droplet {host_id} de {start_ts} até {end_ts}")
    try:
        params = {"host_id": host_id, "start": int(start_ts), "end": int(end_ts)}
        if extra_params:
            params.update(extra_params)
        path = f"{API_BASE}/monitoring/metrics/droplet/{metric}"
        if metric == "bandwidth":
            logger.warning(
                "Para métricas de bandwidth, 'interface' e 'direction' são obrigatórios. "
                "Usando padrão 'public'/'inbound'."
            )
            params.update({"interface": "public", "direction": "inbound"})
        r = requests.get(path, headers=HEADERS, params=params, timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"Erro ao consultar métrica '{metric}': {e}")
        return []
    data = r.json().get("data", {})
    values = []
    for series in data.get("result", []):
        for ts, v in series.get("values", []):
            try:
                values.append(float(v))
            except Exception:
                logger.warning(f"Valor inválido encontrado: {v}")
    logger.info(f"Retornou {len(values)} pontos de dados")
    return values

import os

import requests

from logger import get_logger

logger = get_logger(__name__)

API_BASE = "https://api.digitalocean.com/v2"
TOKEN = os.getenv("DIGITALOCEAN_TOKEN")
HEADERS = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else None

def list_all_droplets():
    logger.info("Iniciando listagem de droplets")
    droplets = []
    page = 1
    per_page = 50
    while True:
        try:
            r = requests.get(f"{API_BASE}/droplets", headers=HEADERS, params={"page": page, "per_page": per_page})
            r.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"Falha ao listar droplets: {e}")
            break
        data = r.json()
        droplets.extend(data.get("droplets", []))
        logger.info(f"Página {page}: {len(droplets)} droplets encontrados")
        if data.get("links", {}).get("pages", {}).get("next"):
            page += 1
        else:
            break
    logger.info(f"Total de droplets coletados: {len(droplets)}")
    return droplets

import os

from analyzer import evaluator, recommendation
from collector import do_api_droplets, do_api_metrics
from logger import get_logger
from report import report_generator

logger = get_logger(__name__)

def main():
    logger.info("Iniciando Processo")
    token = os.getenv("DIGITALOCEAN_TOKEN")
    if not token:
        logger.error("DIGITALOCEAN_TOKEN não definido")
        raise SystemExit("DIGITALOCEAN_TOKEN missing")
    do_api_metrics.set_token(token)
    droplets = do_api_droplets.list_all_droplets()
    results = {}
    for d in droplets:
        droplet_id = d["id"]
        info = {
            "name": d["name"],
            "region": d.get("region", {}).get("slug"),
            "size_slug": d.get("size_slug"),
            "vcpus": d.get("vcpus"),
            "memory": d.get("memory"),
            "disk": d.get("disk")
        }
        evals = evaluator.evaluate_droplet(d)
        decision = recommendation.decide_resize(d, evals)
        results[droplet_id] = {"info": info, "evaluations": evals, "decision": decision}

    report_generator.generate_reports(results)
    logger.info("Processo concluído para todos os droplets")

if __name__ == "__main__":
    main()

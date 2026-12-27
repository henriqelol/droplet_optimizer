from datetime import datetime
from pathlib import Path

from logger import get_logger

logger = get_logger(__name__)

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True, parents=True)

def generate_reports(results):
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    md_path = REPORT_DIR / f"report_droplets_{ts}.md"
    logger.info(f"Gerando relatório {md_path}")

    with open(md_path, "w") as f:
        f.write(f"# Relatório de Droplets — {datetime.utcnow().isoformat()} (UTC)\n\n")

        for droplet_id, data in results.items():
            info = data["info"]
            decision = data["decision"]
            disk_rec = decision.get("disk_recommendation", {})

            f.write(f"## Droplet: {info.get('name')} ({droplet_id})\n")
            f.write(f"- Region: {info.get('region')}\n")
            f.write(
                f"- Size: {info.get('size_slug')} | vCPUs: {info.get('vcpus')} | "
                f"Memory: {info.get('memory')} MB | Disk: {info.get('disk')} GB\n"
            )
            f.write(f"- Recommendation: {'YES' if decision['recommend'] else 'NO'}\n")

            # Razão e sugestão principal
            f.write(f"  - Reason: {decision['reason']}\n")
            if decision['recommend'] and decision.get("suggested"):
                suggested = decision["suggested"]
                f.write(
                    f"  - Suggested: vCPUs={suggested.get('vcpus')}, "
                    f"MemoryMB={suggested.get('memory_mb')}\n"
                )

            # Adiciona informação de disco se existir recomendação
            if disk_rec:
                f.write(
                    f"  - Disk Suggestion: {disk_rec.get('action', '').capitalize()} "
                    f"para {disk_rec.get('suggested_gb', 'N/A')} GB "
                    f"({disk_rec.get('reason', '').lower()})\n"
                )
                note = disk_rec.get("note")
                if note:
                    f.write(f"    - Note: {note}\n")

            f.write("\n")

    print(f"✅ Relatório gerado em: {md_path}")
    logger.info("Relatório gerado com sucesso")

import sys

from logger import get_logger

logger = get_logger(__name__)

def peak_analysis(values, threshold=85, min_fraction=0.2):
    """
    Analisa se há pico constante ou isolado.
    """
    if not values:
        return False, False, 0

    above = [v for v in values if v > threshold]
    max_val = max(values)
    frac = len(above) / len(values)

    constante = frac >= min_fraction
    isolado = 0 < frac < min_fraction
    return constante, isolado, max_val


def evaluate_disk_size(total_gb, used_percent):
    """
    Sugere tamanho ideal de disco com base no uso atual.
    - Mantém pelo menos 3× o espaço usado.
    - Mínimo de 20 GB por segurança.
    """
    if total_gb is None or used_percent is None:
        return {
            "action": "unknown",
            "reason": "Métricas de disco indisponíveis",
            "suggested_gb": None,
            "note": "Não foi possível calcular recomendação de disco"
        }

    used_gb = (used_percent / 100) * total_gb
    suggested_gb = max(20, round(used_gb * 3, 1))

    if used_percent < 20:
        return {
            "action": "reduce",
            "reason": f"Uso de disco baixo ({used_percent:.2f}%)",
            "suggested_gb": suggested_gb,
            "note": (
                "DigitalOcean não permite reduzir discos diretamente; "
                f"crie novo droplet via snapshot com ~{suggested_gb} GB."
            )
        }
    elif used_percent > 80:
        return {
            "action": "increase",
            "reason": f"Uso de disco alto ({used_percent:.2f}%)",
            "suggested_gb": suggested_gb,
            "note": "Considere aumentar o disco ou redistribuir dados."
        }
    else:
        return {
            "action": "keep",
            "reason": f"Uso de disco adequado ({used_percent:.2f}%)",
            "suggested_gb": total_gb,
            "note": "Sem necessidade de ajuste de disco."
        }


def ask_disk_used_percent(droplet_id, name):
    """
    Fallback quando a API não traz métricas de disco (agente desativado):
    pergunta no terminal; fora de um terminal interativo, devolve None.
    """
    if not sys.stdin.isatty():
        logger.warning(f"Sem métrica de disco para o droplet {droplet_id}; recomendação de disco ignorada")
        return None
    while True:
        try:
            value = float(
                input(
                    f"Sem métrica de disco para o droplet {droplet_id} ('{name}'). "
                    "Qual a porcentagem de disco utilizada? "
                )
            )
        except ValueError:
            print("⚠️  Valor inválido. Digite um número decimal, ex: 6.54")
            continue
        if 0 <= value <= 100:
            return value
        print("⚠️  Informe um valor entre 0 e 100.")


def decide_resize(droplet, evals):
    """
    Decide se deve fazer resize do droplet com base nas métricas.
    """
    droplet_id = droplet.get("id")
    name = droplet.get("name")
    vcpus = droplet.get("vcpus") or 1
    memory_mb = droplet.get("memory")
    size_slug = droplet.get("size_slug")
    disk_total_gb = droplet.get("disk")  # geralmente vem do objeto droplet

    # Métricas — 14 dias
    cpu_values = evals["14d"]["cpu_percent"].get("values", [])
    mem_percent_values = evals["14d"]["memory_used_percent"].get("values", [])
    disk_used_percent = evals["24h"].get("disk_used_percent")
    if disk_used_percent is None:
        disk_used_percent = ask_disk_used_percent(droplet_id, name)

    recommend = False
    reason = []
    suggested = None

    if not cpu_values:
        reason.append("Sem métricas de CPU no período — verifique o agente de monitoramento")
    else:
        cpu_const, cpu_iso, cpu_max = peak_analysis(cpu_values)
        mem_const, mem_iso, _ = peak_analysis(mem_percent_values, threshold=85)

        # --- CPU e Memória ---
        if cpu_max < 30 and (not mem_percent_values or max(mem_percent_values) < 50):
            recommend = True
            reason.append("Uso baixo de CPU e memória — possível redução de tamanho")
            suggested = {
                "vcpus": max(1, vcpus // 2),
                "memory_mb": max(512, memory_mb // 2) if memory_mb else None,
            }

        if cpu_const or mem_const:
            recommend = True
            reason.append(f"Pico constante de CPU ou memória detectado (CPU pico: {cpu_max:.1f}%)")
            suggested = {
                "vcpus": min(16, vcpus * 2),
                "memory_mb": min(65536, memory_mb * 2) if memory_mb else None,
            }

        if cpu_iso and not cpu_const:
            reason.append(f"Pico isolado de CPU ({cpu_max:.1f}%) — não altera tamanho")
        if mem_iso and not mem_const:
            reason.append("Pico isolado de memória — não altera tamanho")

        if not recommend:
            reason.append("Uso dentro de limites normais — manutenção recomendada")

    # --- Disco ---
    disk_eval = evaluate_disk_size(disk_total_gb, disk_used_percent)

    logger.info(
        f"Decisão droplet {droplet_id}: "
        f"{'RESIZE' if recommend else 'MANUTENÇÃO'} | Disco: {disk_eval['action'].upper()}"
    )

    return {
        "recommend": recommend,
        "reason": "; ".join(reason),
        "suggested": suggested,
        "disk_recommendation": disk_eval,
        "current_size": size_slug
    }

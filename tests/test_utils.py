import pytest

from collector.utils import (
    cpu_percent_series,
    filesystem_used_percent,
    memory_percent_series,
    stats_for_values,
)


def serie(points, **labels):
    return {"labels": labels, "points": points}


def test_stats_inclui_os_valores():
    s = stats_for_values([10.0, 20.0])
    assert s["values"] == [10.0, 20.0]
    assert s["max"] == 20.0
    assert s["avg"] == 15.0


def test_stats_vazio():
    assert stats_for_values([]) == {"avg": None, "max": None, "count": 0, "values": []}


def test_cpu_percent_a_partir_dos_contadores_acumulados():
    # Em 120 s de CPU: 90 s idle e 30 s user → 25% de uso
    series = [
        serie([(0, 1000.0), (120, 1090.0)], mode="idle"),
        serie([(0, 500.0), (120, 530.0)], mode="user"),
    ]
    assert cpu_percent_series(series) == [pytest.approx(25.0)]


def test_cpu_percent_ignora_reset_de_contador():
    series = [
        serie([(0, 1000.0), (120, 5.0), (240, 95.0)], mode="idle"),
        serie([(0, 500.0), (120, 1.0), (240, 31.0)], mode="user"),
    ]
    # o intervalo 0→120 (reboot) é descartado; 120→240: 90 idle de 120 → 25%
    assert cpu_percent_series(series) == [pytest.approx(25.0)]


def test_cpu_percent_sem_dados():
    assert cpu_percent_series([]) == []


def test_memoria_usada_por_amostra():
    total = [serie([(0, 8000.0), (120, 8000.0)])]
    disponivel = [serie([(0, 6000.0), (120, 2000.0)])]
    assert memory_percent_series(total, disponivel) == [pytest.approx(25.0), pytest.approx(75.0)]


def test_disco_usa_a_raiz_e_a_amostra_mais_recente():
    size = [
        serie([(0, 100.0), (120, 100.0)], mountpoint="/"),
        serie([(0, 500.0), (120, 500.0)], mountpoint="/mnt/volume"),
    ]
    free = [
        serie([(0, 90.0), (120, 40.0)], mountpoint="/"),
        serie([(0, 500.0), (120, 500.0)], mountpoint="/mnt/volume"),
    ]
    assert filesystem_used_percent(size, free) == pytest.approx(60.0)


def test_disco_sem_dados():
    assert filesystem_used_percent([], []) is None

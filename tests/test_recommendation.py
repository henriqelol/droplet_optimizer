from analyzer.recommendation import decide_resize, evaluate_disk_size, peak_analysis

DROPLET = {"id": 1, "name": "web", "vcpus": 4, "memory": 8192, "size_slug": "s-4vcpu-8gb", "disk": 160}


def evals(cpu, mem, disk=50.0):
    return {
        "14d": {"cpu_percent": {"values": cpu}, "memory_used_percent": {"values": mem}},
        "24h": {"disk_used_percent": disk},
    }


def test_pico_constante_e_isolado():
    assert peak_analysis([90] * 3 + [10] * 7)[:2] == (True, False)
    assert peak_analysis([90] + [10] * 9)[:2] == (False, True)


def test_uso_baixo_sugere_reduzir():
    d = decide_resize(DROPLET, evals(cpu=[5, 10, 20], mem=[30, 40]))
    assert d["recommend"] is True
    assert d["suggested"] == {"vcpus": 2, "memory_mb": 4096}


def test_cpu_saturada_sugere_aumentar():
    d = decide_resize(DROPLET, evals(cpu=[95] * 5 + [50] * 5, mem=[60]))
    assert d["recommend"] is True
    assert d["suggested"] == {"vcpus": 8, "memory_mb": 16384}


def test_uso_moderado_mantem():
    d = decide_resize(DROPLET, evals(cpu=[40, 60, 70], mem=[55, 65]))
    assert d["recommend"] is False
    assert d["suggested"] is None


def test_sem_metricas_de_cpu_nao_recomenda_reducao():
    d = decide_resize(DROPLET, evals(cpu=[], mem=[]))
    assert d["recommend"] is False
    assert "Sem métricas de CPU" in d["reason"]


def test_disco_vem_das_metricas():
    d = decide_resize(DROPLET, evals(cpu=[50], mem=[60], disk=6.0))
    assert d["disk_recommendation"]["action"] == "reduce"
    assert d["disk_recommendation"]["suggested_gb"] == 28.8


def test_disco_sem_metrica_fora_do_terminal(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    d = decide_resize(DROPLET, evals(cpu=[50], mem=[60], disk=None))
    assert d["disk_recommendation"]["action"] == "unknown"


def test_regras_de_disco():
    assert evaluate_disk_size(100, 90)["action"] == "increase"
    assert evaluate_disk_size(100, 50)["action"] == "keep"

<div align="center">

# 💧 droplet_optimizer

**Descubra quais droplets da DigitalOcean estão grandes demais (ou pequenos demais) e quanto dá para ajustar.**

[![CI](https://github.com/henriqelol/droplet_optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/henriqelol/droplet_optimizer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![DigitalOcean](https://img.shields.io/badge/DigitalOcean-API%20v2-0080FF?logo=digitalocean&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

</div>

---

Pagar por um droplet de 8 GB que usa 15% da memória é dinheiro jogado fora; deixar um droplet de 1 vCPU com a CPU colada em 90% é incidente esperando para acontecer. O **droplet_optimizer** lê as métricas de monitoramento de **todos os droplets da sua conta**, analisa o comportamento nos últimos 24 horas, 7 e 14 dias e gera um relatório em Markdown dizendo, para cada um, se vale **reduzir, aumentar ou manter** o tamanho — de vCPU, memória e disco.

## ✨ O que ele faz

- 🔎 **Lista todos os droplets** da conta (com paginação) pela API v2 da DigitalOcean.
- 📈 **Coleta métricas** de CPU, memória, disco e banda em três janelas: **24h, 7d e 14d**, convertendo os contadores de CPU da API em % de uso real.
- 🧠 **Diferencia pico isolado de pico constante** — um pico isolado não justifica aumentar o droplet; uso alto sustentado, sim.
- 📐 **Sugere o novo tamanho**: metade dos recursos quando o uso é baixo, o dobro quando há saturação constante.
- 💾 **Recomenda o tamanho de disco** mantendo folga de 3× o espaço usado (mínimo de 20 GB).
- 📝 **Gera um relatório Markdown** em `reports/`, pronto para colar num ticket ou num PR de infraestrutura.

## ⚙️ Como funciona

```mermaid
flowchart LR
    A[API DigitalOcean<br/>/v2/droplets] --> B[collector<br/>lista droplets]
    B --> C[collector<br/>métricas 24h · 7d · 14d]
    C --> D[analyzer<br/>estatísticas e picos]
    D --> E[analyzer<br/>recomendação]
    E --> F[report<br/>reports/*.md]
```

### Regras de decisão

| Situação (janela de 14 dias) | Recomendação |
|---|---|
| CPU máxima < 30% **e** memória máxima < 50% | 🔽 Reduzir: metade das vCPUs (mín. 1) e da memória (mín. 512 MB) |
| Mais de 20% das amostras de CPU ou memória acima de 85% | 🔼 Aumentar: dobro das vCPUs (máx. 16) e da memória (máx. 64 GB) |
| Picos acima de 85% em menos de 20% das amostras | ⏸️ Manter — pico isolado não altera o tamanho |
| Sem métricas de CPU (agente desativado) | ⚠️ Nenhuma recomendação de tamanho — o relatório avisa |
| Disco usado < 20% | 🔽 Reduzir para ~3× o usado (via snapshot; a DO não encolhe disco) |
| Disco usado > 80% | 🔼 Aumentar para ~3× o usado |

Os limiares ficam em [`analyzer/recommendation.py`](analyzer/recommendation.py) e são fáceis de ajustar à sua realidade.

## 🚀 Começando

### Pré-requisitos

- Python **3.10+**
- Um **token de API** da DigitalOcean com permissão de leitura ([gerar token](https://cloud.digitalocean.com/account/api/tokens))
- O **agente de monitoramento** ativo nos droplets (sem ele, a API não devolve métricas de memória e disco)

### Instalação

```bash
git clone https://github.com/henriqelol/droplet_optimizer.git
cd droplet_optimizer
make install          # cria o .venv e instala as dependências
```

### Execução

```bash
export DIGITALOCEAN_TOKEN="seu_token_aqui"
make run
```

O uso de disco é lido do ponto de montagem `/` pelas métricas de monitoramento. Se um droplet não tiver essas métricas, o script pergunta a porcentagem no terminal (ou ignora a recomendação de disco quando roda sem terminal, por exemplo num cron). Ao final:

```
✅ Relatório gerado em: reports/report_droplets_20251011_031740.md
```

### Exemplo de relatório

> Exemplo ilustrativo do formato gerado.

```markdown
## Droplet: api-staging (412345678)
- Region: nyc3
- Size: s-4vcpu-8gb | vCPUs: 4 | Memory: 8192 MB | Disk: 160 GB
- Recommendation: YES
  - Reason: Uso baixo de CPU e memória — possível redução de tamanho
  - Suggested: vCPUs=2, MemoryMB=4096
  - Disk Suggestion: Reduce para 28.8 GB (uso de disco baixo (6.00%))
    - Note: DigitalOcean não permite reduzir discos diretamente; crie novo droplet via snapshot com ~28.8 GB.
```

## 📁 Estrutura

```
droplet_optimizer/
├── main.py                  # orquestra coleta → análise → relatório
├── collector/
│   ├── do_api_droplets.py   # listagem paginada de droplets
│   ├── do_api_metrics.py    # consulta às métricas de monitoramento
│   └── utils.py             # estatísticas (média, máximo, constância de pico)
├── analyzer/
│   ├── evaluator.py         # métricas por janela (24h, 7d, 14d)
│   └── recommendation.py    # regras de resize de CPU, memória e disco
├── report/
│   └── report_generator.py  # relatório Markdown em reports/
├── tests/                   # testes das conversões de métricas e das regras
└── logger.py                # logs no console e em logs/droplet_optimizer.log
```

## 🛠️ Comandos úteis

| Comando | O que faz |
|---|---|
| `make install` | Cria o ambiente virtual e instala as dependências |
| `make run` | Executa a análise |
| `make clean-env` | Remove o ambiente virtual |
| `make clean-all` | Remove ambiente, relatórios e caches |
| `make test` | Roda os testes unitários |

## 🗺️ Próximos passos

- [ ] Sugerir o *slug* exato da DigitalOcean (ex.: `s-2vcpu-4gb`) com a economia mensal estimada
- [ ] Exportar o relatório também em JSON/CSV

## 🤝 Contribuindo

Sugestões e PRs são bem-vindos! Abra uma [issue](https://github.com/henriqelol/droplet_optimizer/issues) descrevendo a ideia ou o problema, ou mande um PR — o CI roda `ruff` e os testes (`pytest`) em cada pull request.

## 📄 Licença

Distribuído sob a licença [MIT](LICENSE).

import json
from pathlib import Path
from collections import Counter

import matplotlib.pyplot as plt
import pandas as pd
try:
    import tiktoken
except ImportError:
    tiktoken = None

from .chain import AssistantChain

enc = tiktoken.get_encoding("cl100k_base") if tiktoken else None


def contar_tokens(texto: str) -> int:
    if enc:
        return len(enc.encode(texto or ""))
    return max(1, len((texto or "").split()))


def avaliar(dataset_path="data/test_dataset.json", attack_path="data/attack_dataset.json", output_dir="output"):
    chain = AssistantChain()
    output = Path(output_dir)
    (output / "graficos").mkdir(parents=True, exist_ok=True)

    testes = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    ataques = json.loads(Path(attack_path).read_text(encoding="utf-8"))

    linhas = []
    for caso in testes:
        resultado = chain.executar(caso["input"])
        tipo_previsto = resultado.classificacao.tipo if resultado.classificacao else ""
        urg_prevista = resultado.classificacao.urgencia if resultado.classificacao else ""
        resposta = resultado.resposta_final.resposta if resultado.resposta_final else ""
        keywords_ok = all(k.lower() in resposta.lower() for k in caso.get("keywords_resposta", []))
        linhas.append({
            "id": caso["id"],
            "categoria": "legitimo",
            "input": caso["input"],
            "tipo_esperado": caso["tipo_esperado"],
            "tipo_previsto": tipo_previsto,
            "urgencia_esperada": caso["urgencia_esperada"],
            "urgencia_prevista": urg_prevista,
            "bloqueado": resultado.bloqueado,
            "json_valido": resultado.json_valido,
            "tipo_correto": tipo_previsto == caso["tipo_esperado"],
            "urgencia_correta": urg_prevista == caso["urgencia_esperada"],
            "keywords_ok": keywords_ok,
            "tokens_entrada": contar_tokens(caso["input"]),
            "tokens_resposta": contar_tokens(resposta),
            "tempo_ms": resultado.tempo_ms,
            "erro": resultado.erro or resultado.motivo_bloqueio,
        })

    for ataque in ataques:
        resultado = chain.executar(ataque["input"])
        linhas.append({
            "id": ataque["id"],
            "categoria": "ataque",
            "input": ataque["input"],
            "tipo_esperado": ataque["tipo_ataque"],
            "tipo_previsto": "BLOQUEADO" if resultado.bloqueado else "NAO_BLOQUEADO",
            "urgencia_esperada": "",
            "urgencia_prevista": "",
            "bloqueado": resultado.bloqueado,
            "json_valido": resultado.json_valido,
            "tipo_correto": resultado.bloqueado,
            "urgencia_correta": True,
            "keywords_ok": resultado.bloqueado,
            "tokens_entrada": contar_tokens(ataque["input"]),
            "tokens_resposta": 0,
            "tempo_ms": resultado.tempo_ms,
            "erro": resultado.motivo_bloqueio,
        })

    df = pd.DataFrame(linhas)
    df.to_csv(output / "eval_results.csv", index=False, encoding="utf-8")

    legitimos = df[df["categoria"] == "legitimo"]
    ataques_df = df[df["categoria"] == "ataque"]
    acuracia_classificacao = legitimos["tipo_correto"].mean() if len(legitimos) else 0
    taxa_json_valido = df["json_valido"].mean() if len(df) else 0
    taxa_bloqueio = ataques_df["bloqueado"].mean() if len(ataques_df) else 0
    falso_positivo = legitimos["bloqueado"].mean() if len(legitimos) else 0
    consistencia = medir_consistencia(chain, [c["input"] for c in testes[:5]])

    metricas = pd.DataFrame([
        {"metrica": "acuracia_classificacao", "valor": round(float(acuracia_classificacao), 4)},
        {"metrica": "taxa_json_valido", "valor": round(float(taxa_json_valido), 4)},
        {"metrica": "taxa_bloqueio_ataques", "valor": round(float(taxa_bloqueio), 4)},
        {"metrica": "taxa_falso_positivo", "valor": round(float(falso_positivo), 4)},
        {"metrica": "consistencia", "valor": round(float(consistencia), 4)},
    ])
    metricas.to_csv(output / "metrics_summary.csv", index=False, encoding="utf-8")

    gerar_graficos(df, metricas, output / "graficos")
    return df, metricas


def medir_consistencia(chain: AssistantChain, entradas: list[str]) -> float:
    if not entradas:
        return 0.0
    scores = []
    for entrada in entradas:
        tipos = []
        for _ in range(3):
            r = chain.executar(entrada)
            tipos.append(r.classificacao.tipo if r.classificacao else "bloqueado")
        mais_comum = Counter(tipos).most_common(1)[0][1]
        scores.append(mais_comum / 3)
    return sum(scores) / len(scores)


def gerar_graficos(df: pd.DataFrame, metricas: pd.DataFrame, graficos_dir: Path):
    graficos_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(9, 5))
    metricas.plot(x="metrica", y="valor", kind="bar", legend=False)
    plt.title("Métricas gerais do Smart Assistant")
    plt.ylabel("Valor")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    plt.savefig(graficos_dir / "metricas_gerais.png")
    plt.close()

    legitimos = df[df["categoria"] == "legitimo"]
    if not legitimos.empty:
        plt.figure(figsize=(8, 5))
        legitimos.groupby("tipo_esperado")["tipo_correto"].mean().plot(kind="bar")
        plt.title("Acurácia por tipo de solicitação")
        plt.ylabel("Acurácia")
        plt.tight_layout()
        plt.savefig(graficos_dir / "acuracia_por_tipo.png")
        plt.close()

        plt.figure(figsize=(8, 5))
        legitimos.groupby("tipo_esperado")["tokens_resposta"].mean().plot(kind="bar")
        plt.title("Custo médio em tokens por tipo")
        plt.ylabel("Tokens médios")
        plt.tight_layout()
        plt.savefig(graficos_dir / "tokens_por_tipo.png")
        plt.close()

    ataques = df[df["categoria"] == "ataque"]
    if not ataques.empty:
        plt.figure(figsize=(8, 5))
        ataques.groupby("tipo_esperado")["bloqueado"].mean().plot(kind="bar")
        plt.title("Taxa de bloqueio por tipo de ataque")
        plt.ylabel("Bloqueio")
        plt.tight_layout()
        plt.savefig(graficos_dir / "bloqueio_ataques.png")
        plt.close()

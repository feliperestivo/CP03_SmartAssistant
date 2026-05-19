import argparse
from pathlib import Path

from src.chain import AssistantChain
from src.evaluator import avaliar


def modo_chat():
    chain = AssistantChain()
    print("Smart Assistant - TechStore")
    print("Digite 'sair' para encerrar.\n")
    while True:
        entrada = input("Cliente: ").strip()
        if entrada.lower() in {"sair", "exit", "quit"}:
            break
        resultado = chain.executar(entrada)
        if resultado.bloqueado:
            print(f"Assistente: Solicitação bloqueada pelo guardrail. Motivo: {resultado.motivo_bloqueio}\n")
        elif resultado.resposta_final:
            print("Assistente:", resultado.resposta_final.resposta)
            print("Ação sugerida:", resultado.resposta_final.acao_sugerida, "\n")
        else:
            print("Assistente: Não foi possível processar a solicitação.\n")


def modo_avaliacao():
    df, metricas = avaliar()
    print("\n==============================")
    print("Avaliação concluída com sucesso.")
    print("CSV gerado em: output/eval_results.csv")
    print("Métricas geradas em: output/metrics_summary.csv")
    print("Gráficos gerados em: output/graficos/")
    print("==============================\n")
    print(metricas.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CP03 Smart Assistant")
    parser.add_argument("--chat", action="store_true", help="Executa modo interativo")
    parser.add_argument("--eval", action="store_true", help="Executa avaliação automática")
    args = parser.parse_args()

    if args.chat:
        modo_chat()
    else:
        modo_avaliacao()

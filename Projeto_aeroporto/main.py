#!/usr/bin/env python3
import time
import random
import signal
import sys
import multiprocessing
from servidor import Servidor
from passageiro import Passageiro
from logger import Logger
from recursos_compartilhados import get_recursos


class SistemaAeroporto:
    def __init__(self, num_portoes=3, num_agentes=4):
        self.num_portoes = num_portoes
        self.num_agentes = num_agentes
        self.servidor = None
        self.passageiros = []
        self.logger = Logger()
        self.executando = True

    def iniciar(self):
        self.logger.registrar_sistema("SISTEMA_INICIADO",
                                      f"Configuração: {self.num_portoes} portões, {self.num_agentes} agentes")

        self.recursos = get_recursos(self.num_portoes, self.num_agentes)

        self.servidor = Servidor(self.num_portoes, self.num_agentes)
        self.servidor.start()

        time.sleep(1)

        self.simular_passageiros()
        self.aguardar_finalizacao()

    def simular_passageiros(self):
        num_passageiros = 10
        self.logger.registrar_sistema("SIMULACAO_INICIADA", f"Total passageiros: {num_passageiros}")

        todos_ids = list(range(1, num_passageiros + 1))
        random.shuffle(todos_ids)

        # Cenário de alta demanda (50% chance)
        if random.choice([True, False]):
            self.logger.registrar_sistema("CENARIO", "ALTA DEMANDA - Surto de passageiros simultâneos")
            ids_primeiro_lote = todos_ids[:num_passageiros // 2]
            for id_pass in ids_primeiro_lote:
                prioridade = random.choice(["alta", "media", "baixa"])
                passageiro = Passageiro(id_pass, prioridade,
                                        num_portoes=self.num_portoes,
                                        num_agentes=self.num_agentes)
                passageiro.start()
                self.passageiros.append(passageiro)
            time.sleep(1)
            restantes_ids = todos_ids[num_passageiros // 2:]
        else:
            restantes_ids = todos_ids

        for id_pass in restantes_ids:
            tempo_chegada = random.uniform(0.5, 2)
            time.sleep(tempo_chegada)

            bilhete = random.choice(["primeira_classe", "executiva", "economica"])
            prioridade = {"primeira_classe": "alta", "executiva": "media", "economica": "baixa"}[bilhete]

            passageiro = Passageiro(id_pass, prioridade,
                                    num_portoes=self.num_portoes,
                                    num_agentes=self.num_agentes)
            passageiro.start()
            self.passageiros.append(passageiro)

    def aguardar_finalizacao(self):
        self.logger.registrar_sistema("AGUARDANDO", f"Aguardando {len(self.passageiros)} passageiros...")

        for passageiro in self.passageiros:
            try:
                passageiro.join(timeout=60)
            except:
                pass

        time.sleep(3)

        if self.servidor and self.servidor.is_alive():
            self.servidor.parar()
            self.servidor.join(timeout=5)

        if self.recursos:
            self.recursos.fechar()

        self.logger.registrar_sistema("SISTEMA_FINALIZADO", "Todos os passageiros processados")
        self.mostrar_estatisticas()

    def mostrar_estatisticas(self):
        # Contar chegadas e embarques (apenas linhas com "| EMBARQUE |")
        try:
            with open(self.logger.log_file, 'r', encoding='utf-8') as f:
                conteudo = f.read()
                linhas = conteudo.split('\n')

                # Contar apenas linhas que são eventos (não cabeçalho)
                num_chegadas = sum(1 for linha in linhas if '| CHEGADA |' in linha)
                num_embarques = sum(1 for linha in linhas if '| EMBARQUE |' in linha and 'FIM_EMBARQUE' not in linha)

            self.logger.registrar_estatisticas(len(self.passageiros), num_chegadas, num_embarques)
        except Exception as e:
            print(f"Erro ao contar estatísticas: {e}")

    def sinal_handler(self, signum, frame):
        self.logger.registrar_sistema("INTERRUPCAO", f"Sinal {signum} recebido. Encerrando...")
        self.executando = False
        if self.servidor:
            self.servidor.parar()
        sys.exit(0)


def main():
    NUM_PORTÕES = 3
    NUM_AGENTES = 4

    print("=" * 60)
    print("SISTEMA DE EMBARQUE DO AEROPORTO")
    print("=" * 60)
    print(f"Configuração: {NUM_PORTÕES} portões, {NUM_AGENTES} agentes")
    print(f"Total passageiros: 10")
    print(f"Log disponível em: logs/aeroporto.log")
    print("=" * 60)
    print("\nA executar simulação...\n")

    multiprocessing.freeze_support()

    sistema = SistemaAeroporto(NUM_PORTÕES, NUM_AGENTES)

    signal.signal(signal.SIGINT, sistema.sinal_handler)
    signal.signal(signal.SIGTERM, sistema.sinal_handler)

    try:
        sistema.iniciar()
    except KeyboardInterrupt:
        sistema.logger.registrar_sistema("INTERRUPCAO", "Usuário interrompeu")
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n" + "=" * 60)
        print("=== SISTEMA ENCERRADO ===")
        print("=" * 60)
        print("Verifique o ficheiro logs/aeroporto.log para detalhes completos.")
        print("=" * 60)


if __name__ == "__main__":
    main()
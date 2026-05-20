import threading
from datetime import datetime
import os
import sys


class Logger:
    _instance = None
    _lock = threading.Lock()
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not Logger._initialized:
            with Logger._lock:
                if not Logger._initialized:
                    self._inicializar()
                    Logger._initialized = True

    def _inicializar(self):
        try:
            os.makedirs("logs", exist_ok=True)
            self.log_file = "logs/aeroporto.log"

            # Limpar ficheiro para nova execução
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write("=== LOG DO AEROPORTO ===\n")
                f.write(f"Início: {datetime.now()}\n\n")
                f.flush()
        except Exception as e:
            print(f"Erro ao inicializar logger: {e}", file=sys.stderr)

    def _escrever(self, linha):
        """Escreve no log com lock"""
        try:
            with self._lock:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(linha + "\n")
                    f.flush()
        except Exception as e:
            print(f"Erro ao escrever no log: {e}", file=sys.stderr)

    # Método ÚNICO para registrar chegada (sem duplicação)
    def registrar_chegada(self, id_passageiro, prioridade):
        """Regista chegada do passageiro (formato exigido pelo PDF)"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"{timestamp} | CHEGADA | Passageiro {id_passageiro} | Prioridade: {prioridade}"
        self._escrever(linha)

    # Método ÚNICO para registrar embarque
    def registrar_embarque(self, id_passageiro, prioridade, tempo_espera, duracao_embarque, portao_id, agente_id):
        """Regista início do embarque"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"{timestamp} | EMBARQUE | Passageiro {id_passageiro} ({prioridade}) | Portão {portao_id} | Agente {agente_id} | Espera: {tempo_espera:.2f}s | Duração: {duracao_embarque:.2f}s"
        self._escrever(linha)

    # Método para registrar fim do embarque
    def registrar_fim_embarque(self, id_passageiro, prioridade, duracao):
        """Regista fim do embarque"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"{timestamp} | FIM_EMBARQUE | Passageiro {id_passageiro} ({prioridade}) | Duração: {duracao:.2f}s"
        self._escrever(linha)

    # Método para registrar desistência
    def registrar_desistencia(self, id_passageiro, prioridade, tempo_espera):
        """Regista desistência"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"{timestamp} | DESISTÊNCIA | Passageiro {id_passageiro} ({prioridade}) | Esperou: {tempo_espera:.2f}s"
        self._escrever(linha)

    # Método para registrar eventos do sistema
    def registrar_sistema(self, evento, detalhes=""):
        """Regista eventos do sistema"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        linha = f"[{timestamp}] {evento}: {detalhes}"
        self._escrever(linha)

    # Método para estatísticas finais
    def registrar_estatisticas(self, total_passageiros, chegadas, embarques):
        """Regista estatísticas finais - contar apenas EMBARQUE (não FIM_EMBARQUE)"""
        self._escrever("")
        self._escrever("=== ESTATÍSTICAS FINAIS ===")
        self._escrever(f"Total passageiros criados: {total_passageiros}")
        self._escrever(f"Chegadas registadas: {chegadas}")
        self._escrever(f"Embarques registados: {embarques}")

        # Verificação: cada passageiro deve ter 1 chegada e 1 embarque
        if chegadas == total_passageiros and embarques == total_passageiros:
            self._escrever("✅ TODOS os passageiros foram registados com sucesso!")
        elif chegadas == total_passageiros and embarques == total_passageiros * 2:
            self._escrever("✅ TODOS os passageiros registados (nota: FIM_EMBARQUE também contado)")
        else:
            self._escrever(f"⚠️ APENAS {chegadas}/{total_passageiros} passageiros registados")
        self._escrever("=" * 50)
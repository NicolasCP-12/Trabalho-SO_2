from multiprocessing import Process
import time
import random
from logger import Logger
from recursos_compartilhados import get_recursos


class Passageiro(Process):
    def __init__(self, id_passageiro, prioridade=None, tempo_chegada=None,
                 num_portoes=3, num_agentes=4):
        super().__init__()
        self.id = id_passageiro
        self.prioridade = prioridade or random.choice(["alta", "media", "baixa"])
        self.tempo_chegada = tempo_chegada or time.time()
        self.logger = Logger()
        self.tempo_espera_maximo = 15
        self.tempo_embarque = self._calcular_tempo_embarque()
        self.num_portoes = num_portoes
        self.num_agentes = num_agentes

    def _calcular_tempo_embarque(self):
        tempos = {
            "alta": random.uniform(1, 2),
            "media": random.uniform(2, 4),
            "baixa": random.uniform(4, 6)
        }
        return tempos[self.prioridade]

    def run(self):
        try:
            # Obter recursos partilhados
            recursos = get_recursos(self.num_portoes, self.num_agentes)

            # Registrar chegada
            self.logger.registrar_chegada(self.id, self.prioridade)

            passageiro_info = {
                "id": self.id,
                "prioridade": self.prioridade,
                "chegada": self.tempo_chegada,
                "tempo_embarque": self.tempo_embarque
            }

            # Adicionar à fila
            recursos.adicionar_passageiro(passageiro_info)

            inicio_espera = time.time()
            portao_id = None
            agente_id = None

            # Aguardar até conseguir alocar recursos (usando o método atómico)
            while portao_id is None:
                # Tentar alocar portão e agente de uma só vez
                portao_id, agente_id = recursos.alocar_portao_e_agente(self.id)

                if portao_id is None:
                    # Verificar timeout (desistência)
                    tempo_espera = time.time() - inicio_espera
                    if tempo_espera > self.tempo_espera_maximo:
                        recursos.remover_passageiro(self.id)
                        self.logger.registrar_desistencia(self.id, self.prioridade, tempo_espera)
                        return

                    # Aguardar antes de tentar novamente
                    time.sleep(0.1)

            # Calcular tempo de espera
            tempo_espera = time.time() - inicio_espera

            # Registrar início do embarque
            self.logger.registrar_embarque(self.id, self.prioridade, tempo_espera,
                                           self.tempo_embarque, portao_id, agente_id)

            # Simular tempo de embarque
            time.sleep(self.tempo_embarque)

            # Registrar fim do embarque
            self.logger.registrar_fim_embarque(self.id, self.prioridade, self.tempo_embarque)

            # Libertar recursos
            recursos.libertar_portao_e_agente(portao_id, agente_id)

        except Exception as e:
            self.logger.registrar_sistema("ERRO", f"Passageiro {self.id}: {str(e)}")
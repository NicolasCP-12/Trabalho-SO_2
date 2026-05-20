from multiprocessing import Process
import time
from logger import Logger
from recursos_compartilhados import get_recursos


class Servidor(Process):
    def __init__(self, num_portoes=3, num_agentes=4):
        super().__init__()
        self.num_portoes = num_portoes
        self.num_agentes = num_agentes
        self.logger = Logger()
        self.executando = True

    def run(self):
        self.recursos = get_recursos(self.num_portoes, self.num_agentes)
        self.logger.registrar_sistema("SERVIDOR_INICIADO",
                                      f"Portões: {self.num_portoes}, Agentes: {self.num_agentes}")

        while self.executando:
            self.monitorizar_sistema()
            time.sleep(2)

        self.logger.registrar_sistema("SERVIDOR_FINALIZADO", "")

    def monitorizar_sistema(self):
        try:
            fila = self.recursos.obter_fila()
            num_espera = len(fila["passageiros"])
            if num_espera > 0:
                self.logger.registrar_sistema("MONITORIZACAO", f"Fila: {num_espera} passageiros")
        except:
            pass

    def parar(self):
        self.executando = False
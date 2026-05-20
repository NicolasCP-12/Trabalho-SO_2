from multiprocessing import shared_memory, Semaphore, Lock as ProcessLock
import json
import time
import atexit


class RecursosCompartilhados:
    _instance = None
    _lock = ProcessLock()

    def __new__(cls, num_portoes=3, num_agentes=4):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._inicializado = False
        return cls._instance

    def __init__(self, num_portoes=3, num_agentes=4):
        if self._inicializado:
            return

        self.num_portoes = num_portoes
        self.num_agentes = num_agentes
        self.max_fila = 50

        # Semáforos
        self.semaforo_portoes = Semaphore(num_portoes)
        self.semaforo_agentes = Semaphore(num_agentes)
        self.lock_fila = ProcessLock()
        self.lock_recursos = ProcessLock()  # Lock para alocação atómica

        # Memória partilhada para fila
        try:
            self.fila_shm = shared_memory.SharedMemory(create=True, size=1024 * 1024)
        except FileExistsError:
            self.fila_shm = shared_memory.SharedMemory(name="fila_aeroporto", create=False)

        self.inicializar_fila()

        # Memória partilhada para portões
        try:
            self.portoes_shm = shared_memory.SharedMemory(create=True, size=num_portoes)
        except FileExistsError:
            self.portoes_shm = shared_memory.SharedMemory(name="portoes_aeroporto", create=False)
        self.inicializar_portoes()

        # Memória partilhada para agentes
        try:
            self.agentes_shm = shared_memory.SharedMemory(create=True, size=num_agentes)
        except FileExistsError:
            self.agentes_shm = shared_memory.SharedMemory(name="agentes_aeroporto", create=False)
        self.inicializar_agentes()

        atexit.register(self.fechar)
        self._inicializado = True

    def inicializar_fila(self):
        fila_vazia = {"passageiros": [], "ultimo_id": 0}
        self.fila_shm.buf[:] = json.dumps(fila_vazia).encode().ljust(1024 * 1024, b'\0')

    def inicializar_portoes(self):
        self.portoes_shm.buf[:] = bytes([0] * self.num_portoes)

    def inicializar_agentes(self):
        self.agentes_shm.buf[:] = bytes([0] * self.num_agentes)

    def obter_fila(self):
        with self.lock_fila:
            try:
                dados = self.fila_shm.buf[:].tobytes().split(b'\0')[0].decode()
                if dados:
                    return json.loads(dados)
            except:
                pass
            return {"passageiros": [], "ultimo_id": 0}

    def atualizar_fila(self, fila):
        with self.lock_fila:
            self.fila_shm.buf[:] = json.dumps(fila).encode().ljust(1024 * 1024, b'\0')

    def adicionar_passageiro(self, passageiro):
        fila = self.obter_fila()
        fila["passageiros"].append(passageiro)
        prioridade_order = {"alta": 3, "media": 2, "baixa": 1}
        fila["passageiros"].sort(key=lambda x: prioridade_order[x["prioridade"]], reverse=True)
        self.atualizar_fila(fila)
        return True

    def remover_passageiro(self, id_passageiro):
        fila = self.obter_fila()
        fila["passageiros"] = [p for p in fila["passageiros"] if p["id"] != id_passageiro]
        self.atualizar_fila(fila)
        return True

    def obter_proximo_passageiro(self):
        fila = self.obter_fila()
        if fila["passageiros"]:
            return fila["passageiros"][0]
        return None

    def alocar_portao_e_agente(self, id_passageiro):
        """Aloca portão E agente de forma ATÓMICA - método principal"""
        with self.lock_recursos:
            # Verificar se é o próximo da fila
            proximo = self.obter_proximo_passageiro()
            if not proximo or proximo["id"] != id_passageiro:
                return None, None

            # Tentar alocar portão
            if not self.semaforo_portoes.acquire(block=False):
                return None, None

            # Tentar alocar agente
            if not self.semaforo_agentes.acquire(block=False):
                self.semaforo_portoes.release()
                return None, None

            # Encontrar portão livre
            portao_id = None
            for i in range(self.num_portoes):
                if self.portoes_shm.buf[i] == 0:
                    self.portoes_shm.buf[i] = 1
                    portao_id = i
                    break

            # Encontrar agente livre
            agente_id = None
            for i in range(self.num_agentes):
                if self.agentes_shm.buf[i] == 0:
                    self.agentes_shm.buf[i] = 1
                    agente_id = i
                    break

            if portao_id is None or agente_id is None:
                # Rollback se algo falhou
                if portao_id is not None:
                    self.portoes_shm.buf[portao_id] = 0
                    self.semaforo_portoes.release()
                if agente_id is not None:
                    self.agentes_shm.buf[agente_id] = 0
                    self.semaforo_agentes.release()
                return None, None

            # Remover da fila
            self.remover_passageiro(id_passageiro)

            return portao_id, agente_id

    def libertar_portao_e_agente(self, portao_id, agente_id):
        """Liberta portão E agente de forma ATÓMICA"""
        with self.lock_recursos:
            if portao_id is not None and portao_id < self.num_portoes:
                if self.portoes_shm.buf[portao_id] == 1:
                    self.portoes_shm.buf[portao_id] = 0
                    self.semaforo_portoes.release()

            if agente_id is not None and agente_id < self.num_agentes:
                if self.agentes_shm.buf[agente_id] == 1:
                    self.agentes_shm.buf[agente_id] = 0
                    self.semaforo_agentes.release()

    def fechar(self):
        try:
            self.fila_shm.close()
            self.fila_shm.unlink()
        except:
            pass
        try:
            self.portoes_shm.close()
            self.portoes_shm.unlink()
        except:
            pass
        try:
            self.agentes_shm.close()
            self.agentes_shm.unlink()
        except:
            pass


_recursos_instance = None


def get_recursos(num_portoes=3, num_agentes=4):
    global _recursos_instance
    if _recursos_instance is None:
        _recursos_instance = RecursosCompartilhados(num_portoes, num_agentes)
    return _recursos_instance
import sqlite3
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

class DatabaseManager:
    def __init__(self, db_name):
        self.db_name = db_name
        self._conn = None  # Usar um atributo privado para a conexão
        logging.debug(f"DatabaseManager inicializado com db_name: {db_name}")

    def connect(self):
        if self._conn is None:
            try:
                self._conn = sqlite3.connect(self.db_name)
                self._conn.row_factory = sqlite3.Row
                logging.debug("Conexão com o banco de dados estabelecida")
            except sqlite3.Error as e:
                logging.error(f"Erro ao conectar ao banco de dados: {e}")
                raise
        return self._conn

    def create_tables(self):
        conn = self.connect()
        try:
            c = conn.cursor()
            c.execute("""
                CREATE TABLE IF NOT EXISTS empresas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL UNIQUE,
                    contato TEXT,
                    telefone TEXT
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS pessoas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tipo TEXT NOT NULL CHECK(tipo IN ('Visitante', 'Funcionário', 'Prestador de Serviço')),
                    nome TEXT NOT NULL,
                    cpf TEXT NOT NULL UNIQUE,
                    funcao TEXT,
                    matricula TEXT,
                    representante TEXT,
                    empresa_id INTEGER,
                    FOREIGN KEY (empresa_id) REFERENCES empresas(id)
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS historico (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pessoa_id INTEGER NOT NULL,
                    entrada TEXT NOT NULL,
                    saida TEXT,
                    FOREIGN KEY (pessoa_id) REFERENCES pessoas(id)
                )
            """)
            conn.commit()
            logging.debug("Tabelas criadas ou verificadas com sucesso")
        except sqlite3.Error as e:
            logging.error(f"Erro ao criar tabelas: {e}")
            raise

    def fetch_one(self, query, params=()):
        conn = self.connect()
        try:
            c = conn.cursor()
            c.execute(query, params)
            result = c.fetchone()
            logging.debug(f"fetch_one executado: {query} com params {params}")
            return result
        except sqlite3.Error as e:
            logging.error(f"Erro em fetch_one: {e}")
            raise

    def fetch_all(self, query, params=()):
        conn = self.connect()
        try:
            c = conn.cursor()
            c.execute(query, params)
            results = c.fetchall()
            logging.debug(f"fetch_all executado: {query} com params {params}, {len(results)} resultados")
            return results
        except sqlite3.Error as e:
            logging.error(f"Erro em fetch_all: {e}")
            raise

    def execute(self, query, params=()):
        conn = self.connect()
        try:
            c = conn.cursor()
            c.execute(query, params)
            conn.commit()
            logging.debug(f"execute executado: {query} com params {params}")
        except sqlite3.Error as e:
            logging.error(f"Erro em execute: {e}")
            raise

    def close(self):
        if self._conn:
            self._conn.close()
            logging.debug("Conexão com o banco de dados fechada")
            self._conn = None
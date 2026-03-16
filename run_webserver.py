
from webserver import WebServer
from database import DatabaseManager
from config import SettingsManager
import time
import logging

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

if __name__ == "__main__":
    settings_manager = SettingsManager("config.ini")
    db_manager = DatabaseManager("portaria.db")
    db_manager.connect()
    db_manager.create_tables()

    web_server = WebServer(settings_manager, db_manager)
    local_url, lan_info = web_server.start()
    logging.info(f"Servidor web iniciado em: {local_url}")
    logging.info(f"Informações da LAN: {lan_info}")

    try:
        while True:
            time.sleep(1) # Mantém o thread principal vivo
    except KeyboardInterrupt:
        logging.info("Desligando servidor web...")
        web_server.stop()
        db_manager.close()


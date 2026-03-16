
import sys
from PyQt5.QtWidgets import QApplication
from ui_main import PortariaMain
from database import DatabaseManager
from config import SettingsManager
from webserver import WebServer
from backup import BackupManager

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    settings_manager = SettingsManager("config.ini")
    db_manager = DatabaseManager("portaria.db")
    db_manager.connect()
    db_manager.create_tables()

    backup_manager = BackupManager(db_manager, settings_manager)
    
    web_server = WebServer(settings_manager, db_manager)
    web_server.start()

    main_window = PortariaMain(db_manager, settings_manager, web_server, backup_manager)
    main_window.showMaximized()
    sys.exit(app.exec_())


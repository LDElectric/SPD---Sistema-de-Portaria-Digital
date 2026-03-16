
import shutil
import os
import sqlite3
from datetime import datetime
from PyQt5.QtWidgets import QMessageBox, QFileDialog, QApplication
from config import SettingsManager
import logging

# Configurar logging para depuração
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

class BackupManager:
    def __init__(self, db_manager, settings_manager):
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        logging.debug("BackupManager inicializado")

    def _get_backup_paths(self, base_path):
        db_file = os.path.join(base_path, "portaria.db")
        config_file = os.path.join(base_path, "config.ini")
        return db_file, config_file

    def create_manual_backup(self):
        # Permite ao usuário escolher o diretório para salvar o backup manual
        backup_dir = QFileDialog.getExistingDirectory(None, "Selecionar Pasta para Salvar Backup Manual")
        if not backup_dir:
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_db_name = f"portaria_backup_{timestamp}.db"
        backup_config_name = f"config_backup_{timestamp}.ini"

        dest_db_path = os.path.join(backup_dir, backup_db_name)
        dest_config_path = os.path.join(backup_dir, backup_config_name)

        try:
            # Certifica-se de que o banco de dados está fechado antes de copiar
            self.db_manager.close()
            shutil.copy2("portaria.db", dest_db_path)
            shutil.copy2("config.ini", dest_config_path)
            QMessageBox.information(None, "Backup Manual", f"Backup manual realizado com sucesso em: {backup_dir}")
        except Exception as e:
            logging.error(f"Erro ao realizar backup manual: {e}")
            QMessageBox.critical(None, "Erro de Backup Manual", f"Falha ao realizar backup manual: {e}")
        finally:
            # Reabre a conexão com o banco de dados
            self.db_manager.connect()

    def perform_automatic_backup(self):
        backup_dir = self.settings_manager.value("Backup/Path", "")
        if not backup_dir:
            logging.warning("Pasta de backup automático não configurada. Backup automático ignorado.")
            return
        
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        dest_db_path = os.path.join(backup_dir, "portaria_auto_backup.db")
        dest_config_path = os.path.join(backup_dir, "config_auto_backup.ini")

        try:
            self.db_manager.close()
            shutil.copy2("portaria.db", dest_db_path)
            shutil.copy2("config.ini", dest_config_path)
            logging.info(f"Backup automático realizado com sucesso em: {backup_dir}")
        except Exception as e:
            logging.error(f"Erro ao realizar backup automático: {e}")
        finally:
            self.db_manager.connect()

    def restore_from_backup(self):
        # Permite ao usuário navegar até o arquivo de backup do DB
        db_backup_file, _ = QFileDialog.getOpenFileName(None, "Selecionar Arquivo de Backup do Banco de Dados", "", "Arquivos de Banco de Dados (*.db)")
        if not db_backup_file:
            return

        # Assume que o arquivo de configuração está no mesmo diretório e tem um nome similar
        backup_dir = os.path.dirname(db_backup_file)
        config_backup_file = os.path.join(backup_dir, os.path.basename(db_backup_file).replace(".db", ".ini").replace("portaria_backup", "config_backup"))
        
        if not os.path.exists(config_backup_file):
            QMessageBox.warning(None, "Erro de Restauração", f"Arquivo de backup de configurações correspondente não encontrado: {config_backup_file}")
            return

        reply = QMessageBox.question(None, "Confirmar Restauração",
                                    "Isso irá substituir o banco de dados e as configurações atuais. Deseja continuar?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db_manager.close()
                shutil.copy2(db_backup_file, "portaria.db")
                shutil.copy2(config_backup_file, "config.ini")
                QMessageBox.information(None, "Restauração", "Restauração concluída com sucesso. O aplicativo será reiniciado para aplicar as mudanças.")
                QApplication.quit()
            except Exception as e:
                logging.error(f"Erro ao restaurar: {e}")
                QMessageBox.critical(None, "Erro de Restauração", f"Falha ao restaurar: {e}")
            finally:
                self.db_manager.connect()



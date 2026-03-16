
import socket
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox,
    QAction, QMenuBar, QHeaderView, QCompleter, QMenu
)
from PyQt5.QtGui import QFont, QPixmap, QCursor
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from datetime import datetime
from dialogs import PessoaDialog, GerenciamentoGeralDialog, PesquisarDiaDialog, ManualRegisterDialog, SettingsDialog
from utils import iso_to_display, calcular_permanencia
import os

class PortariaMain(QMainWindow):
    def __init__(self, db_manager, settings_manager, web_server, backup_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        self.web_server = web_server
        self.backup_manager = backup_manager
        self.init_ui()
        self.atualizar_dados()

    def init_ui(self):
        self.setWindowTitle("Registro de Portaria Digital")
        self.setGeometry(100, 100, 1200, 700)
        QApplication.setStyle("Fusion")
        self.showMaximized()

        self.setup_status_bar()
        self._create_menu_bar()
        self._build_ui()
        self.update_header()

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.atualizar_dados)
        self.timer.start(5000)

    def setup_status_bar(self):
        self.status = self.statusBar()
        self.status.setVisible(True)
        self.status.setSizeGripEnabled(False)
        self.status.setMinimumHeight(30)

        self.status_label_sistema = QLabel("Sistema pronto")
        self.status_label_web = QLabel(f"Servidor web: ativo ({self.web_server.get_server_url()})")
        self.status_label_url = QLabel("")
        self.status_label_ip = QLabel(f"IP: {self.get_ip_address()}")

        for lbl in (self.status_label_sistema, self.status_label_web, self.status_label_url, self.status_label_ip):
            lbl.setStyleSheet("margin-right: 15px;")
            self.status.addPermanentWidget(lbl)

        # Timer to update IP address periodically (e.g., every 30 seconds)
        self.ip_timer = QTimer(self)
        self.ip_timer.timeout.connect(self.update_ip_address)
        self.ip_timer.start(30000)  # Update every 30 seconds

    def get_ip_address(self):
        try:
            return socket.gethostbyname(socket.gethostname())
        except socket.gaierror:
            return "Não disponível"

    def update_ip_address(self):
        self.status_label_ip.setText(f"IP: {self.get_ip_address()}")

    def _create_menu_bar(self):
        menu_bar = self.menuBar()
        
        file_menu = menu_bar.addMenu("Arquivo")
        
        backup_manual_action = QAction("Criar Backup Manual...", self)
        backup_manual_action.triggered.connect(self.backup_manager.create_manual_backup)
        file_menu.addAction(backup_manual_action)
        
        restore_action = QAction("Carregar Backup...", self)
        restore_action.triggered.connect(self.backup_manager.restore_from_backup)
        file_menu.addAction(restore_action)
        file_menu.addSeparator()
        
        exit_action = QAction("Sair", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        settings_menu = menu_bar.addMenu("Configurações")
        config_action = QAction("Configurações da Empresa...", self)
        config_action.triggered.connect(self.open_settings_dialog)
        settings_menu.addAction(config_action)

        help_menu = menu_bar.addMenu("Ajuda")
        about_action = QAction("Sobre...", self)
        about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(about_action)

    def _build_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 30)

        self.setup_header(main_layout)
        
        body_layout = QHBoxLayout()
        main_layout.addLayout(body_layout)

        self.setup_sidebar(body_layout)
        self.setup_conteudo(body_layout)

    def setup_header(self, main_layout):
        self.header_widget = QWidget()
        self.header_widget.setObjectName("headerWidget")
        self.header_widget.setFixedHeight(140)
        header_layout = QHBoxLayout(self.header_widget)
        header_layout.setContentsMargins(20, 15, 20, 15)
        header_layout.setSpacing(20)
        
        logo_container = QWidget()
        logo_container.setFixedSize(120, 120)
        logo_layout = QVBoxLayout(logo_container)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo_layout.setAlignment(Qt.AlignCenter)
        
        self.logo_label = QLabel()
        self.logo_label.setFixedSize(100, 100)
        self.logo_label.setScaledContents(True)
        self.logo_label.setStyleSheet("""
            QLabel {
                background-color: white;
                border: 2px solid #2c3e50;
                border-radius: 8px;
                padding: 5px;
            }
        """)
        logo_layout.addWidget(self.logo_label)
        
        text_container = QWidget()
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 5, 0, 5)
        text_layout.setSpacing(8)
        
        self.program_name_label = QLabel("REGISTRO DE PORTARIA DIGITAL")
        self.program_name_label.setFont(QFont("Segoe UI", 24, QFont.Bold))
        self.program_name_label.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                background-color: transparent;
                padding: 2px;
            }
        """)
        
        self.company_name_label = QLabel("")
        self.company_name_label.setFont(QFont("Segoe UI", 18, QFont.Bold))
        self.company_name_label.setStyleSheet("""
            QLabel {
                color: #3498db;
                background-color: transparent;
                padding: 2px;
                border-bottom: 2px solid #3498db;
            }
        """)
        
        self.header_info_label = QLabel("Sistema de Controle de Acesso")
        self.header_info_label.setFont(QFont("Segoe UI", 10))
        self.header_info_label.setStyleSheet("color: #7f8c8d;")
        
        text_layout.addWidget(self.program_name_label)
        text_layout.addWidget(self.company_name_label)
        text_layout.addWidget(self.header_info_label)
        text_layout.addStretch()
        
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        self.datetime_label = QLabel()
        self.datetime_label.setAlignment(Qt.AlignRight | Qt.AlignTop)
        self.datetime_label.setFont(QFont("Segoe UI", 10))
        self.datetime_label.setStyleSheet("color: #95a5a6;")
        self.update_datetime()
        
        right_layout.addWidget(self.datetime_label)
        right_layout.addStretch()
        
        header_layout.addWidget(logo_container)
        header_layout.addWidget(text_container)
        header_layout.addStretch()
        header_layout.addWidget(right_container)
        
        self.header_widget.setStyleSheet("""
            #headerWidget {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #ecf0f1, stop: 0.5 #ffffff, stop: 1 #ecf0f1);
                border-bottom: 3px solid #3498db;
                border-radius: 0px;
            }
        """)
        
        main_layout.addWidget(self.header_widget)
        
        self.datetime_timer = QTimer(self)
        self.datetime_timer.timeout.connect(self.update_datetime)
        self.datetime_timer.start(1000)

    def update_datetime(self):
        current_datetime = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        self.datetime_label.setText(f"{current_datetime}")

    def update_header(self):
        company_name = self.settings_manager.value("Empresa/Nome", "")
        logo_path = self.settings_manager.value("Empresa/LogoPath", "")
        self.company_name_label.setText(company_name.upper() if company_name else "")
        self.company_name_label.setVisible(bool(company_name))
        if logo_path and os.path.exists(logo_path):
            self.logo_label.setPixmap(QPixmap(logo_path).scaled(100, 100, Qt.KeepAspectRatio))
            self.logo_label.setVisible(True)
        else:
            self.logo_label.setVisible(False)
            self.logo_label.setText("LOGO")
            self.logo_label.setAlignment(Qt.AlignCenter)
            self.logo_label.setStyleSheet("""
                QLabel {
                    background-color: #bdc3c7;
                    border: 2px solid #2c3e50;
                    border-radius: 8px;
                    padding: 5px;
                    color: #2c3e50;
                    font-weight: bold;
                    font-size: 14px;
                }
            """)

    def setup_sidebar(self, body_layout):
        sidebar = QVBoxLayout()
        sidebar_widget = QWidget()
        sidebar_widget.setLayout(sidebar)
        sidebar_widget.setFixedWidth(250)
        body_layout.addWidget(sidebar_widget)

        botoes = [
            ("Registrar Nova Pessoa", self.registrar_pessoa_dialog),
            ("Gerenciamento", self.gerenciar_dialog),
            ("Pesquisar por Dia", self.pesquisar_dia_dialog),
            ("Registro Manual", self.open_manual_register_dialog)
        ]
        
        for texto, callback in botoes:
            btn = QPushButton(texto)
            btn.setMinimumHeight(40)
            btn.setCursor(QCursor(Qt.PointingHandCursor))
            btn.clicked.connect(callback)
            sidebar.addWidget(btn)
            
        sidebar.addStretch()

    def setup_conteudo(self, body_layout):
        content_layout = QVBoxLayout()
        body_layout.addLayout(content_layout)

        self.setup_controles_registro(content_layout)
        self.setup_filtro(content_layout)
        self.setup_tabela(content_layout)

    def setup_controles_registro(self, content_layout):
        reg_layout = QHBoxLayout()
        reg_layout.addWidget(QLabel("Selecionar Pessoa:"))
        
        self.pessoa_edit = QLineEdit()
        self.pessoa_edit.setPlaceholderText("Digite para buscar...")
        self.completer = QCompleter([], self.pessoa_edit)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchContains)
        self.pessoa_edit.setCompleter(self.completer)
        self.update_completer_data()
        reg_layout.addWidget(self.pessoa_edit)
        
        self.btn_entrada = QPushButton("Registrar Entrada")
        self.btn_saida = QPushButton("Registrar Saída")
        self.btn_entrada.clicked.connect(self.registrar_entrada)
        self.btn_saida.clicked.connect(self.registrar_saida)
        
        reg_layout.addWidget(self.btn_entrada)
        reg_layout.addWidget(self.btn_saida)
        content_layout.addLayout(reg_layout)

    def setup_filtro(self, content_layout):
        top_content_layout = QHBoxLayout()
        self.label_contagem = QLabel("Pessoas no Local: 0")
        self.label_contagem.setFont(QFont("Segoe UI", 14))
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filtrar na lista por nome, função ou empresa...")
        self.search_edit.textChanged.connect(self.filter_table)
        
        top_content_layout.addWidget(self.label_contagem)
        top_content_layout.addStretch()
        top_content_layout.addWidget(QLabel("Filtrar:"))
        top_content_layout.addWidget(self.search_edit)
        
        content_layout.addLayout(top_content_layout)

    def setup_tabela(self, content_layout):
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Nome", "Detalhe (Função/Empresa)", "Data/Hora Entrada"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        content_layout.addWidget(self.table)

    def update_completer_data(self):
        pessoas = self.db_manager.fetch_all("SELECT nome || \' (\' || cpf || \')\' as display_name FROM pessoas ORDER BY nome")
        display_names = [p["display_name"] for p in pessoas]
        self.completer.model().setStringList(display_names)

    def filter_table(self, text):
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row, not match)

    def registrar_entrada(self):
        selected_text = self.pessoa_edit.text()
        pessoa_id = self._extract_pessoa_id(selected_text)
        if not pessoa_id:
            QMessageBox.warning(self, "Erro", "Pessoa não encontrada. Por favor, selecione ou digite um Nome (CPF) válido.")
            return

        aberto = self.db_manager.fetch_one("SELECT id, saida FROM historico WHERE pessoa_id = ? AND saida IS NULL", (pessoa_id,))
        if aberto:
            QMessageBox.warning(self, "Erro", "Esta pessoa já possui uma entrada sem saída registrada.")
            return

        self.db_manager.execute("INSERT INTO historico (pessoa_id, entrada) VALUES (?, ?)", (pessoa_id, datetime.now().isoformat()))
        
        nome = self.db_manager.fetch_one("SELECT nome FROM pessoas WHERE id = ?", (pessoa_id,))["nome"]
        
        self.status.showMessage(f"Entrada registrada: {nome}", 5000)
        self.atualizar_dados()
        self.pessoa_edit.clear()
        self.pessoa_edit.setFocus()

    def registrar_saida(self):
        # Verificar se uma linha está selecionada na tabela
        selected_rows = self.table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            nome = self.table.item(row, 0).text()
            # Buscar pessoa_id pelo nome
            pessoa = self.db_manager.fetch_one(
                "SELECT id FROM pessoas WHERE nome = ?", (nome,)
            )
            if pessoa:
                pessoa_id = pessoa["id"]
            else:
                QMessageBox.warning(self, "Erro", "Pessoa não encontrada na tabela.")
                return
        else:
            # Lógica original baseada no campo pessoa_edit
            selected_text = self.pessoa_edit.text()
            pessoa_id = self._extract_pessoa_id(selected_text)
            if not pessoa_id:
                QMessageBox.warning(self, "Erro", "Pessoa não encontrada. Por favor, selecione ou digite um Nome (CPF) válido.")
                return

        aberto = self.db_manager.fetch_one(
            "SELECT id, saida FROM historico WHERE pessoa_id = ? AND saida IS NULL",
            (pessoa_id,)
        )
        if not aberto:
            QMessageBox.warning(self, "Erro", "Esta pessoa não possui uma entrada sem saída registrada.")
            return

        self.db_manager.execute(
            "UPDATE historico SET saida = ? WHERE id = ?",
            (datetime.now().isoformat(), aberto["id"])
        )
        
        nome = self.db_manager.fetch_one(
            "SELECT nome FROM pessoas WHERE id = ?", (pessoa_id,)
        )["nome"]
        
        self.status.showMessage(f"Saída registrada: {nome}", 5000)
        self.atualizar_dados()
        self.pessoa_edit.clear()
        self.pessoa_edit.setFocus()

    def show_context_menu(self, position):
        # Criar menu de contexto
        menu = QMenu()
        registrar_saida_action = QAction("Registrar Saída", self)
        registrar_saida_action.triggered.connect(self.registrar_saida)
        menu.addAction(registrar_saida_action)
        
        # Exibir o menu na posição do cursor
        menu.exec_(self.table.viewport().mapToGlobal(position))

    def _extract_pessoa_id(self, text: str):
        if '(' in text and ')' in text: # Corrigido o escape de aspas
            cpf = text.split('(')[-1].split(')')[0].strip()
            pessoa = self.db_manager.fetch_one("SELECT id FROM pessoas WHERE cpf = ?", (cpf,))
            return pessoa["id"] if pessoa else None
        return None

    def atualizar_dados(self):
        self.table.setRowCount(0)
        pessoas = self.db_manager.fetch_all(
            """SELECT p.id, p.nome, p.tipo, p.funcao, p.representante, e.nome as empresa_nome, h.entrada
               FROM historico h
               JOIN pessoas p ON h.pessoa_id = p.id
               LEFT JOIN empresas e ON p.empresa_id = e.id
               WHERE h.saida IS NULL"""
        )
        for row_idx, pessoa in enumerate(pessoas):
            self.table.insertRow(row_idx)
            detalhe = pessoa["funcao"] if pessoa["tipo"] == "Funcionário" else \
                      pessoa["representante"] if pessoa["tipo"] == "Visitante" else \
                      pessoa["empresa_nome"] or ""
            self.table.setItem(row_idx, 0, QTableWidgetItem(pessoa["nome"]))
            self.table.setItem(row_idx, 1, QTableWidgetItem(detalhe))
            self.table.setItem(row_idx, 2, QTableWidgetItem(iso_to_display(pessoa["entrada"])))
        self.label_contagem.setText(f"Pessoas no Local: {len(pessoas)}")
        self.backup_manager.perform_automatic_backup()

    def registrar_pessoa_dialog(self):
        dlg = PessoaDialog(self.db_manager, self)
        if dlg.exec_():
            self.atualizar_dados()
            self.update_completer_data()

    def gerenciar_dialog(self):
        dlg = GerenciamentoGeralDialog(self.db_manager, self)
        dlg.pessoas_widget.data_updated.connect(self.update_completer_data)
        dlg.empresas_widget.data_updated.connect(self.update_completer_data)
        dlg.exec_()

    def pesquisar_dia_dialog(self):
        dlg = PesquisarDiaDialog(self.db_manager, self.settings_manager, self)
        dlg.exec_()

    def open_manual_register_dialog(self):
        dlg = ManualRegisterDialog(self.db_manager, self)
        if dlg.exec_():
            self.atualizar_dados()

    def open_settings_dialog(self):
        dlg = SettingsDialog(self.settings_manager, self)
        if dlg.exec_():
            self.update_header()

    def show_about_dialog(self):
        QMessageBox.about(
            self,
            "Sobre",
            """<b>Registro de Portaria Digital</b><br>
            Desenvolvido por Leonam Dias."""
        )

    def closeEvent(self, event):
        self.web_server.stop()
        self.db_manager.close()
        event.accept()


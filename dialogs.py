
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QComboBox, QCompleter, QDateEdit, QTimeEdit, QFileDialog, QDialogButtonBox,
    QFormLayout, QTabWidget, QTableWidgetItem, QTableWidget, QHeaderView, QMessageBox
)
from PyQt5.QtCore import pyqtSignal
from datetime import datetime
from utils import validar_cpf, iso_to_display, now_iso, calcular_permanencia
from report import ReportGenerator
from widgets import GerenciarPessoasWidget, GerenciarEmpresasWidget
import logging

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

class BaseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowContextHelpButtonHint)
        logging.debug(f"{self.__class__.__name__} inicializado")

class ManualRegisterDialog(BaseDialog):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("Registro Manual de Entrada/Saída")
        self.setGeometry(200, 200, 400, 300)
        self.init_ui()
        logging.debug("ManualRegisterDialog inicializado")

    def init_ui(self):
        layout = QFormLayout()

        self.pessoa_combo = QComboBox()
        self.pessoa_combo.setEditable(True)
        self.pessoa_completer = QCompleter([], self.pessoa_combo)
        self.pessoa_completer.setCaseSensitivity(QtCore.Qt.CaseInsensitive)
        self.pessoa_completer.setFilterMode(QtCore.Qt.MatchContains)
        self.pessoa_combo.setCompleter(self.pessoa_completer)
        self.atualizar_pessoas_combo()
        layout.addRow("Pessoa:", self.pessoa_combo)

        self.tipo_registro_combo = QComboBox()
        self.tipo_registro_combo.addItems(["Entrada", "Saída"])
        layout.addRow("Tipo de Registro:", self.tipo_registro_combo)

        self.date_edit = QDateEdit(QtCore.QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.setToolTip("Selecione a data do registro.")
        layout.addRow("Data:", self.date_edit)

        self.time_edit = QTimeEdit(QtCore.QTime.currentTime())
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setToolTip("Selecione a hora e minutos do registro.")
        self.time_edit.setMinimumTime(QtCore.QTime(0, 0))
        self.time_edit.setMaximumTime(QtCore.QTime(23, 59))
        layout.addRow("Hora:", self.time_edit)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)

        self.setLayout(layout)

    def atualizar_pessoas_combo(self):
        self.pessoa_combo.clear()
        pessoas_data = self.db_manager.fetch_all("SELECT id, nome || ' (' || cpf || ')' as display_name FROM pessoas ORDER BY nome")
        display_names = [p["display_name"] for p in pessoas_data]
        self.pessoa_completer.model().setStringList(display_names)
        self.pessoa_combo.addItems(display_names)
        logging.debug("Combo de pessoas atualizado")

    def get_data(self):
        selected_text = self.pessoa_combo.currentText()
        pessoa_id = None

        def extract_cpf_from_text(text: str):
            if '(' in text and ')' in text:
                return text.split('(')[-1].split(')')[0].strip()
            return None

        cpf = extract_cpf_from_text(selected_text)

        if cpf:
            pessoa = self.db_manager.fetch_one("SELECT id FROM pessoas WHERE cpf = ?", (cpf,))
            if pessoa:
                pessoa_id = pessoa["id"]

        if not pessoa_id:
            QMessageBox.warning(self, "Erro", "Pessoa não encontrada. Por favor, selecione ou digite um Nome (CPF) válido.")
            return None

        qdate = self.date_edit.date()
        qtime = self.time_edit.time()
        dt = QtCore.QDateTime(qdate, qtime)
        iso_datetime = dt.toString(QtCore.Qt.ISODate)

        return {
            "pessoa_id": pessoa_id,
            "tipo_registro": self.tipo_registro_combo.currentText(),
            "datetime": iso_datetime,
        }

    def accept(self):
        data = self.get_data()
        if not data:
            return

        pessoa_id = data["pessoa_id"]
        tipo_registro = data["tipo_registro"]
        iso_datetime = data["datetime"]

        try:
            if tipo_registro == "Entrada":
                aberto = self.db_manager.fetch_one("SELECT id, saida FROM historico WHERE pessoa_id = ? AND saida IS NULL", (pessoa_id,))
                if aberto:
                    QMessageBox.warning(self, "Erro", "Esta pessoa já possui uma entrada sem saída registrada.")
                    return
                self.db_manager.execute("INSERT INTO historico (pessoa_id, entrada) VALUES (?, ?)", (pessoa_id, iso_datetime))
            else:
                aberto = self.db_manager.fetch_one("SELECT id, saida FROM historico WHERE pessoa_id = ? AND saida IS NULL", (pessoa_id,))
                if not aberto:
                    QMessageBox.warning(self, "Erro", "Esta pessoa não possui uma entrada sem saída registrada.")
                    return
                self.db_manager.execute("UPDATE historico SET saida = ? WHERE id = ?", (iso_datetime, aberto["id"]))
            
            logging.debug(f"Registro manual {tipo_registro} salvo para pessoa_id {pessoa_id}")
            super().accept()
        except Exception as e:
            logging.error(f"Erro ao registrar: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao registrar: {e}")

class PessoaDialog(BaseDialog):
    def __init__(self, db_manager, parent=None, pessoa_data=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.pessoa_data = pessoa_data
        self.setWindowTitle("Registrar Nova Pessoa" if pessoa_data is None else "Editar Pessoa")
        self.setMinimumWidth(450)
        self.init_ui()
        if pessoa_data:
            self._load_pessoa_data()
        logging.debug("PessoaDialog inicializado")

    def init_ui(self):
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.tipo_combo = QComboBox()
        self.tipo_combo.addItems(["Visitante", "Funcionário", "Prestador de Serviço"])
        self.tipo_combo.currentTextChanged.connect(self.update_form_fields)
        form_layout.addRow("Tipo:", self.tipo_combo)
        
        self.nome_edit = QLineEdit()
        form_layout.addRow("Nome Completo:", self.nome_edit)
        
        self.cpf_edit = QLineEdit()
        self.cpf_edit.setInputMask("000.000.000-00;_")
        form_layout.addRow("CPF:", self.cpf_edit)
        
        self.funcao_edit = QLineEdit()
        form_layout.addRow("Função:", self.funcao_edit)
        
        self.matricula_edit = QLineEdit()
        form_layout.addRow("Matrícula:", self.matricula_edit)
        
        self.representante_edit = QLineEdit()
        form_layout.addRow("Representante:", self.representante_edit)
        
        self.empresa_combo = QComboBox()
        self.empresa_combo.addItem("Nenhuma")
        empresas = self.db_manager.fetch_all("SELECT id, nome FROM empresas ORDER BY nome")
        for empresa in empresas:
            self.empresa_combo.addItem(empresa["nome"], empresa["id"])
        form_layout.addRow("Empresa:", self.empresa_combo)
        
        layout.addLayout(form_layout)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.update_form_fields(self.tipo_combo.currentText())

    def update_form_fields(self, tipo):
        self.funcao_edit.setVisible(tipo == "Funcionário")
        self.funcao_edit.setEnabled(tipo == "Funcionário")
        self.matricula_edit.setVisible(tipo == "Funcionário")
        self.matricula_edit.setEnabled(tipo == "Funcionário")
        self.representante_edit.setVisible(tipo == "Visitante")
        self.representante_edit.setEnabled(tipo == "Visitante")
        self.empresa_combo.setVisible(tipo == "Prestador de Serviço")
        self.empresa_combo.setEnabled(tipo == "Prestador de Serviço")

    def _load_pessoa_data(self):
        self.tipo_combo.setCurrentText(self.pessoa_data["tipo"])
        self.nome_edit.setText(self.pessoa_data["nome"])
        self.cpf_edit.setText(self.pessoa_data["cpf"])
        self.funcao_edit.setText(self.pessoa_data["funcao"] or "")
        self.matricula_edit.setText(self.pessoa_data["matricula"] or "")
        self.representante_edit.setText(self.pessoa_data["representante"] or "")
        if self.pessoa_data["empresa_id"]:
            empresa = self.db_manager.fetch_one("SELECT nome FROM empresas WHERE id = ?", (self.pessoa_data["empresa_id"],))
            if empresa:
                self.empresa_combo.setCurrentText(empresa["nome"])

    def accept(self):
        nome = self.nome_edit.text().strip()
        cpf = self.cpf_edit.text().replace(".", "").replace("-", "").replace("_", "")
        
        if not nome:
            QMessageBox.warning(self, "Erro", "O campo Nome é obrigatório.")
            return
        if not validar_cpf(cpf):
            QMessageBox.warning(self, "Erro", "CPF inválido.")
            return

        tipo = self.tipo_combo.currentText()
        funcao = self.funcao_edit.text().strip() if tipo == "Funcionário" else None
        matricula = self.matricula_edit.text().strip() if tipo == "Funcionário" else None
        representante = self.representante_edit.text().strip() if tipo == "Visitante" else None
        empresa_id = self.empresa_combo.currentData() if tipo == "Prestador de Serviço" else None

        try:
            if self.pessoa_data:
                self.db_manager.execute(
                    """UPDATE pessoas SET tipo = ?, nome = ?, cpf = ?, funcao = ?, matricula = ?, representante = ?, empresa_id = ?
                       WHERE id = ?""",
                    (tipo, nome, cpf, funcao, matricula, representante, empresa_id, self.pessoa_data["id"])
                )
            else:
                self.db_manager.execute(
                    """INSERT INTO pessoas (tipo, nome, cpf, funcao, matricula, representante, empresa_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (tipo, nome, cpf, funcao, matricula, representante, empresa_id)
                )
            logging.debug(f"Pessoa salva: {nome}, CPF: {cpf}")
            super().accept()
        except Exception as e:
            logging.error(f"Erro ao salvar pessoa: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao salvar pessoa: {e}")

class EmpresaDialog(BaseDialog):
    def __init__(self, db_manager, parent=None, empresa_data=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.empresa_data = empresa_data
        self.setWindowTitle("Adicionar Empresa" if empresa_data is None else "Editar Empresa")
        self.setMinimumWidth(400)
        self.init_ui()
        if empresa_data:
            self._load_empresa_data()
        logging.debug("EmpresaDialog inicializado")

    def init_ui(self):
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.nome_edit = QLineEdit()
        form_layout.addRow("Nome da Empresa:", self.nome_edit)
        
        self.contato_edit = QLineEdit()
        form_layout.addRow("Contato:", self.contato_edit)
        
        self.telefone_edit = QLineEdit()
        self.telefone_edit.setInputMask("(00) 00000-0000;_")
        form_layout.addRow("Telefone:", self.telefone_edit)
        
        layout.addLayout(form_layout)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _load_empresa_data(self):
        self.nome_edit.setText(self.empresa_data["nome"])
        self.contato_edit.setText(self.empresa_data["contato"] or "")
        self.telefone_edit.setText(self.empresa_data["telefone"] or "")

    def accept(self):
        nome = self.nome_edit.text().strip()
        contato = self.contato_edit.text().strip() or None
        telefone = self.telefone_edit.text().replace("(", "").replace(")", "").replace("-", "").replace(" ", "").replace("_", "") or None
        
        if not nome:
            QMessageBox.warning(self, "Erro", "O campo Nome da Empresa é obrigatório.")
            return

        try:
            if self.empresa_data:
                self.db_manager.execute(
                    "UPDATE empresas SET nome = ?, contato = ?, telefone = ? WHERE id = ?",
                    (nome, contato, telefone, self.empresa_data["id"])
                )
            else:
                self.db_manager.execute(
                    "INSERT INTO empresas (nome, contato, telefone) VALUES (?, ?, ?)",
                    (nome, contato, telefone)
                )
            logging.debug(f"Empresa salva: {nome}")
            super().accept()
        except Exception as e:
            logging.error(f"Erro ao salvar empresa: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao salvar empresa: {e}")

class SettingsDialog(BaseDialog):
    def __init__(self, settings_manager, parent=None):
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.setWindowTitle("Configurações da Empresa")
        self.setMinimumWidth(400)
        self.init_ui()
        logging.debug("SettingsDialog inicializado")

    def init_ui(self):
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.company_name_edit = QLineEdit()
        self.company_name_edit.setText(self.settings_manager.value("Empresa/Nome", ""))
        form_layout.addRow("Nome da Empresa:", self.company_name_edit)
        
        self.logo_path_edit = QLineEdit()
        self.logo_path_edit.setText(self.settings_manager.value("Empresa/LogoPath", ""))
        self.logo_path_edit.setReadOnly(True)
        form_layout.addRow("Logotipo:", self.logo_path_edit)
        
        self.btn_select_logo = QPushButton("Selecionar Logotipo")
        self.btn_select_logo.clicked.connect(self.select_logo)
        form_layout.addRow(self.btn_select_logo)
        
        self.backup_path_edit = QLineEdit()
        self.backup_path_edit.setText(self.settings_manager.value("Backup/Path", ""))
        self.backup_path_edit.setReadOnly(True)
        form_layout.addRow("Pasta de Backup Automático:", self.backup_path_edit)
        
        self.btn_select_backup = QPushButton("Selecionar Pasta de Backup")
        self.btn_select_backup.clicked.connect(self.select_backup_path)
        form_layout.addRow(self.btn_select_backup)
        
        layout.addLayout(form_layout)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def select_logo(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Selecionar Logotipo", "",
                                                  "Imagens (*.png *.jpg *.jpeg *.bmp)")
        if file_name:
            self.logo_path_edit.setText(file_name)

    def select_backup_path(self):
        directory = QFileDialog.getExistingDirectory(self, "Selecionar Pasta de Backup Automático")
        if directory:
            self.backup_path_edit.setText(directory)

    def accept(self):
        self.settings_manager.setValue("Empresa/Nome", self.company_name_edit.text())
        self.settings_manager.setValue("Empresa/LogoPath", self.logo_path_edit.text())
        self.settings_manager.setValue("Backup/Path", self.backup_path_edit.text())
        super().accept()

class GerenciamentoGeralDialog(BaseDialog):
    data_updated = pyqtSignal() # Sinal para notificar a janela principal

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("Gerenciamento do Sistema")
        self.setMinimumSize(850, 600)
        self.init_ui()
        logging.debug("GerenciamentoGeralDialog inicializado")

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        self.pessoas_widget = GerenciarPessoasWidget(self.db_manager, self)
        self.pessoas_widget.data_updated.connect(self.data_updated.emit) # Conectar o sinal
        self.tab_widget.addTab(self.pessoas_widget, "Pessoas Cadastradas")

        self.empresas_widget = GerenciarEmpresasWidget(self.db_manager, self)
        self.empresas_widget.data_updated.connect(self.data_updated.emit) # Conectar o sinal
        self.tab_widget.addTab(self.empresas_widget, "Empresas Prestadoras")

class PesquisarDiaDialog(BaseDialog):
    def __init__(self, db_manager, settings_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        self.setWindowTitle("Pesquisa por Dia")
        self.setMinimumSize(900, 600) # Aumentar largura para nova coluna
        self.init_ui()
        logging.debug("PesquisarDiaDialog inicializado")

    def init_ui(self):
        layout = QVBoxLayout(self)

        controls_layout = QHBoxLayout()
        self.date_edit = QDateEdit(QtCore.QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        btn_search = QPushButton("Buscar")
        controls_layout.addWidget(QLabel("Data:"))
        controls_layout.addWidget(self.date_edit)
        controls_layout.addWidget(btn_search)
        controls_layout.addStretch()
        layout.addLayout(controls_layout)

        self.table = QTableWidget(0, 5) # 5 colunas agora
        self.table.setHorizontalHeaderLabels(["Nome", "Detalhe", "Entrada", "Saída", "Permanência"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        action_layout = QHBoxLayout()
        self.btn_pdf = QPushButton("Gerar PDF do Resultado")
        self.btn_pdf.setEnabled(False)
        action_layout.addStretch()
        action_layout.addWidget(self.btn_pdf)
        layout.addLayout(action_layout)

        btn_search.clicked.connect(self.buscar)
        self.btn_pdf.clicked.connect(self.gerar_pdf)
        self.resultados_pdf = []
        self.total_pessoas_unicas = 0

    def buscar(self):
        self.table.setRowCount(0)
        self.resultados_pdf = []
        qdate = self.date_edit.date().toPyDate()
        dstr = qdate.strftime("%Y-%m-%d")

        query = """SELECT p.nome, p.funcao, p.representante, p.tipo, h.entrada, h.saida, e.nome AS nome_empresa
                FROM historico h 
                JOIN pessoas p ON h.pessoa_id = p.id
                LEFT JOIN empresas e ON p.empresa_id = e.id
                WHERE date(h.entrada) = ?
                ORDER BY h.entrada"""
        rows = self.db_manager.fetch_all(query, (dstr,))

        if not rows:
            QMessageBox.information(self, "Aviso", f"Nenhum registro encontrado para a data {dstr}.")
        
        total_pessoas_unicas_query = "SELECT COUNT(DISTINCT pessoa_id) FROM historico WHERE date(entrada) = ?"
        self.total_pessoas_unicas = self.db_manager.fetch_one(total_pessoas_unicas_query, (dstr,))[0]
        
        for row in rows:
            row_pos = self.table.rowCount()
            self.table.insertRow(row_pos)
            
            if row["tipo"].lower() == 'prestador de serviço' and row["nome_empresa"]:

                detalhe = row["nome_empresa"]
            else:
                detalhe = row["funcao"] or row["representante"] or row["tipo"].capitalize()

            entrada_f = iso_to_display(row["entrada"])
            saida_f = iso_to_display(row["saida"]) if row["saida"] else "Ainda no Local"
            permanencia = calcular_permanencia(row["entrada"], row["saida"]) if row["saida"] else ""

            self.table.setItem(row_pos, 0, QTableWidgetItem(row["nome"]))
            self.table.setItem(row_pos, 1, QTableWidgetItem(detalhe))
            self.table.setItem(row_pos, 2, QTableWidgetItem(entrada_f))
            self.table.setItem(row_pos, 3, QTableWidgetItem(saida_f))
            self.table.setItem(row_pos, 4, QTableWidgetItem(permanencia))

            self.resultados_pdf.append([row["nome"], detalhe, entrada_f, saida_f, permanencia])

        self.btn_pdf.setEnabled(len(rows) > 0)

    def gerar_pdf(self):
        qdate = self.date_edit.date().toPyDate()
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar PDF",
            f"Registro_de_portaria_{qdate.strftime('%Y%m%d')}.pdf",
            "PDF files (*.pdf)"
        )

        if not filename: 
            return

        try:
            report = ReportGenerator(filename, self.settings_manager, report_main_title="Registro de portaria digital")
            report.generate(f"Registros do dia {qdate.strftime('%d/%m/%Y')}", self.resultados_pdf, total_pessoas=self.total_pessoas_unicas)



            QMessageBox.information(self, "Sucesso", f"PDF salvo em: {filename}")
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Gerar PDF", f"Não foi possível gerar o arquivo: {e}")


class GerenciarPessoasWidget(QtWidgets.QWidget):
    data_updated = pyqtSignal() # Sinal para notificar a janela principal

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        self.table = QTableWidget(0, 8) # Aumentar para 8 colunas (ID, Biometria, Tipo, Nome, CPF, Função, Matrícula, Detalhe/Empresa)
        self.table.setHorizontalHeaderLabels(["ID", "Biometria", "Tipo", "Nome", "CPF", "Função", "Matrícula", "Detalhe/Empresa"])
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnHidden(0, True) # Esconder coluna ID
        layout.addWidget(self.table)
        
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Adicionar Nova Pessoa")
        self.btn_edit = QPushButton("Editar Selecionada")
        self.btn_del = QPushButton("Deletar Selecionada")
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_del)
        layout.addLayout(btn_layout)
        
        self.btn_add.clicked.connect(self.adicionar)
        self.btn_edit.clicked.connect(self.editar)
        self.btn_del.clicked.connect(self.deletar)
        self.atualizar_tabela()

    def atualizar_tabela(self):
        try:
            query = """SELECT p.id, p.biometria, p.tipo, p.nome, p.cpf, p.funcao, p.matricula, p.representante, e.nome AS empresa_nome
                       FROM pessoas p
                       LEFT JOIN empresas e ON p.empresa_id = e.id
                       ORDER BY p.nome"""
            rows = self.db_manager.fetch_all(query)

            self.table.setRowCount(0)
            for row in rows:
                row_position = self.table.rowCount()
                self.table.insertRow(row_position)
                
                detalhe = ""
                if row["tipo"].lower() == 'funcionário':
                    detalhe = row["funcao"] or ""
                elif row["tipo"].lower() == 'visitante':
                    detalhe = row["representante"] or ""
                elif row["tipo"].lower() == 'prestador de serviço':
                    detalhe = row["empresa_nome"] or ""

                self.table.setItem(row_position, 0, QTableWidgetItem(str(row["id"]))) # ID
                self.table.setItem(row_position, 1, QTableWidgetItem(row["biometria"] or "")) # Biometria
                self.table.setItem(row_position, 2, QTableWidgetItem(row["tipo"]))
                self.table.setItem(row_position, 3, QTableWidgetItem(row["nome"]))
                self.table.setItem(row_position, 4, QTableWidgetItem(row["cpf"]))
                self.table.setItem(row_position, 5, QTableWidgetItem(row["funcao"] or ""))
                self.table.setItem(row_position, 6, QTableWidgetItem(row["matricula"] or ""))
                self.table.setItem(row_position, 7, QTableWidgetItem(detalhe))
                
            self.table.resizeColumnsToContents()
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(3, QHeaderView.Stretch) # Coluna Nome estica
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Falha ao carregar pessoas: {e}")

    def adicionar(self):
        dlg = PessoaDialog(self.db_manager, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self.atualizar_tabela()
            self.data_updated.emit()

    def editar(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Aviso", "Selecione uma pessoa para editar.")
            return

        row = selected[0].row()
        pessoa_id = int(self.table.item(row, 0).text())
        
        try:
            pessoa_data = self.db_manager.fetch_one("SELECT * FROM pessoas WHERE id = ?", (pessoa_id,))

            if not pessoa_data:
                QMessageBox.critical(self, "Erro", "Dados da pessoa não encontrados.")
                return

            dlg = PessoaDialog(self.db_manager, parent=self, pessoa_data=dict(pessoa_data))
            if dlg.exec_() == QDialog.Accepted:
                self.atualizar_tabela()
                self.data_updated.emit()
        
        except Exception as e:
            QMessageBox.critical(self, "Erro de Edição", f"Não foi possível iniciar a edição: {e}")

    def deletar(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Aviso", "Selecione uma pessoa para deletar.")
            return
            
        row = selected[0].row()
        pessoa_id = int(self.table.item(row, 0).text())
        nome = self.table.item(row, 3).text()

        # Verifica se há registros de histórico para a pessoa
        count_historico = self.db_manager.fetch_one("SELECT COUNT(*) FROM historico WHERE pessoa_id = ?", (pessoa_id,))[0]
        
        if count_historico > 0:
            QMessageBox.warning(self, "Aviso", 
                               f"Não é possível deletar \'{nome}\'. Existem registros de histórico vinculados a esta pessoa.\n" \
                               "Por favor, remova os registros de histórico primeiro ou edite a pessoa.")
            return
            
        reply = QMessageBox.question(self, "Confirmar Deleção", 
                                    f"Tem certeza que deseja deletar a pessoa {nome}?", 
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db_manager.execute("DELETE FROM pessoas WHERE id = ?", (pessoa_id,))
                self.atualizar_tabela()
                self.data_updated.emit()
                QMessageBox.information(self, "Sucesso", f"{nome} foi deletada.")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Não foi possível deletar a pessoa: {e}")


class GerenciarEmpresasWidget(QtWidgets.QWidget):
    data_updated = pyqtSignal() # Sinal para notificar a janela principal

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Nome da Empresa", "Contato", "Telefone"])
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnHidden(0, True)
        layout.addWidget(self.table)
        
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Adicionar Nova Empresa")
        self.btn_edit = QPushButton("Editar Selecionada")
        self.btn_del = QPushButton("Deletar Selecionada")
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_del)
        layout.addLayout(btn_layout)
        
        self.btn_add.clicked.connect(self.adicionar)
        self.btn_edit.clicked.connect(self.editar)
        self.btn_del.clicked.connect(self.deletar)
        self.atualizar_tabela()

    def atualizar_tabela(self):
        try:
            rows = self.db_manager.fetch_all("SELECT id, nome, contato, telefone FROM empresas ORDER BY nome")

            self.table.setRowCount(0)
            for row in rows:
                row_position = self.table.rowCount()
                self.table.insertRow(row_position)
                self.table.setItem(row_position, 0, QTableWidgetItem(str(row["id"])))
                self.table.setItem(row_position, 1, QTableWidgetItem(row["nome"]))
                self.table.setItem(row_position, 2, QTableWidgetItem(row["contato"] or ""))
                self.table.setItem(row_position, 3, QTableWidgetItem(row["telefone"] or ""))
                
            self.table.resizeColumnsToContents()
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(1, QHeaderView.Stretch)
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Falha ao carregar empresas: {e}")

    def adicionar(self):
        dlg = EmpresaDialog(self.db_manager, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self.atualizar_tabela()
            self.data_updated.emit()

    def editar(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Aviso", "Selecione uma empresa para editar.")
            return

        row = selected[0].row()
        empresa_id = int(self.table.item(row, 0).text())
        
        try:
            empresa_data = self.db_manager.fetch_one("SELECT id, nome, contato, telefone FROM empresas WHERE id = ?", (empresa_id,))

            if not empresa_data:
                QMessageBox.critical(self, "Erro", "Dados da empresa não encontrados.")
                return

            dlg = EmpresaDialog(self.db_manager, parent=self, empresa_data=dict(empresa_data))
            if dlg.exec_() == QDialog.Accepted:
                self.atualizar_tabela()
                self.data_updated.emit()
        
        except Exception as e:
            QMessageBox.critical(self, "Erro de Edição", f"Não foi possível iniciar a edição: {e}")

    def deletar(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Aviso", "Selecione uma empresa para deletar.")
            return
            
        row = selected[0].row()
        empresa_id = int(self.table.item(row, 0).text())
        nome = self.table.item(row, 1).text()

        count = self.db_manager.fetch_one("SELECT COUNT(*) FROM pessoas WHERE empresa_id = ?", (empresa_id,))[0]
        
        if count > 0:
            QMessageBox.warning(self, "Aviso", 
                               f"Não é possível deletar \'{nome}\'. Há {count} pessoa(s) Prestadora(s) de Serviço vinculada(s) a esta empresa.")
            return
            
        reply = QMessageBox.question(self, "Confirmar Deleção", 
                                    f"Tem certeza que deseja deletar a empresa {nome}?", 
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db_manager.execute("DELETE FROM empresas WHERE id = ?", (empresa_id,))
                self.atualizar_tabela()
                self.data_updated.emit()
                QMessageBox.information(self, "Sucesso", f"{nome} foi deletada.")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Não foi possível deletar a empresa: {e}")




from PyQt5 import QtWidgets, QtCore
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView
)

class BaseManagementWidget(QWidget):
    data_updated = QtCore.pyqtSignal()

    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.init_ui()
        self.load_data()

    def init_ui(self):
        raise NotImplementedError("Subclasses devem implementar init_ui")

    def load_data(self):
        raise NotImplementedError("Subclasses devem implementar load_data")

    def add_item(self):
        raise NotImplementedError("Subclasses devem implementar add_item")

    def edit_item(self):
        raise NotImplementedError("Subclasses devem implementar edit_item")

    def delete_item(self):
        raise NotImplementedError("Subclasses devem implementar delete_item")

class GerenciarPessoasWidget(BaseManagementWidget):
    def __init__(self, conn, parent=None):
        super().__init__(conn, parent)
        self.setWindowTitle("Gerenciar Pessoas")

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filtrar pessoas...")
        self.filter_input.textChanged.connect(self.filter_data)
        layout.addWidget(self.filter_input)

        self.table_pessoas = QTableWidget()
        self.table_pessoas.setColumnCount(7)
        self.table_pessoas.setHorizontalHeaderLabels(["ID", "Tipo", "Nome", "CPF", "Função/Detalhe", "Matrícula/Empresa", "Ações"])
        self.table_pessoas.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_pessoas.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table_pessoas)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Adicionar Pessoa")
        self.btn_edit = QPushButton("Editar Pessoa")
        self.btn_delete = QPushButton("Excluir Pessoa")

        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        layout.addLayout(btn_layout)

    def load_data(self):
        self.table_pessoas.setRowCount(0)
        pessoas = self.conn.cursor().execute(
            """SELECT p.id, p.tipo, p.nome, p.cpf, p.funcao, p.matricula, p.representante, e.nome as empresa_nome
               FROM pessoas p LEFT JOIN empresas e ON p.empresa_id = e.id ORDER BY p.nome"""
        ).fetchall()

        for row_idx, pessoa in enumerate(pessoas):
            self.table_pessoas.insertRow(row_idx)
            self.table_pessoas.setItem(row_idx, 0, QTableWidgetItem(str(pessoa["id"])))
            self.table_pessoas.setItem(row_idx, 1, QTableWidgetItem(pessoa["tipo"]))
            self.table_pessoas.setItem(row_idx, 2, QTableWidgetItem(pessoa["nome"]))
            self.table_pessoas.setItem(row_idx, 3, QTableWidgetItem(pessoa["cpf"] or ""))

            detalhe = ""
            if pessoa["tipo"] == "Funcionário":
                detalhe = pessoa["funcao"] or ""
                matricula_empresa = pessoa["matricula"] or ""
            elif pessoa["tipo"] == "Visitante":
                detalhe = pessoa["representante"] or ""
                matricula_empresa = ""
            elif pessoa["tipo"] == "Prestador de Serviço":
                detalhe = pessoa["empresa_nome"] or ""
                matricula_empresa = ""
            
            self.table_pessoas.setItem(row_idx, 4, QTableWidgetItem(detalhe))
            self.table_pessoas.setItem(row_idx, 5, QTableWidgetItem(matricula_empresa))
            self.table_pessoas.setItem(row_idx, 6, QTableWidgetItem("Editar/Excluir"))

    def filter_data(self, text):
        for row in range(self.table_pessoas.rowCount()):
            match = False
            for col in range(self.table_pessoas.columnCount() - 1):
                item = self.table_pessoas.item(row, col)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table_pessoas.setRowHidden(row, not match)

    def add_item(self):
        from dialogs import PessoaDialog
        dialog = PessoaDialog(self.conn, self)
        if dialog.exec_():
            self.load_data()
            self.data_updated.emit()

    def edit_item(self):
        from dialogs import PessoaDialog
        selected_rows = self.table_pessoas.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Editar Pessoa", "Selecione uma pessoa para editar.")
            return
        
        row = selected_rows[0].row()
        pessoa_id = int(self.table_pessoas.item(row, 0).text())
        
        pessoa_data = self.conn.cursor().execute(
            "SELECT * FROM pessoas WHERE id = ?", (pessoa_id,)
        ).fetchone()
        if pessoa_data:
            dialog = PessoaDialog(self.conn, self, pessoa_data=pessoa_data)
            if dialog.exec_():
                self.load_data()
                self.data_updated.emit()

    def delete_item(self):
        selected_rows = self.table_pessoas.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Excluir Pessoa", "Selecione uma pessoa para excluir.")
            return
        
        row = selected_rows[0].row()
        pessoa_id = int(self.table_pessoas.item(row, 0).text())
        pessoa_nome = self.table_pessoas.item(row, 2).text()

        reply = QMessageBox.question(self, "Confirmar Exclusão",
                                     f"Tem certeza que deseja excluir a pessoa '{pessoa_nome}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.conn.cursor().execute("DELETE FROM pessoas WHERE id = ?", (pessoa_id,))
                self.conn.commit()
                QMessageBox.information(self, "Excluir Pessoa", "Pessoa excluída com sucesso!")
                self.load_data()
                self.data_updated.emit()
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Erro ao excluir pessoa: {e}")

class GerenciarEmpresasWidget(BaseManagementWidget):
    def __init__(self, conn, parent=None):
        super().__init__(conn, parent)
        self.setWindowTitle("Gerenciar Empresas")

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filtrar empresas...")
        self.filter_input.textChanged.connect(self.filter_data)
        layout.addWidget(self.filter_input)

        self.table_empresas = QTableWidget()
        self.table_empresas.setColumnCount(4)
        self.table_empresas.setHorizontalHeaderLabels(["ID", "Nome", "Contato", "Telefone"])
        self.table_empresas.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_empresas.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table_empresas)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Adicionar Empresa")
        self.btn_edit = QPushButton("Editar Empresa")
        self.btn_delete = QPushButton("Excluir Empresa")

        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        layout.addLayout(btn_layout)

    def load_data(self):
        self.table_empresas.setRowCount(0)
        empresas = self.conn.cursor().execute("SELECT id, nome, contato, telefone FROM empresas ORDER BY nome").fetchall()

        for row_idx, empresa in enumerate(empresas):
            self.table_empresas.insertRow(row_idx)
            self.table_empresas.setItem(row_idx, 0, QTableWidgetItem(str(empresa["id"])))
            self.table_empresas.setItem(row_idx, 1, QTableWidgetItem(empresa["nome"] or ""))
            self.table_empresas.setItem(row_idx, 2, QTableWidgetItem(empresa["contato"] or ""))
            self.table_empresas.setItem(row_idx, 3, QTableWidgetItem(empresa["telefone"] or ""))

    def filter_data(self, text):
        for row in range(self.table_empresas.rowCount()):
            match = False
            for col in range(self.table_empresas.columnCount()):
                item = self.table_empresas.item(row, col)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table_empresas.setRowHidden(row, not match)

    def add_item(self):
        from dialogs import EmpresaDialog
        dialog = EmpresaDialog(self.conn, self)
        if dialog.exec_():
            self.load_data()
            self.data_updated.emit()

    def edit_item(self):
        from dialogs import EmpresaDialog
        selected_rows = self.table_empresas.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Editar Empresa", "Selecione uma empresa para editar.")
            return
        
        row = selected_rows[0].row()
        empresa_id = int(self.table_empresas.item(row, 0).text())
        
        empresa_data = self.conn.cursor().execute("SELECT * FROM empresas WHERE id = ?", (empresa_id,)).fetchone()
        if empresa_data:
            dialog = EmpresaDialog(self.conn, self, empresa_data=empresa_data)
            if dialog.exec_():
                self.load_data()
                self.data_updated.emit()

    def delete_item(self):
        selected_rows = self.table_empresas.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Excluir Empresa", "Selecione uma empresa para excluir.")
            return
        
        row = selected_rows[0].row()
        empresa_id = int(self.table_empresas.item(row, 0).text())
        empresa_nome = self.table_empresas.item(row, 1).text()

        pessoas_vinculadas = self.conn.cursor().execute("SELECT COUNT(*) FROM pessoas WHERE empresa_id = ?", (empresa_id,)).fetchone()[0]
        if pessoas_vinculadas > 0:
            QMessageBox.warning(self, "Erro de Exclusão", f"Não é possível excluir a empresa '{empresa_nome}' pois há {pessoas_vinculadas} pessoa(s) vinculada(s) a ela.")
            return

        reply = QMessageBox.question(self, "Confirmar Exclusão",
                                     f"Tem certeza que deseja excluir a empresa '{empresa_nome}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.conn.cursor().execute("DELETE FROM empresas WHERE id = ?", (empresa_id,))
                self.conn.commit()
                QMessageBox.information(self, "Excluir Empresa", "Empresa excluída com sucesso!")
                self.load_data()
                self.data_updated.emit()
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Erro ao excluir empresa: {e}")
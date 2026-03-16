
import json
import urllib.parse
import tempfile
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from datetime import datetime

from database import DatabaseManager
from config import SettingsManager
from report import ReportGenerator
from utils import iso_to_display, get_lan_ip, calcular_permanencia

class WebHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, db_manager=None, settings_manager=None, **kwargs):
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            # O bloco 'with' e seu conteúdo devem estar identados corretamente
            with open("portaria_digital/templates/index.html", "rb") as f:
                html_content = f.read()  # Esta linha agora está dentro do 'with'
            # Esta linha está corretamente dentro do 'if self.path == '/' e após o 'with'
            self.wfile.write(html_content)
        elif self.path == '/api/pessoas_no_local':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            data = self.get_pessoas_no_local()
            self.wfile.write(json.dumps(data).encode())
        elif self.path.startswith('/api/relatorio'):
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            data_inicio = params.get('data_inicio', [''])[0]
            data_fim = params.get('data_fim', [''])[0]

            if not data_inicio or not data_fim:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Erro: Data de inicio e fim sao obrigatorias.")
                return

            try:
                pdf_data = self.generate_pdf_report(data_inicio, data_fim)
                self.send_response(200)
                self.send_header('Content-type', 'application/pdf')
                self.send_header('Content-Disposition', 'attachment; filename="registro_portaria.pdf"')
                self.end_headers()
                self.wfile.write(pdf_data)
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(f"Erro ao gerar relatório: {e}".encode())
        elif self.path == '/api/company_info':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            info = self.get_company_info()
            self.wfile.write(json.dumps(info).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def get_pessoas_no_local(self):
        query = """SELECT p.nome, p.funcao, p.representante, p.tipo, h.entrada, e.nome AS nome_empresa
                     FROM historico h 
                     JOIN pessoas p ON h.pessoa_id = p.id
                     LEFT JOIN empresas e ON p.empresa_id = e.id
                     WHERE h.saida IS NULL ORDER BY h.entrada"""
        pessoas = self.db_manager.fetch_all(query)
        
        result = []
        for row in pessoas:
            detalhe = ""
            if row['tipo'].lower() == 'prestador de serviço' and row['nome_empresa']:
                detalhe = row['nome_empresa']
            else:
                detalhe = row['funcao'] or row['representante'] or row['tipo'].capitalize()
            result.append({
                'nome': row['nome'],
                'detalhe': detalhe,
                'entrada': iso_to_display(row['entrada'])
            })
        return result

    def generate_pdf_report(self, data_inicio, data_fim):
        data_inicio_iso = f"{data_inicio} 00:00:00"
        data_fim_iso = f"{data_fim} 23:59:59"

        query = """SELECT p.nome, p.funcao, p.representante, p.tipo, h.entrada, h.saida, e.nome AS nome_empresa
                     FROM historico h 
                     JOIN pessoas p ON h.pessoa_id = p.id
                     LEFT JOIN empresas e ON p.empresa_id = e.id
                     WHERE h.entrada BETWEEN ? AND ?
                     ORDER BY h.entrada"""
        rows = self.db_manager.fetch_all(query, (data_inicio_iso, data_fim_iso))
        
        data = []
        for row in rows:
            if row['tipo'].lower() == 'prestador de serviço' and row['nome_empresa']:
                detalhe = row['nome_empresa']
            else:
                detalhe = row['funcao'] or row['representante'] or row['tipo'].capitalize()

            entrada = iso_to_display(row['entrada'])
            saida = iso_to_display(row['saida']) if row['saida'] else "Ainda no Local"
            permanencia = calcular_permanencia(row['entrada'], row['saida']) if row['saida'] else ""
            data.append([row['nome'], detalhe, entrada, saida, permanencia])
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            report_title = "Registro de Portaria"
            generator = ReportGenerator(tmp_file.name, self.settings_manager, report_title)
            
            # Adicionar cabeçalho da tabela com a nova coluna Permanência
            header = [
                generator.styles["Normal"].clone('normal'),
                generator.styles["Normal"].clone('normal'),
                generator.styles["Normal"].clone('normal'),
                generator.styles["Normal"].clone('normal'),
                generator.styles["Normal"].clone('normal') # Nova coluna
            ]
            header[0].text = "<b>Nome</b>"
            header[1].text = "<b>Detalhe</b>"
            header[2].text = "<b>Entrada</b>"
            header[3].text = "<b>Saída</b>"
            header[4].text = "<b>Permanência</b>"

            # Passar o cabeçalho e os dados para o gerador de relatório
            generator.generate("", [header] + data)
            
            with open(tmp_file.name, 'rb') as pdf_file:
                pdf_data = pdf_file.read()
            
            os.unlink(tmp_file.name)
            
            return pdf_data

    def get_company_info(self):
        company_name = self.settings_manager.value("Empresa/Nome", "Empresa")
        logo_path = self.settings_manager.value("Empresa/LogoPath", "")
        logo_base64 = ""
        if logo_path and os.path.exists(logo_path):
            try:
                import base64
                with open(logo_path, "rb") as logo_file:
                    logo_base64 = base64.b64encode(logo_file.read()).decode('utf-8')
            except Exception:
                pass
        return {
            'company_name': company_name,
            'logo_base64': logo_base64
        }

class WebServer:
    def __init__(self, settings_manager, db_manager, port=8080):
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        self.port = port
        self.server = None
        self.thread = None
        self.local_url = ""
        self.lan_info_text = ""

    def start(self):
        def handler(*args, **kwargs):
            return WebHandler(*args, db_manager=self.db_manager, settings_manager=self.settings_manager, **kwargs)
        
        self.server = HTTPServer(('0.0.0.0', self.port), handler)
        self.thread = Thread(target=self.server.serve_forever)
        self.thread.daemon = True
        self.thread.start()
        
        self.local_url = f"http://localhost:{self.port}"
        lan_ip = get_lan_ip()
        self.lan_info_text = f"Acesse na rede (LAN) em {lan_ip}:{self.port}"
        return self.local_url, self.lan_info_text

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()

    def get_server_url(self):
        return self.local_url

    def get_lan_info(self):
        return self.lan_info_text


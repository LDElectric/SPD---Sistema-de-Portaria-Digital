from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, Frame
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch
from datetime import datetime
import os

class ReportGenerator:
    def __init__(self, filename, settings, report_main_title="Relatório de Registros"):
        self.filename = filename
        self.settings = settings
        self.report_main_title = report_main_title
        self.doc = SimpleDocTemplate(self.filename, pagesize=A4,
                                     rightMargin=inch/2, leftMargin=inch/2,
                                     topMargin=2.0*inch, bottomMargin=inch/2) 
        self.styles = getSampleStyleSheet()
        self.elements = []
        
    def _header_footer(self, canvas, doc):
        canvas.saveState()
        company_name = self.settings.value("Empresa/Nome", "")
        logo_path = self.settings.value("Empresa/LogoPath", "")
        
        styles = getSampleStyleSheet()
        
        style_company = styles["Normal"]
        style_company.fontSize = 18
        style_company.fontName = "Helvetica-Bold"
        style_company.alignment = 1  # CENTER
        
        style_report = styles["Normal"]
        style_report.fontSize = 16
        style_report.fontName = "Helvetica-Bold"
        style_report.alignment = 1  # CENTER
        
        current_date_str = datetime.now().strftime("%d/%m/%Y")
        
        header_text = [
            Paragraph(f"<b>{company_name}</b>", style_company),
            Spacer(1, 0.1 * inch),
            Spacer(1, 0.1 * inch),
            Paragraph(f"<b>{self.report_main_title} ({current_date_str})</b>", style_report),
        ]
        
        logo_cell = None
        if logo_path and os.path.exists(logo_path):
            try:
                img = Image(logo_path, width=1.5*inch, height=1.5*inch)
                img.hAlign = 'CENTER'
                logo_cell = img
            except Exception:
                pass
        
        if logo_cell:
            data = [[logo_cell, header_text]]
            col_widths = [1.5*inch, doc.width - 1.5*inch]
        else:
            data = [["", header_text]]
            col_widths = [0, doc.width] 

        header_table = Table(data, colWidths=col_widths)
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, 0), 'LEFT'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ]))
        
        frame = Frame(doc.leftMargin, doc.height + doc.topMargin - 1.8*inch, doc.width, 1.8*inch,
                      leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0,
                      showBoundary=0)
                      
        frame.addFromList([header_table], canvas)

        canvas.setFont('Helvetica', 9)
        canvas.drawString(inch, 0.5 * inch, f"Página {doc.page}")
        canvas.restoreState()

    def generate(self, title_text, data, total_pessoas=None):
        total_pessoas = total_pessoas if total_pessoas is not None else len(data)
        
        styles = getSampleStyleSheet()
        style_table_cell = styles["Normal"]
        style_table_cell.fontSize = 9
        style_table_cell.alignment = 0  # Alinhamento padrão à esquerda
        
        style_total = styles["Normal"]
        style_total.fontSize = 9
        style_total.fontName = "Helvetica-Bold"
        style_total.alignment = 0  # LEFT

        self.elements.append(Spacer(1, 0.3*inch)) 

        # Ajustar col_widths para 5 colunas
        col_widths = [2.0*inch, 1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch]
        
        stringified_data = []
        for row in data:
            new_row = []
            for item in row:
                text = str(item) if item is not None else ""
                new_row.append(Paragraph(text, style_table_cell))
            stringified_data.append(new_row)

        # Cabeçalho da tabela
        header = [
            Paragraph("<b>Nome</b>", style_table_cell), 
            Paragraph("<b>Detalhe</b>", style_table_cell), 
            Paragraph("<b>Entrada</b>", style_table_cell), 
            Paragraph("<b>Saída</b>", style_table_cell),
            Paragraph("<b>Permanência</b>", style_table_cell)
        ]

        # Linha de total de pessoas
        total_pessoas_row = [
            Paragraph("<b>Total de Pessoas que Entraram no Dia</b>", style_total),
            Paragraph(str(total_pessoas), style_total),
            Paragraph("", style_total),
            Paragraph("", style_total),
            Paragraph("", style_total)
        ]

        # Dados da tabela, incluindo a linha de total
        table_data = [header] + stringified_data
        if stringified_data:
            table_data += [total_pessoas_row]
        
        if not stringified_data:
            no_data_paragraph = Paragraph("Nenhum registro encontrado para o dia selecionado.", style_total)
            self.elements.append(no_data_paragraph)
        else:
            table = Table(table_data, colWidths=col_widths)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),  # Fundo para total de pessoas
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),    # Negrito para total de pessoas
            ]))
            self.elements.append(table)
        
        self.doc.build(self.elements, onFirstPage=self._header_footer, onLaterPages=self._header_footer)
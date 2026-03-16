# Registro de Portaria Digital

Sistema para controle de entrada e saída de pessoas em portarias, com interface gráfica em PyQt5 e servidor web integrado para consulta intranet.

## Funcionalidades

- Registro de entrada e saída de pessoas (Funcionários, Visitantes, Prestadores de Serviço).
- Gerenciamento de cadastros de pessoas e empresas.
- Pesquisa de acessos por dia.
- Interface Intranet para consulta em tempo real das pessoas no local.
- Geração de relatórios em PDF.
- Sistema de backup automático e manual.

## Tecnologias Utilizadas

- **Python 3**
- **PyQt5** (Interface Gráfica)
- **SQLite** (Banco de Dados)
- **ReportLab** (Geração de PDFs)
- **HTTP Server** (Servidor Web Intranet)

## Como Executar

1. Certifique-se de ter o Python instalado.
2. Instale as dependências necessárias:
   ```bash
   pip install PyQt5 reportlab
   ```
3. Execute o programa principal:
   ```bash
   python main.py
   ```

## Licença

Este software possui uma licença restrita. Veja o arquivo `LICENSE` para mais detalhes. O uso comercial é proibido.

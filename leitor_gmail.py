import imaplib
import email
from email.header import decode_header, make_header
from email.message import EmailMessage
import os
import re
import smtplib
import unicodedata
from datetime import datetime
from html import unescape
import requests

ARQUIVO_DOTENV = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def carregar_dotenv(caminho_arquivo):
    if not os.path.exists(caminho_arquivo):
        return
    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            chave = chave.strip()
            valor = valor.strip().strip('"').strip("'")
            os.environ[chave] = valor


carregar_dotenv(ARQUIVO_DOTENV)


# ================= CONFIGURAÇÕES =================
EMAIL_CONTA = os.getenv("EMAIL_CONTA", "")
EMAIL_SENHA = re.sub(r"\s+", "", os.getenv("EMAIL_SENHA", ""))
TOKEN_ACESSORIAS = os.getenv("TOKEN_ACESSORIAS", "")
CAMINHO_REDE = os.getenv("CAMINHO_REDE", r"\\Serv-dados\arquivo acessorias")
CAMINHO_LOGS = os.getenv("CAMINHO_LOGS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"))
ASSUNTO_GATILHO = os.getenv("ASSUNTO_GATILHO", "CAPA DO PROCESSO")
MARCADOR_GMAIL = os.getenv("MARCADOR_GMAIL", "Pasta Criada")
EMAIL_RELATORIO_DESTINO = os.getenv("EMAIL_RELATORIO_DESTINO", "sthefane.suporte@contas.com.br")
ENVIAR_RELATORIO_EMAIL = os.getenv("ENVIAR_RELATORIO_EMAIL", "1").strip().lower() in (
    "1",
    "true",
    "t",
    "sim",
    "s",
    "yes",
    "y",
)
PALAVRAS_CHAVE_CORPO = (
    "constituicao",
    "constistuicao",
    "constustituicao",
    "migracao",
)
SUBPASTAS_PADRAO = (
    "Fiscal",
    "Pessoal",
    "Contábil",
    "Regularização Fiscal",
)
FISCAL_ANO_PADRAO = os.getenv("FISCAL_ANO_PADRAO", "2026").strip() or "2026"
FISCAL_MESES_PADRAO = tuple(f"{mes:02d}" for mes in range(1, 13))
SUBPASTAS_MENSAIS_FISCAL = (
    "APURAÇÕES",
    "DECLARAÇÕES",
    "DIVERSOS",
)
SUBPASTAS_DIVERSOS_FISCAL = (
    "CONSULTA PENDENCIAS",
    "CONVERSAS IMPORTANTES",
    "DOSSIÊ",
    "FISCALIZAÇÃO",
    "MALHA FISCAL",
    "ONBOARDING",
    "PARCELAMENTOS",
    "PROCESSOS",
    "PROTOCOLOS INTERNOS",
    "SUPERVISAO",
)
# =================================================


def validar_configuracao():
    campos_obrigatorios = {
        "EMAIL_CONTA": EMAIL_CONTA,
        "EMAIL_SENHA": EMAIL_SENHA,
        "TOKEN_ACESSORIAS": TOKEN_ACESSORIAS,
        "CAMINHO_REDE": CAMINHO_REDE,
    }
    faltando = [campo for campo, valor in campos_obrigatorios.items() if not valor]
    if faltando:
        print(f"Erro: Configuração ausente no .env: {', '.join(faltando)}")
        return False
    if len(EMAIL_SENHA) != 16 or not EMAIL_SENHA.isalnum():
        print("Erro: EMAIL_SENHA inválida no .env. Use a senha de app de 16 caracteres sem espaços.")
        return False
    return True

def obter_caminhos_log(instante=None):
    instante = instante or datetime.now()
    data_ref = instante.strftime("%Y-%m-%d")
    mes_ref = instante.strftime("%Y-%m")
    ano_semana_iso, numero_semana_iso, _ = instante.isocalendar()
    semana_ref = f"{ano_semana_iso}-W{numero_semana_iso:02d}"
    caminho_log_diario = os.path.join(CAMINHO_LOGS, f"automacao_{data_ref}.txt")
    caminho_log_mensal = os.path.join(CAMINHO_LOGS, f"automacao_{mes_ref}.txt")
    caminho_log_semanal = os.path.join(CAMINHO_LOGS, f"automacao_{semana_ref}.txt")
    return caminho_log_diario, caminho_log_mensal, caminho_log_semanal

def registrar_log_automacao(mensagem, instante=None):
    instante = instante or datetime.now()
    linha = f"{instante.strftime('%Y-%m-%d %H:%M:%S')} | {mensagem}\n"

    try:
        os.makedirs(CAMINHO_LOGS, exist_ok=True)
        caminho_log_diario, caminho_log_mensal, caminho_log_semanal = obter_caminhos_log(instante)

        for caminho_log in (caminho_log_diario, caminho_log_mensal, caminho_log_semanal):
            with open(caminho_log, "a", encoding="utf-8") as arquivo_log:
                arquivo_log.write(linha)
    except Exception as e:
        print(f"Aviso Log: falha ao registrar log ({e})")

def obter_chave_semana_iso(instante=None):
    instante = instante or datetime.now()
    ano_semana_iso, numero_semana_iso, _ = instante.isocalendar()
    return f"{ano_semana_iso}-W{numero_semana_iso:02d}"

def obter_caminho_controle_envio_semanal():
    return os.path.join(CAMINHO_LOGS, "ultimo_envio_relatorio_semanal.txt")

def deve_enviar_relatorio_semanal(instante=None):
    instante = instante or datetime.now()
    if not ENVIAR_RELATORIO_EMAIL:
        return False

    chave_semana_atual = obter_chave_semana_iso(instante)
    caminho_controle = obter_caminho_controle_envio_semanal()
    try:
        os.makedirs(CAMINHO_LOGS, exist_ok=True)
        if not os.path.exists(caminho_controle):
            return True
        with open(caminho_controle, "r", encoding="utf-8") as arquivo_controle:
            chave_ultima_semana = arquivo_controle.read().strip()
        return chave_ultima_semana != chave_semana_atual
    except Exception as e:
        print(f"Aviso E-mail: falha ao ler controle de envio semanal ({e})")
        return False

def registrar_envio_relatorio_semanal(instante=None):
    instante = instante or datetime.now()
    chave_semana_atual = obter_chave_semana_iso(instante)
    caminho_controle = obter_caminho_controle_envio_semanal()
    try:
        os.makedirs(CAMINHO_LOGS, exist_ok=True)
        with open(caminho_controle, "w", encoding="utf-8") as arquivo_controle:
            arquivo_controle.write(chave_semana_atual)
    except Exception as e:
        print(f"Aviso E-mail: falha ao atualizar controle de envio semanal ({e})")

def enviar_relatorio_log_email(caminho_arquivo, assunto_email=None, corpo_email=None):
    if not ENVIAR_RELATORIO_EMAIL:
        return False
    if not EMAIL_CONTA or not EMAIL_SENHA:
        print("Aviso E-mail: EMAIL_CONTA/EMAIL_SENHA ausentes para envio do relatório.")
        return False
    if not EMAIL_RELATORIO_DESTINO:
        print("Aviso E-mail: EMAIL_RELATORIO_DESTINO não configurado.")
        return False
    if not os.path.exists(caminho_arquivo):
        print(f"Aviso E-mail: arquivo de log não encontrado para envio: {caminho_arquivo}")
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = assunto_email or f"Relatório Automação Pastas - {datetime.now().strftime('%Y-%m-%d')}"
        msg["From"] = EMAIL_CONTA
        msg["To"] = EMAIL_RELATORIO_DESTINO
        msg.set_content(corpo_email or "Segue em anexo o relatório da automação de criação de pastas.")

        with open(caminho_arquivo, "rb") as arquivo_log:
            conteudo = arquivo_log.read()

        nome_arquivo = os.path.basename(caminho_arquivo)
        msg.add_attachment(
            conteudo,
            maintype="text",
            subtype="plain",
            filename=nome_arquivo,
        )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(EMAIL_CONTA, EMAIL_SENHA)
            smtp.send_message(msg)

        print(f"Sucesso E-mail: relatório enviado para {EMAIL_RELATORIO_DESTINO} ({nome_arquivo}).")
        return True
    except Exception as e:
        print(f"Aviso E-mail: falha ao enviar relatório ({e})")
        return False

# ================= INTEGRAÇÃO API ACESSÓRIAS =================

def extrair_cnpj(texto):
    """Busca um padrão de CNPJ no título do e-mail"""
    padrao = r'\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}'
    resultado = re.search(padrao, texto)
    if resultado:
        return re.sub(r'[^0-9]', '', resultado.group(0))
    return None

def buscar_dados_empresa(cnpj):
    """Faz um GET para pegar os dados atuais da empresa e não sobrescrevê-los em branco no POST"""
    url = f"https://api.acessorias.com/companies/{cnpj}"
    headers = {"Authorization": f"Bearer {TOKEN_ACESSORIAS}"}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Erro de conexão ao buscar empresa no Acessórias: {e}")
    return None

def atualizar_apelido_acessorias(cnpj, razao, fantasia, novo_apelido):
    """Faz um POST para forçar o Acessórias a usar o nome da pasta como Apelido oficial"""
    url = "https://api.acessorias.com/companies"
    headers = {"Authorization": f"Bearer {TOKEN_ACESSORIAS}"}
    
    payload = {
        "cnpj": cnpj,
        "nome": razao,
        "fantasia": fantasia,
        "apelido": novo_apelido
    }
    
    try:
        # Esse endpoint espera dados em formulario (x-www-form-urlencoded), nao JSON.
        response = requests.post(url, headers=headers, data=payload, timeout=30)

        corpo = {}
        try:
            corpo = response.json()
        except Exception:
            corpo = {}

        erro_api = None
        if isinstance(corpo, dict):
            erro_api = corpo.get("Erro") or corpo.get("erro") or corpo.get("error")

        if response.status_code in [200, 201] and not erro_api:
            print(f"Sucesso API: Apelido atualizado para '{novo_apelido}' no sistema Acessórias.")
            return True
        detalhe = erro_api or response.text
        print(f"Aviso API: Falha ao atualizar o apelido. Status: {response.status_code} - {detalhe}")
    except Exception as e:
        print(f"Erro no POST da API do Acessórias: {e}")
    return False

# ================= FORMATAÇÃO E REGRAS DE NEGÓCIO =================

def limpar_nome_pasta(nome):
    """Remove caracteres inválidos para pastas no Windows"""
    return re.sub(r'[\\/*?:"<>|]', "", nome).strip()

def criar_estrutura_fiscal(caminho_fiscal):
    caminhos_criados = []

    def criar_pasta(caminho):
        ja_existia = os.path.exists(caminho)
        os.makedirs(caminho, exist_ok=True)
        if not ja_existia:
            caminhos_criados.append(caminho)

    caminho_ano = os.path.join(caminho_fiscal, FISCAL_ANO_PADRAO)
    criar_pasta(caminho_ano)

    for mes in FISCAL_MESES_PADRAO:
        caminho_mes = os.path.join(caminho_ano, mes)
        criar_pasta(caminho_mes)

        for nome_subpasta_mes in SUBPASTAS_MENSAIS_FISCAL:
            caminho_subpasta_mes = os.path.join(caminho_mes, nome_subpasta_mes)
            criar_pasta(caminho_subpasta_mes)

            if nome_subpasta_mes != "DIVERSOS":
                continue

            for nome_subpasta_diversos in SUBPASTAS_DIVERSOS_FISCAL:
                caminho_subpasta_diversos = os.path.join(caminho_subpasta_mes, nome_subpasta_diversos)
                criar_pasta(caminho_subpasta_diversos)

    return caminhos_criados

def criar_subpastas_padrao(caminho_pasta_principal):
    subpastas_criadas = []
    for nome_subpasta in SUBPASTAS_PADRAO:
        caminho_subpasta = os.path.join(caminho_pasta_principal, nome_subpasta)
        try:
            ja_existia = os.path.exists(caminho_subpasta)
            os.makedirs(caminho_subpasta, exist_ok=True)
            if not ja_existia:
                subpastas_criadas.append(caminho_subpasta)

            if nome_subpasta.casefold() == "fiscal":
                criar_estrutura_fiscal(caminho_subpasta)
        except Exception as e:
            print(f"Aviso: Falha ao criar subpasta padrão '{nome_subpasta}' em {caminho_pasta_principal}: {e}")
    return subpastas_criadas

def formatar_nome_empresa(nome):
    """Limita o nome da empresa sem deixar conectivos soltos no final."""
    nome = re.sub(r"\s*&\s*", " E ", nome or "").strip()
    palavras = nome.split()
    if not palavras:
        return ""

    limite = min(3, len(palavras))
    conectivos = {"E", "DE", "DA", "DO", "DAS", "DOS"}

    while limite < len(palavras) and palavras[limite - 1].upper() in conectivos:
        limite += 1

    return " ".join(palavras[:limite])

def normalizar_texto(texto):
    texto = unescape((texto or "").strip())
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(char for char in texto if not unicodedata.combining(char))
    return texto.casefold()


PALAVRAS_CHAVE_CORPO_NORMALIZADAS = tuple(
    dict.fromkeys(normalizar_texto(palavra) for palavra in PALAVRAS_CHAVE_CORPO)
)
PADRAO_PALAVRA_CHAVE = re.compile(
    r"\b(?:" + "|".join(re.escape(palavra) for palavra in PALAVRAS_CHAVE_CORPO_NORMALIZADAS) + r")\b"
)

def html_para_texto(html):
    texto = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", texto).strip()

def decodificar_parte_email(parte):
    payload = parte.get_payload(decode=True)
    if payload is None:
        conteudo = parte.get_payload()
        return conteudo if isinstance(conteudo, str) else ""
    charset = parte.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="ignore")
    except Exception:
        return payload.decode("utf-8", errors="ignore")

def contem_palavra_chave_no_texto(texto):
    return bool(PADRAO_PALAVRA_CHAVE.search(normalizar_texto(texto)))

def mensagem_atende_regra(msg):
    """Valida palavras-chave no corpo sem montar o e-mail inteiro em memória."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition"))
            if "attachment" in disposition.lower():
                continue
            if content_type == "text/plain":
                texto = decodificar_parte_email(part)
                if texto and contem_palavra_chave_no_texto(texto):
                    return True
            elif content_type == "text/html":
                texto_html = decodificar_parte_email(part)
                if texto_html and contem_palavra_chave_no_texto(html_para_texto(texto_html)):
                    return True
    else:
        if msg.get_content_type() == "text/html":
            return contem_palavra_chave_no_texto(html_para_texto(decodificar_parte_email(msg)))
        return contem_palavra_chave_no_texto(decodificar_parte_email(msg))
    return False

def obter_assunto_por_id(mail, id_email):
    status, dados = mail.fetch(id_email, "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
    if status != "OK":
        return ""
    for parte in dados:
        if isinstance(parte, tuple):
            cabecalho_msg = email.message_from_bytes(parte[1])
            assunto_header = cabecalho_msg.get("Subject", "") or ""
            return str(make_header(decode_header(assunto_header)))
    return ""

# ================= FLUXO PRINCIPAL =================

def processar_emails():
    mail = None
    pastas_criadas_no_dia = 0
    try:
        if not validar_configuracao():
            return

        registrar_log_automacao("INICIO_PROCESSAMENTO")
        print("Conectando ao Gmail...")
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_CONTA, EMAIL_SENHA)
        mail.select("inbox")

        busca_string = f'(UNSEEN NOT X-GM-LABELS "{MARCADOR_GMAIL}")'
        status, mensagens = mail.search(None, busca_string)
        
        if status != "OK" or not mensagens[0]:
            print("Nenhum e-mail novo encontrado para processar.")
            return

        ids_emails = mensagens[0].split()
        assunto_gatilho_normalizado = ASSUNTO_GATILHO.casefold()
        pastas_validadas = set()

        for id_email in ids_emails:
            assunto = obter_assunto_por_id(mail, id_email)
            if not assunto:
                continue

            if assunto_gatilho_normalizado not in assunto.casefold():
                continue

            res, msg_data = mail.fetch(id_email, "(BODY.PEEK[])")
            if res != "OK":
                continue

            for resposta_part in msg_data:
                if not isinstance(resposta_part, tuple):
                    continue

                msg = email.message_from_bytes(resposta_part[1])

                if mensagem_atende_regra(msg):
                    
                    # 1. Extrai CNPJ do Assunto
                    cnpj = extrair_cnpj(assunto)
                    if not cnpj:
                        print(f"Ignorado: CNPJ não localizado no título: '{assunto}'")
                        break
                    
                    print(f"Processando CNPJ: {cnpj}")
                    
                    # 2. Busca dados atuais na API (para não apagar Razão/Fantasia no POST)
                    dados_empresa = buscar_dados_empresa(cnpj)
                    if not dados_empresa:
                        print(f"Aviso: Empresa CNPJ {cnpj} não encontrada no Acessórias. Automação pausada para este e-mail.")
                        break
                    
                    razao_atual = dados_empresa.get("Razao", "")
                    fantasia_atual = dados_empresa.get("Fantasia", razao_atual)

                    # 3. Formatação do Nome (A Fonte Única de Verdade)
                    if "-" in assunto:
                        nome_empresa_bruto = assunto.split("-", 1)[1].strip()
                    else:
                        nome_empresa_bruto = assunto

                    nome_empresa_formatado = formatar_nome_empresa(nome_empresa_bruto)
                    nome_pasta_seguro = limpar_nome_pasta(nome_empresa_formatado)
                    caminho_completo = os.path.join(CAMINHO_REDE, nome_pasta_seguro)

                    # 4. Criação da Pasta Local
                    if caminho_completo not in pastas_validadas:
                        if not os.path.exists(caminho_completo):
                            os.makedirs(caminho_completo)
                            print(f"Sucesso: Pasta oficial '{nome_pasta_seguro}' criada em {caminho_completo}")
                            subpastas_criadas = criar_subpastas_padrao(caminho_completo)
                            if subpastas_criadas:
                                nomes_subpastas = ", ".join(os.path.basename(item) for item in subpastas_criadas)
                                print(f"Subpastas padrão criadas em '{nome_pasta_seguro}': {nomes_subpastas}")
                                registrar_log_automacao(
                                    f"SUBPASTAS_CRIADAS | CNPJ={cnpj} | Pasta={nome_pasta_seguro} | Subpastas={nomes_subpastas}"
                                )
                            pastas_criadas_no_dia += 1
                            registrar_log_automacao(
                                f"PASTA_CRIADA | CNPJ={cnpj} | Pasta={nome_pasta_seguro} | Caminho={caminho_completo}"
                            )
                            # Assim que a pasta eh criada, atualiza o apelido oficial no Acessorias.
                            atualizar_apelido_acessorias(cnpj, razao_atual, fantasia_atual, nome_pasta_seguro)
                        else:
                            print(f"Aviso: A pasta {caminho_completo} já existe.")
                            # Se a pasta ja existir, forca o apelido oficial para refletir o nome da pasta.
                            atualizar_apelido_acessorias(cnpj, razao_atual, fantasia_atual, nome_pasta_seguro)

                        pastas_validadas.add(caminho_completo)
                    else:
                        print(f"Aviso: A pasta {caminho_completo} já existe (Cache).")
                        # Mesmo no cache local, garante sincronizacao do apelido com o nome da pasta.
                        atualizar_apelido_acessorias(cnpj, razao_atual, fantasia_atual, nome_pasta_seguro)

                    # 5. Aplica o marcador do Gmail (Mantém como não lido)
                    mail.store(id_email, '+X-GM-LABELS', f'"{MARCADOR_GMAIL}"')
                    print(f"Marcador '{MARCADOR_GMAIL}' adicionado ao e-mail.")

                else:
                    print(f"Ignorado: Corpo do e-mail '{assunto}' não atende às regras de negócio.")
                break

            # Garantia extra: mantém como não lido (Remove a flag \Seen caso o servidor aplique)
            try:
                mail.store(id_email, '-FLAGS.SILENT', r'(\Seen)')
            except Exception:
                pass

        print("Processamento finalizado.")

    except Exception as e:
        print(f"Ocorreu um erro na execução: {e}")
        registrar_log_automacao(f"ERRO_EXECUCAO | {e}")
    finally:
        instante_fim = datetime.now()
        registrar_log_automacao(f"RESUMO_DIA | Pastas criadas={pastas_criadas_no_dia}", instante_fim)
        _, _, caminho_log_semanal = obter_caminhos_log(instante_fim)
        chave_semana = obter_chave_semana_iso(instante_fim)

        if deve_enviar_relatorio_semanal(instante_fim):
            assunto = f"Relatório Semanal Automação Pastas - {chave_semana}"
            corpo = "Segue em anexo o relatório semanal da automação de criação de pastas."
            if enviar_relatorio_log_email(caminho_log_semanal, assunto_email=assunto, corpo_email=corpo):
                registrar_envio_relatorio_semanal(instante_fim)
                registrar_log_automacao(
                    f"RELATORIO_SEMANAL_EMAIL_ENVIADO | Destino={EMAIL_RELATORIO_DESTINO} | Arquivo={os.path.basename(caminho_log_semanal)}",
                    instante_fim,
                )
            else:
                registrar_log_automacao(
                    f"RELATORIO_SEMANAL_EMAIL_FALHA | Destino={EMAIL_RELATORIO_DESTINO} | Arquivo={os.path.basename(caminho_log_semanal)}",
                    instante_fim,
                )
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass

if __name__ == "__main__":
    processar_emails()

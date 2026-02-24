# 📂 Automação de Onboarding de Empresas (Acessórias API)

Este é um robô (RPA) desenvolvido em Python projetado para orquestrar a criação de pastas em servidores locais de rede e manter a sincronia de nomes (Single Source of Truth) com o sistema de gestão Acessórias através da sua API REST.

O script atua como um "trabalhador invisível" rodando em segundo plano (via Task Scheduler), escutando ativamente uma caixa de entrada do Gmail, aplicando regras de formatação de string (NLP básico) e garantindo a padronização do ambiente corporativo.

---

## 🚀 Funcionalidades Principais

* **👀 Escuta Ativa Segura (IMAP):** O robô lê e-mails não lidos no Gmail usando `BODY.PEEK[]`, garantindo que a mensagem não seja marcada como lida caso a automação precise ser interrompida.
* **🧠 Inteligência de Formatação de Texto:** Limita os nomes das empresas a 3 palavras e possui uma regra sintática para não deixar conectivos e preposições penduradas (ex: "E", "DE", "DA") no final do nome da pasta.
* **🌲 Árvore de Diretórios (Idempotência):** Cria a pasta principal e todas as subpastas padrão (`Fiscal`, `Pessoal`, `Contábil`, etc.) de forma segura, sem sobrescrever ou corromper caso as pastas já existam no servidor.
* **🌐 Single Source of Truth (API Ativa):** Extrai o CNPJ do assunto do e-mail, consome a API do sistema Acessórias via GET para validar os dados, e dispara um POST em formato `x-www-form-urlencoded` para atualizar o "Apelido" da empresa no sistema, forçando-o a ser exatamente igual ao nome da pasta criada na rede.
* **📊 Sistema de Auditoria Completo:** Gera logs triplos (Diários, Semanais e Mensais) em formato `.txt` para controle de execução.
* **📧 Relatórios Automáticos (SMTP):** Dispara automaticamente um e-mail semanal (SMTP_SSL) com o relatório de atividades anexado.

---

## ⚙️ Arquitetura do Processo

1. O e-mail de aviso ("CAPA DO PROCESSO") chega.
2. O Python valida o gatilho, filtra anotações, ignora PDFs e lê o corpo do e-mail (HTML ou Plain Text) buscando pelas palavras-chave *"Constituição"* ou *"Migração"*.
3. Aplica Regex no título para extrair o CNPJ da empresa.
4. Gera a string limpa usando as regras de formatação corporativas.
5. Cria a pasta na rede local e as subpastas em cascata (`os.makedirs`).
6. Faz o POST na API forçando a atualização do sistema cloud.
7. Adiciona uma Label ("Pasta Criada") no Gmail para controle visual da equipe.

---

## 🛠️ Como rodar o projeto na sua máquina

### 1. Requisitos
* Python 3.8 ou superior.
* Uma conta Gmail com a configuração **"Senha de Aplicativo" (App Passwords)** habilitada.
* Token de acesso da API do Sistema Acessórias.

### 2. Instalação
Clone o repositório e instale as dependências:
```bash
git clone [https://github.com/SeuUsuario/automacao-pastas-acessorias.git](https://github.com/SeuUsuario/automacao-pastas-acessorias.git)
cd automacao-pastas-acessorias

# Instale a biblioteca de requisições HTTP
pip install requests

3. Configuração de Variáveis de Ambiente
Na raiz do projeto, você encontrará o arquivo .env.example. Renomeie este arquivo para .env (removendo o .example) e preencha as suas credenciais reais:

EMAIL_CONTA=seu_email@gmail.com
EMAIL_SENHA=suasenha16digitosgeradanogoogle
TOKEN_ACESSORIAS=seu_token_aqui
CAMINHO_REDE=\\Caminho\Do\Seu\Servidor\Local
CAMINHO_LOGS=logs
ASSUNTO_GATILHO=CAPA DO PROCESSO
MARCADOR_GMAIL=Pasta Criada
EMAIL_RELATORIO_DESTINO=seu_email_gestor@empresa.com
ENVIAR_RELATORIO_EMAIL=1

4. Execução Manual
Para testar a automação no terminal:

Bash

python seu_arquivo_principal.py
5. Execução Agendada (Windows Server)
Para colocar o robô em produção, configure o Task Scheduler (Agendador de Tarefas do Windows):

Marque a opção "Executar com privilégios mais altos".

Marque a opção "Executar estando o usuário logado ou não".

Configure o gatilho (Trigger) para rodar a cada 2 horas indefinidamente.

Na aba "Ações", aponte para o seu python.exe, passe o nome do script em "Argumentos" e coloque o caminho completo da pasta do projeto no campo "Iniciar em".

📚 Bibliotecas Utilizadas

Este projeto foca na alta performance e segurança utilizando principalmente bibliotecas nativas (built-in) do Python:

imaplib / email / smtplib (Manipulação de caixa de entrada e envio de relatórios)

os / re / datetime (Navegação de sistema, manipulação de strings/regex e controle de tempo)

unicodedata / html (Normalização e decodificação de e-mails em HTML)

requests (Única biblioteca externa, utilizada para consumo e disparo de ações na API Restful do Acessórias).

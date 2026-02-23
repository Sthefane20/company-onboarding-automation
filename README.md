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

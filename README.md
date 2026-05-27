# Bot de Vagas & Estágios — São Paulo + Remoto

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![Gupy API](https://img.shields.io/badge/Source-Gupy%20API-orange)](https://portal.gupy.io/)
[![Adzuna API](https://img.shields.io/badge/Source-Adzuna%20API-yellow)](https://developer.adzuna.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Sobre o Projeto

Buscar vagas de emprego diariamente é um processo exaustivo e repetitivo. Para resolver esse problema, desenvolvi este **bot em Python** que atua como um radar silencioso.

O bot monitora múltiplas plataformas de vagas, captura novas oportunidades para **Desenvolvedor Front End**, **Full Stack** e **Analista Desenvolvedor** em **São Paulo** e vagas **100% Remotas** de todo o Brasil — e dispara alertas formatados em tempo real diretamente em grupos do Telegram.

Há também um bot separado focado exclusivamente em **vagas de estágio** na área de tecnologia.

---

## Fontes de Vagas

O bot consome dados de **4 plataformas simultaneamente:**

| Plataforma | Tipo | Cobertura |
|---|---|---|
| **Gupy** | API oficial | SP + Remoto Brasil |
| **Adzuna** | API oficial | SP + Remoto Brasil |
| **Greenhouse** | API pública | Principais empresas BR |
| **Lever** | API pública | Principais empresas BR |

---

## Diferenciais Técnicos

- **API-First:** Consome as APIs diretamente, sem Selenium. Mais rápido e leve.
- **40+ variações de busca:** Cobre todas as formas que empresas usam para nomear vagas de Front End e Full Stack.
- **Filtro Pleno/Sênior:** Bloqueia automaticamente vagas que não são para Júnior.
- **Anti-duplicatas (SQLite):** Banco de dados local que memoriza cada vaga já enviada, evitando repetições mesmo após reinicializações.
- **Filtro geográfico inteligente:** Vagas presenciais e híbridas apenas em SP. Vagas remotas de qualquer estado do Brasil.
- **Dois bots independentes:** `main.py` para vagas de emprego e `estagio.py` para vagas de estágio, cada um com seu grupo no Telegram.

---

## Estrutura do Projeto

```
Boot-sp/
├── main.py           # Bot de vagas (Júnior, CLT, PJ)
├── estagio.py        # Bot de estágios
├── requirements.txt  # Dependências
├── rodar_gupy.bat    # Agendamento Windows
├── .env              # Credenciais (não sobe para o GitHub)
├── vagas_gupy.db     # Banco de dados de vagas (gerado automaticamente)
└── vagas_estagio.db  # Banco de dados de estágios (gerado automaticamente)
```

---

## Instalação e Uso

### 1. Pré-requisitos
- Python 3.8+ instalado
- Bot criado no Telegram via [@BotFather](https://t.me/botfather)
- Conta na [Adzuna API](https://developer.adzuna.com/) (gratuita)

### 2. Clonando o Repositório
```bash
git clone https://github.com/Kaiquevolpe/Boot-sp.git
cd Boot-sp
```

### 3. Instalando as Dependências
```bash
pip install -r requirements.txt
```

### 4. Configurando o `.env`
Crie um arquivo `.env` na raiz do projeto com as suas credenciais:
```env
TELEGRAM_TOKEN=seu_token_aqui
CHAT_ID_GRUPO=-seu_chat_id_aqui
CHAT_ID_ESTAGIOS=-seu_chat_id_estagios_aqui
ADZUNA_APP_ID=seu_app_id_aqui
ADZUNA_APP_KEY=sua_app_key_aqui
```

### 5. Executando

**Bot de vagas:**
```bash
python main.py
```

**Bot de estágios:**
```bash
python estagio.py
```

---

## Termos de Busca

### Vagas (`main.py`)
- **Front End:** Desenvolvedor Front End, Frontend Developer, Engenheiro Front End, Dev Frontend, Programador Frontend, Software Engineer Frontend e mais 10+ variações
- **Full Stack:** Desenvolvedor Full Stack, Full Stack Developer, Engenheiro Fullstack, Dev Full Stack e mais 10+ variações
- **Analista:** Analista Desenvolvedor, Analista de Desenvolvimento, Analista Programador, Analista de Sistemas

### Estágios (`estagio.py`)
- Estágio Front End, Estágio Full Stack, Estágio Desenvolvedor, Estágio TI, Estagiário Frontend, Intern Developer, Software Engineer Intern e mais variações

---

## Agendamento Automático (Windows)

Use o **Agendador de Tarefas do Windows** para rodar o `rodar_gupy.bat` de hora em hora automaticamente. O arquivo já está configurado com encoding UTF-8 e gera um `erro_log.txt` para monitoramento.

---

## Como Personalizar

Para adicionar novos termos de busca, edite as listas no `main.py`:

```python
VARIACOES_FRONTEND = [
    'Desenvolvedor Front End',
    'Frontend Developer',
    # adicione mais termos aqui...
]
```

Para mudar o estado das vagas presenciais:
```python
{"nome": "FRONT END - SP", "params": {'state': 'São Paulo', 'jobName': termo, 'limit': 10}},
```

---

**Desenvolvido por Kaique Volpe** | [LinkedIn](www.linkedin.com/in/kaique-volpe) | [GitHub](https://github.com/Kaiquevolpe)

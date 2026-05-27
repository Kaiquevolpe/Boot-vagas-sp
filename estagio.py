# -*- coding: utf-8 -*-
import os
import time
import sqlite3
import requests
from dotenv import load_dotenv
from datetime import datetime, timedelta

# --- 1. CONFIGURAÇÕES E CAMINHOS ---
DIRETORIO_ATUAL = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(DIRETORIO_ATUAL, '.env'))
CAMINHO_BANCO = os.path.join(DIRETORIO_ATUAL, 'vagas_estagio.db')

TOKEN            = os.getenv("TELEGRAM_TOKEN")
CHAT_ID_ESTAGIOS = os.getenv("CHAT_ID_ESTAGIOS")
ADZUNA_APP_ID    = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY   = os.getenv("ADZUNA_APP_KEY")

TRADUCAO_MODELO = {
    "on-site": "Presencial",
    "hybrid":  "Híbrido",
    "remote":  "Remoto"
}

TERMOS_BLOQUEADOS = [
    'pleno', 'sênior', 'senior', 'pl.', 'sr.',
    ' pl ', ' sr ', 'mid-level', 'mid level', 'júnior efetivo'
]

TERMOS_TECH = [
    'front end', 'frontend', 'front-end',
    'full stack', 'fullstack', 'full-stack',
    'back end', 'backend', 'back-end',
    'desenvolv', 'programad', 'software', 'web', 'mobile',
    'sistemas', 'tecnologia', ' ti ', 'ti,', 'suporte ti',
    'computação', 'informatica', 'informática', 'redes',
    'engenharia de software', 'devops', 'cloud', 'infra',
    'sre', 'platform', 'mlops',
    'dados', 'data', 'analytics', 'analista de dados',
    'analista de bi', 'business intelligence', 'bi ',
    'cientista de dados', 'data science', 'data scientist',
    'data analyst', 'data engineer', 'engenheiro de dados',
    'banco de dados', 'database', 'sql', 'etl',
    'tableau', 'power bi', 'looker', 'qlik',
    'machine learning', 'inteligência artificial', 'ia ',
    'deep learning', 'nlp',
    'python', 'java', 'javascript', 'typescript',
    'react', 'angular', 'vue', 'node', 'php',
    '.net', 'c#', 'c++', 'go ', 'kotlin', 'swift',
    'qualidade', 'qa ', 'quality assurance', 'testes',
    'ux', 'ui ', 'product design', 'designer de produto',
    'segurança da informação', 'cybersecurity', 'cyber',
    'produto', 'product', 'scrum', 'agile',
]

# --- 2. BANCO DE DADOS ---
def iniciar_banco():
    conn   = sqlite3.connect(CAMINHO_BANCO)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vagas_enviadas (
            link            TEXT PRIMARY KEY,
            data_publicacao TEXT,
            titulo          TEXT
        )
    ''')
    conn.commit()
    return conn, cursor

# --- 3. ENVIAR MENSAGEM PARA O TELEGRAM ---
def enviar_telegram(mensagem):
    url_tg = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id":                  CHAT_ID_ESTAGIOS,
        "text":                     mensagem,
        "parse_mode":               "HTML",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url_tg, json=payload, timeout=10)
        return r.status_code == 200
    except Exception as e:
        print(f"  Erro ao enviar: {e}")
        return False

# --- 4. MOTOR DE BUSCA DA GUPY ---
def buscar_estagios_gupy(conn, cursor):
    print("\n" + "="*50)
    print("Iniciando varredura de ESTAGIOS na GUPY...")
    print("="*50)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept':     'application/json, text/plain, */*',
        'Origin':     'https://portal.gupy.io'
    }

    url_api = "https://employability-portal.gupy.io/api/v1/jobs"

    VARIACOES_ESTAGIO = [
        'Estágio Front End', 'Estágio Frontend', 'Estágio Front-End',
        'Estágio Full Stack', 'Estágio Fullstack', 'Estágio Full-Stack',
        'Estágio Desenvolvimento', 'Estágio Desenvolvedor',
        'Estágio Tecnologia', 'Estágio TI', 'Estágio Sistemas',
        'Estágio Engenharia de Software', 'Estágio Programação',
        'Estágio Web', 'Estágio Dev', 'Estágio Back End',
        'Estágio Dados', 'Estágio Data', 'Estágio Analytics',
        'Estágio Business Intelligence', 'Estágio BI',
        'Estágio Data Science', 'Estágio Machine Learning',
        'Estágio UX', 'Estágio UI', 'Estágio QA',
        'Estagiário Front End', 'Estagiário Frontend',
        'Estagiário Full Stack', 'Estagiário Desenvolvedor',
        'Estagiário TI', 'Estagiário Tecnologia',
        'Estagiário Dados', 'Estagiário Data',
        'Intern Frontend', 'Intern Full Stack', 'Intern Developer',
        'Intern Software Engineer', 'Software Engineer Intern',
        'Intern Data', 'Intern Analytics',
    ]

    filtros_de_busca = []
    for termo in VARIACOES_ESTAGIO:
        filtros_de_busca.append({"nome": "ESTAGIO - SP",     "params": {'state': 'São Paulo',       'jobName': termo, 'limit': 10}})
        filtros_de_busca.append({"nome": "ESTAGIO - REMOTO", "params": {'workplaceTypes': 'remote', 'jobName': termo, 'limit': 10}})

    filtros_de_busca.append({"nome": "ESTAGIO - SP",     "params": {'state': 'São Paulo',       'type': 'vacancy_type_internship', 'limit': 10}})
    filtros_de_busca.append({"nome": "ESTAGIO - REMOTO", "params": {'workplaceTypes': 'remote', 'type': 'vacancy_type_internship', 'limit': 10}})

    for filtro in filtros_de_busca:
        print(f"\nBuscando: {filtro['nome']} — {filtro['params'].get('jobName', 'Internship')}...")

        vagas_velhas  = 0
        LIMITE_VELHAS = 20
        PAGINA_MAXIMA = 10

        for pagina in range(1, PAGINA_MAXIMA + 1):
            offset = (pagina - 1) * 10
            params_atuais = filtro['params'].copy()
            params_atuais['offset'] = offset

            try:
                resposta = requests.get(url_api, headers=headers, params=params_atuais, timeout=15)
                if resposta.status_code != 200:
                    print(f"  Erro HTTP: {resposta.status_code}")
                    break

                lista_vagas = resposta.json().get('data', [])
                if not lista_vagas:
                    print("  Sem mais vagas.")
                    break

                for vaga in lista_vagas:
                    link_vaga = vaga.get('jobUrl', '')
                    if not link_vaga:
                        continue

                    titulo  = vaga.get('name', 'Título Indisponível')
                    empresa = vaga.get('careerPageName', 'Empresa não informada')
                    tipo    = vaga.get('type', '')
                    titulo_lower = titulo.lower()

                    # Garante que é estágio
                    eh_estagio = (
                        'estágio' in titulo_lower or 'estagio' in titulo_lower or
                        'estagiário' in titulo_lower or 'estagiario' in titulo_lower or
                        'intern' in titulo_lower or tipo == 'vacancy_type_internship'
                    )
                    if not eh_estagio:
                        continue

                    # Só tech
                    if not any(t in titulo_lower for t in TERMOS_TECH):
                        print(f"  Ignorada (fora de tech): {titulo[:50]}")
                        continue

                    # Sem Pleno/Senior
                    if any(t in titulo_lower for t in TERMOS_BLOQUEADOS):
                        print(f"  Ignorada (Pl/Sr): {titulo[:50]}")
                        continue

                    # Filtro de cidade: presencial/hibrido só São Paulo capital
                    eh_remoto   = 'workplaceTypes' in filtro['params']
                    cidade      = vaga.get('city', '')
                    modelo_vaga = vaga.get('workplaceType', '')
                    if not eh_remoto and modelo_vaga in ['on-site', 'hybrid']:
                        if cidade.lower() != 'são paulo':
                            print(f"  Ignorada (cidade): {cidade} - {titulo[:40]}")
                            continue

                    local  = "Remoto - Brasil" if eh_remoto else f"{cidade} - {vaga.get('state','SP')}"
                    modelo = TRADUCAO_MODELO.get(modelo_vaga, "Não informado")
                    pcd    = "Sim" if vaga.get('disabilities') else "Não"

                    try:
                        data_utc = datetime.strptime(vaga.get('publishedDate','').split('.')[0], "%Y-%m-%dT%H:%M:%S")
                        data_brt = data_utc - timedelta(hours=3)
                        data_f, hora_f = data_brt.strftime("%d/%m/%Y"), data_brt.strftime("%H:%M")
                    except:
                        data_f, hora_f = "Sem data", "--:--"

                    cursor.execute('SELECT 1 FROM vagas_enviadas WHERE link = ?', (link_vaga,))
                    if cursor.fetchone():
                        vagas_velhas += 1
                        if vagas_velhas >= LIMITE_VELHAS:
                            break
                        continue

                    vagas_velhas = 0
                    cursor.execute('INSERT INTO vagas_enviadas VALUES (?, ?, ?)', (link_vaga, data_f, titulo))
                    conn.commit()

                    mensagem = (
                        f"<b>ESTAGIO GUPY - {filtro['nome']}!</b>\n\n"
                        f"<b>Vaga:</b> {titulo}\n"
                        f"<b>Empresa:</b> {empresa}\n"
                        f"<b>Local:</b> {local}\n"
                        f"<b>Modelo:</b> {modelo}\n"
                        f"<b>PCD:</b> {pcd}\n"
                        f"<b>Data:</b> {data_f} as {hora_f}\n\n"
                        f"<a href='{link_vaga}'>Aplicar na Gupy</a>"
                    )

                    if enviar_telegram(mensagem):
                        print(f"  Enviada: {titulo[:50]}...")
                    time.sleep(2)

                if vagas_velhas >= LIMITE_VELHAS:
                    print(f"  Muitas vagas antigas. Proxima busca.")
                    break

            except Exception as e:
                print(f"  Erro: {e}")
                break

    print("\nGupy estagios finalizado!")

# --- 5. MOTOR DE BUSCA DA ADZUNA ---
def buscar_estagios_adzuna(conn, cursor):
    print("\n" + "="*50)
    print("Iniciando varredura de ESTAGIOS na ADZUNA...")
    print("="*50)

    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        print("  Credenciais da Adzuna nao encontradas. Pulando...")
        return

    url_base = "https://api.adzuna.com/v1/api/jobs/br/search/1"

    buscas = [
        {"nome": "ESTAGIO - SP",     "what": "Estagio Front End",    "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Estagio Full Stack",    "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Estagio Desenvolvedor", "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Estagio TI",            "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Estagio Dados",         "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Estagio Analytics",     "where": "Sao Paulo"},
        {"nome": "ESTAGIO - SP",     "what": "Intern Developer",      "where": "Sao Paulo"},
        {"nome": "ESTAGIO - REMOTO", "what": "Estagio Front End",    "where": ""},
        {"nome": "ESTAGIO - REMOTO", "what": "Estagio Full Stack",    "where": ""},
        {"nome": "ESTAGIO - REMOTO", "what": "Estagio Desenvolvedor", "where": ""},
        {"nome": "ESTAGIO - REMOTO", "what": "Estagio Dados",         "where": ""},
        {"nome": "ESTAGIO - REMOTO", "what": "Intern Developer",      "where": ""},
    ]

    for busca in buscas:
        print(f"\nAdzuna: {busca['nome']} — {busca['what']}...")
        params = {
            "app_id": ADZUNA_APP_ID, "app_key": ADZUNA_APP_KEY,
            "results_per_page": 20, "what": busca['what'],
            "content-type": "application/json", "sort_by": "date",
        }
        if busca['where']:
            params['where'] = busca['where']

        try:
            resposta = requests.get(url_base, params=params, timeout=15)
            if resposta.status_code != 200:
                print(f"  Erro HTTP: {resposta.status_code}")
                time.sleep(3)
                continue

            vagas = resposta.json().get('results', [])
            if not vagas:
                print("  Nenhuma vaga.")
                continue

            for vaga in vagas:
                titulo    = vaga.get('title', '').strip()
                empresa   = vaga.get('company', {}).get('display_name', 'Nao informada')
                link_vaga = vaga.get('redirect_url', '')
                local_txt = vaga.get('location', {}).get('display_name', busca['where'] or 'Remoto')

                if not link_vaga:
                    continue

                titulo_lower = titulo.lower()

                if not any(t in titulo_lower for t in ['estágio', 'estagio', 'intern', 'trainee']):
                    continue
                if not any(t in titulo_lower for t in TERMOS_TECH):
                    print(f"  Ignorada (fora de tech): {titulo[:50]}")
                    continue
                if any(t in titulo_lower for t in TERMOS_BLOQUEADOS):
                    continue

                try:
                    dt = datetime.strptime(vaga.get('created','')[:19], "%Y-%m-%dT%H:%M:%S")
                    data_f, hora_f = dt.strftime("%d/%m/%Y"), dt.strftime("%H:%M")
                except:
                    data_f, hora_f = "Sem data", "--:--"

                cursor.execute('SELECT 1 FROM vagas_enviadas WHERE link = ?', (link_vaga,))
                if cursor.fetchone():
                    continue

                cursor.execute('INSERT INTO vagas_enviadas VALUES (?, ?, ?)', (link_vaga, data_f, titulo))
                conn.commit()

                sal_min = vaga.get('salary_min', 0)
                sal_max = vaga.get('salary_max', 0)
                salario = f"R$ {sal_min:,.0f} - R$ {sal_max:,.0f}" if sal_min else "Nao informado"

                mensagem = (
                    f"<b>ESTAGIO ADZUNA - {busca['nome']}!</b>\n\n"
                    f"<b>Vaga:</b> {titulo}\n"
                    f"<b>Empresa:</b> {empresa}\n"
                    f"<b>Local:</b> {local_txt}\n"
                    f"<b>Bolsa:</b> {salario}\n"
                    f"<b>Data:</b> {data_f} as {hora_f}\n\n"
                    f"<a href='{link_vaga}'>Ver na Adzuna</a>"
                )

                if enviar_telegram(mensagem):
                    print(f"  Enviada: {titulo[:50]}...")
                time.sleep(2)

        except Exception as e:
            print(f"  Erro: {e}")
        time.sleep(3)

    print("\nAdzuna estagios finalizado!")

# --- 6. MOTOR DE BUSCA DO GREENHOUSE ---
def buscar_estagios_greenhouse(conn, cursor):
    print("\n" + "="*50)
    print("Iniciando varredura de ESTAGIOS no GREENHOUSE...")
    print("="*50)

    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}

    empresas = [
        "nubank", "ifood", "stone", "totvs", "movile",
        "vtex", "creditas", "loft", "quinto-andar", "mercadolivre",
        "picpay", "pagseguro", "neon", "c6bank", "inter",
        "gympass", "loggi", "rappi", "99", "hotmart",
    ]

    termos_estagio = ['intern', 'estágio', 'estagio', 'trainee', 'apprentice']

    for empresa in empresas:
        print(f"\nGreenhouse: {empresa}...")
        url = f"https://api.greenhouse.io/v1/boards/{empresa}/jobs?content=true"

        try:
            resposta = requests.get(url, headers=headers, timeout=15)
            if resposta.status_code in [404, 403]:
                continue
            if resposta.status_code != 200:
                continue

            vagas = resposta.json().get('jobs', [])
            if not vagas:
                continue

            for vaga in vagas:
                titulo    = vaga.get('title', '').strip()
                link_vaga = vaga.get('absolute_url', '')
                local_txt = vaga.get('location', {}).get('name', '')

                if not link_vaga:
                    continue

                titulo_lower = titulo.lower()

                if not any(t in titulo_lower for t in termos_estagio):
                    continue
                if not any(t in titulo_lower for t in TERMOS_TECH):
                    print(f"  Ignorada (fora de tech): {titulo[:50]}")
                    continue

                local_lower = local_txt.lower()
                is_remoto = 'remot' in local_lower
                is_sp = 'são paulo' in local_lower or 'sao paulo' in local_lower or ', sp' in local_lower
                if not is_remoto and not is_sp:
                    continue

                cursor.execute('SELECT 1 FROM vagas_enviadas WHERE link = ?', (link_vaga,))
                if cursor.fetchone():
                    continue

                data_hoje = datetime.now().strftime("%d/%m/%Y")
                cursor.execute('INSERT INTO vagas_enviadas VALUES (?, ?, ?)', (link_vaga, data_hoje, titulo))
                conn.commit()

                tipo_local = "REMOTO - Brasil" if is_remoto else "SP"
                mensagem = (
                    f"<b>ESTAGIO GREENHOUSE - {tipo_local}!</b>\n\n"
                    f"<b>Vaga:</b> {titulo}\n"
                    f"<b>Empresa:</b> {empresa.title()}\n"
                    f"<b>Local:</b> {local_txt}\n"
                    f"<b>Data:</b> {data_hoje}\n\n"
                    f"<a href='{link_vaga}'>Aplicar no Greenhouse</a>"
                )

                if enviar_telegram(mensagem):
                    print(f"  Enviada: {titulo[:50]}...")
                time.sleep(2)

        except Exception as e:
            print(f"  Erro: {e}")
        time.sleep(2)

    print("\nGreenhouse estagios finalizado!")

# --- 7. PONTO DE ENTRADA ---
if __name__ == '__main__':
    if not TOKEN or not CHAT_ID_ESTAGIOS:
        print("ERRO: Verifique se o .env contem TELEGRAM_TOKEN e CHAT_ID_ESTAGIOS.")
    else:
        conn, cursor = iniciar_banco()
        buscar_estagios_gupy(conn, cursor)
        buscar_estagios_adzuna(conn, cursor)
        buscar_estagios_greenhouse(conn, cursor)
        conn.close()
        print("\nVarredura de estagios finalizada!")

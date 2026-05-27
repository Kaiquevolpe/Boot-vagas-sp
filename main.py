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
CAMINHO_BANCO = os.path.join(DIRETORIO_ATUAL, 'vagas_gupy.db')

TOKEN          = os.getenv("TELEGRAM_TOKEN")
CHAT_ID        = os.getenv("CHAT_ID_GRUPO")
ADZUNA_APP_ID  = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")

TRADUCAO_MODELO = {
    "on-site": "Presencial",
    "hybrid":  "Híbrido",
    "remote":  "Remoto"
}

TRADUCAO_TIPO_VAGA = {
    "vacancy_type_effective":   "Efetivo",
    "vacancy_type_apprentice":  "Jovem Aprendiz",
    "vacancy_type_internship":  "Estágio",
    "vacancy_type_temporary":   "Temporário",
    "vacancy_type_freelancer":  "Freelancer"
}

TERMOS_BLOQUEADOS = [
    'pleno', 'sênior', 'senior', 'pl.', 'sr.',
    ' pl ', ' sr ', 'mid-level', 'mid level'
]

TERMOS_BUSCA = [
    "front end", "frontend", "front-end",
    "full stack", "fullstack", "full-stack",
    "analista desenvolvedor",
]

EMPRESAS_GREENHOUSE = [
    "nubank", "ifood", "stone", "totvs", "movile",
    "vtex", "creditas", "loft", "quinto-andar", "mercadolivre",
    "picpay", "pagseguro", "neon", "c6bank", "inter",
    "gympass", "loggi", "rappi", "99", "easy",
]

EMPRESAS_LEVER = [
    "nubank", "stone", "vtex", "creditas", "loft",
    "picpay", "neon", "gympass", "loggi", "wildlife",
    "hotmart", "conta-azul", "olist", "linx", "boa-compra",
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
        "chat_id":                  CHAT_ID,
        "text":                     mensagem,
        "parse_mode":               "HTML",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url_tg, json=payload, timeout=10)
        return r.status_code == 200
    except Exception as e:
        print(f"  ❌ Erro ao enviar: {e}")
        return False

# --- 4. MOTOR DE BUSCA DA GUPY ---
def buscar_vagas_gupy(conn, cursor):
    print("\n" + "="*50)
    print("🟣 Iniciando varredura na GUPY...")
    print("="*50)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept':     'application/json, text/plain, */*',
        'Origin':     'https://portal.gupy.io'
    }

    url_api = "https://employability-portal.gupy.io/api/v1/jobs"

    VARIACOES_FRONTEND = [
        'Desenvolvedor Front End', 'Desenvolvedor Front-End', 'Desenvolvedor Frontend',
        'Frontend Developer', 'Front End Developer', 'Front-End Developer',
        'Engenheiro Front End', 'Engenheiro Frontend', 'Engenheiro Front-End',
        'Dev Front End', 'Dev Frontend', 'Dev Front-End',
        'Programador Front End', 'Programador Frontend',
        'Software Engineer Frontend', 'Software Engineer Front End',
    ]

    VARIACOES_FULLSTACK = [
        'Desenvolvedor Full Stack', 'Desenvolvedor Full-Stack', 'Desenvolvedor Fullstack',
        'Full Stack Developer', 'Full-Stack Developer', 'Fullstack Developer',
        'Engenheiro Full Stack', 'Engenheiro Full-Stack', 'Engenheiro Fullstack',
        'Dev Full Stack', 'Dev Fullstack', 'Dev Full-Stack',
        'Programador Full Stack', 'Programador Fullstack',
        'Software Engineer Full Stack', 'Software Engineer Fullstack',
    ]

    VARIACOES_ANALISTA = [
        'Analista Desenvolvedor', 'Analista Desenvolvedor Front End',
        'Analista Desenvolvedor Full Stack', 'Analista de Desenvolvimento',
        'Analista Desenvolvedor Frontend', 'Analista Desenvolvedor Fullstack',
        'Analista de Sistemas', 'Analista Programador',
        'Analista Desenvolvedor Web',
    ]

    filtros_de_busca = []
    for termo in VARIACOES_FRONTEND:
        filtros_de_busca.append({"nome": "FRONT END - SP",       "params": {'state': 'São Paulo',       'jobName': termo, 'limit': 10}})
        filtros_de_busca.append({"nome": "FRONT END - REMOTO",   "params": {'workplaceTypes': 'remote', 'jobName': termo, 'limit': 10}})
    for termo in VARIACOES_FULLSTACK:
        filtros_de_busca.append({"nome": "FULL STACK - SP",      "params": {'state': 'São Paulo',       'jobName': termo, 'limit': 10}})
        filtros_de_busca.append({"nome": "FULL STACK - REMOTO",  "params": {'workplaceTypes': 'remote', 'jobName': termo, 'limit': 10}})
    for termo in VARIACOES_ANALISTA:
        filtros_de_busca.append({"nome": "ANALISTA DEV - SP",    "params": {'state': 'São Paulo',       'jobName': termo, 'limit': 10}})
        filtros_de_busca.append({"nome": "ANALISTA DEV - REMOTO","params": {'workplaceTypes': 'remote', 'jobName': termo, 'limit': 10}})

    for filtro in filtros_de_busca:
        print(f"\n🔎 {filtro['nome']}...")
        vagas_velhas  = 0
        LIMITE_VELHAS = 20
        PAGINA_MAXIMA = 35

        for pagina in range(1, PAGINA_MAXIMA + 1):
            offset = (pagina - 1) * 10
            params_atuais = filtro['params'].copy()
            params_atuais['offset'] = offset

            try:
                resposta = requests.get(url_api, headers=headers, params=params_atuais, timeout=15)
                if resposta.status_code != 200:
                    break
                lista_vagas = resposta.json().get('data', [])
                if not lista_vagas:
                    print("  🔚 Sem mais vagas.")
                    break

                for vaga in lista_vagas:
                    link_vaga = vaga.get('jobUrl', '')
                    if not link_vaga:
                        continue

                    titulo  = vaga.get('name', 'Título Indisponível')
                    empresa = vaga.get('careerPageName', 'Empresa não informada')

                    if any(t in titulo.lower() for t in TERMOS_BLOQUEADOS):
                        continue

                    # Filtro de cidade: presencial/hibrido só São Paulo capital
                    eh_remoto   = 'workplaceTypes' in filtro['params']
                    cidade      = vaga.get('city', '')
                    modelo_vaga = vaga.get('workplaceType', '')
                    if not eh_remoto and modelo_vaga in ['on-site', 'hybrid']:
                        if cidade.lower() != 'são paulo':
                            print(f"  ⛔ Ignorada (cidade): {cidade} - {titulo[:40]}")
                            continue

                    local  = "Remoto - Brasil" if eh_remoto else f"{cidade} - {vaga.get('state','SP')}"
                    modelo = TRADUCAO_MODELO.get(modelo_vaga, "Não informado")
                    tipo   = TRADUCAO_TIPO_VAGA.get(vaga.get('type', ''), "Outros")
                    pcd    = "Sim ♿" if vaga.get('disabilities') else "Não"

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
                        f"🟣 <b>VAGA GUPY - {filtro['nome']}!</b>\n\n"
                        f"💼 <b>Vaga:</b> {titulo}\n"
                        f"🏢 <b>Empresa:</b> {empresa}\n"
                        f"📍 <b>Local:</b> {local}\n"
                        f"💻 <b>Modelo:</b> {modelo}\n"
                        f"📄 <b>Tipo:</b> {tipo}\n"
                        f"♿ <b>PCD:</b> {pcd}\n"
                        f"📅 <b>Data:</b> {data_f} às {hora_f}\n\n"
                        f"🔗 <a href='{link_vaga}'>Aplicar na Gupy</a>"
                    )
                    if enviar_telegram(mensagem):
                        print(f"  ✅ {titulo[:50]}...")
                    time.sleep(2)

                if vagas_velhas >= LIMITE_VELHAS:
                    break
            except Exception as e:
                print(f"  ⚠️ Erro: {e}")
                break

    print("\n✅ Gupy finalizado!")

# --- 5. MOTOR DE BUSCA DA ADZUNA ---
def buscar_vagas_adzuna(conn, cursor):
    print("\n" + "="*50)
    print("🟡 Iniciando varredura na ADZUNA...")
    print("="*50)

    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        print("  ⚠️ Credenciais da Adzuna não encontradas. Pulando...")
        return

    url_base = "https://api.adzuna.com/v1/api/jobs/br/search/1"

    buscas = [
        {"nome": "FRONT END - SP",      "what": "Desenvolvedor Front End",  "where": "São Paulo"},
        {"nome": "FRONT END - SP",      "what": "Frontend Developer",        "where": "São Paulo"},
        {"nome": "FULL STACK - SP",     "what": "Desenvolvedor Full Stack",  "where": "São Paulo"},
        {"nome": "FULL STACK - SP",     "what": "Full Stack Developer",      "where": "São Paulo"},
        {"nome": "ANALISTA DEV - SP",   "what": "Analista Desenvolvedor",    "where": "São Paulo"},
        {"nome": "FRONT END - REMOTO",  "what": "Desenvolvedor Front End",   "where": ""},
        {"nome": "FRONT END - REMOTO",  "what": "Frontend Developer",        "where": ""},
        {"nome": "FULL STACK - REMOTO", "what": "Desenvolvedor Full Stack",  "where": ""},
        {"nome": "FULL STACK - REMOTO", "what": "Full Stack Developer",      "where": ""},
    ]

    for busca in buscas:
        print(f"\n🔎 Adzuna: {busca['nome']} — {busca['what']}...")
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
                print(f"  🛑 Erro HTTP: {resposta.status_code}")
                time.sleep(3)
                continue

            vagas = resposta.json().get('results', [])
            if not vagas:
                print("  🔚 Nenhuma vaga.")
                continue

            for vaga in vagas:
                titulo    = vaga.get('title', '').strip()
                empresa   = vaga.get('company', {}).get('display_name', 'Não informada')
                link_vaga = vaga.get('redirect_url', '')
                local_txt = vaga.get('location', {}).get('display_name', busca['where'] or 'Remoto')

                if not link_vaga or any(t in titulo.lower() for t in TERMOS_BLOQUEADOS):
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
                salario = f"R$ {sal_min:,.0f} – R$ {sal_max:,.0f}" if sal_min else "Não informado"

                mensagem = (
                    f"🟡 <b>VAGA ADZUNA - {busca['nome']}!</b>\n\n"
                    f"💼 <b>Vaga:</b> {titulo}\n"
                    f"🏢 <b>Empresa:</b> {empresa}\n"
                    f"📍 <b>Local:</b> {local_txt}\n"
                    f"💰 <b>Salário:</b> {salario}\n"
                    f"📅 <b>Data:</b> {data_f} às {hora_f}\n\n"
                    f"🔗 <a href='{link_vaga}'>Ver na Adzuna</a>"
                )
                if enviar_telegram(mensagem):
                    print(f"  ✅ {titulo[:50]}...")
                time.sleep(2)

        except Exception as e:
            print(f"  ⚠️ Erro: {e}")
        time.sleep(3)

    print("\n✅ Adzuna finalizado!")

# --- 6. MOTOR DE BUSCA DO GREENHOUSE ---
def buscar_vagas_greenhouse(conn, cursor):
    print("\n" + "="*50)
    print("🟢 Iniciando varredura no GREENHOUSE...")
    print("="*50)

    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}

    for empresa in EMPRESAS_GREENHOUSE:
        print(f"\n🏢 Greenhouse: {empresa}...")
        url = f"https://api.greenhouse.io/v1/boards/{empresa}/jobs?content=true"

        try:
            resposta = requests.get(url, headers=headers, timeout=15)
            if resposta.status_code == 404:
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
                if not any(t in titulo_lower for t in TERMOS_BUSCA):
                    continue

                local_lower = local_txt.lower()
                is_remoto = 'remot' in local_lower
                is_sp = 'são paulo' in local_lower or 'sao paulo' in local_lower or ', sp' in local_lower
                if not is_remoto and not is_sp:
                    continue

                if any(t in titulo_lower for t in TERMOS_BLOQUEADOS):
                    print(f"  ⛔ Ignorada (Pl/Sr): {titulo[:50]}")
                    continue

                cursor.execute('SELECT 1 FROM vagas_enviadas WHERE link = ?', (link_vaga,))
                if cursor.fetchone():
                    continue

                data_hoje = datetime.now().strftime("%d/%m/%Y")
                cursor.execute('INSERT INTO vagas_enviadas VALUES (?, ?, ?)', (link_vaga, data_hoje, titulo))
                conn.commit()

                tipo_local = "REMOTO" if is_remoto else "SP"
                mensagem = (
                    f"🟢 <b>VAGA GREENHOUSE - {tipo_local}!</b>\n\n"
                    f"💼 <b>Vaga:</b> {titulo}\n"
                    f"🏢 <b>Empresa:</b> {empresa.title()}\n"
                    f"📍 <b>Local:</b> {local_txt}\n"
                    f"📅 <b>Data:</b> {data_hoje}\n\n"
                    f"🔗 <a href='{link_vaga}'>Aplicar no Greenhouse</a>"
                )
                if enviar_telegram(mensagem):
                    print(f"  ✅ {titulo[:50]}...")
                time.sleep(2)

        except Exception as e:
            print(f"  ⚠️ Erro: {e}")
        time.sleep(2)

    print("\n✅ Greenhouse finalizado!")

# --- 7. MOTOR DE BUSCA DO LEVER ---
def buscar_vagas_lever(conn, cursor):
    print("\n" + "="*50)
    print("🔵 Iniciando varredura no LEVER...")
    print("="*50)

    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}

    for empresa in EMPRESAS_LEVER:
        print(f"\n🏢 Lever: {empresa}...")
        url = f"https://api.lever.co/v0/postings/{empresa}?mode=json&limit=50"

        try:
            resposta = requests.get(url, headers=headers, timeout=15)
            if resposta.status_code == 404:
                continue
            if resposta.status_code != 200:
                continue

            vagas = resposta.json()
            if not vagas:
                continue

            for vaga in vagas:
                titulo     = vaga.get('text', '').strip()
                link_vaga  = vaga.get('hostedUrl', '')
                categorias = vaga.get('categories', {})
                local_txt  = categorias.get('location', '')
                team       = categorias.get('team', '')

                if not link_vaga:
                    continue

                titulo_lower = titulo.lower()
                if not any(t in titulo_lower for t in TERMOS_BUSCA):
                    continue

                local_lower = local_txt.lower()
                is_remoto = 'remot' in local_lower
                is_sp = 'são paulo' in local_lower or 'sao paulo' in local_lower or ', sp' in local_lower
                if not is_remoto and not is_sp and local_txt != '':
                    continue

                if any(t in titulo_lower for t in TERMOS_BLOQUEADOS):
                    print(f"  ⛔ Ignorada (Pl/Sr): {titulo[:50]}")
                    continue

                cursor.execute('SELECT 1 FROM vagas_enviadas WHERE link = ?', (link_vaga,))
                if cursor.fetchone():
                    continue

                data_hoje = datetime.now().strftime("%d/%m/%Y")
                cursor.execute('INSERT INTO vagas_enviadas VALUES (?, ?, ?)', (link_vaga, data_hoje, titulo))
                conn.commit()

                tipo_local = "REMOTO" if is_remoto else "SP"
                mensagem = (
                    f"🔵 <b>VAGA LEVER - {tipo_local}!</b>\n\n"
                    f"💼 <b>Vaga:</b> {titulo}\n"
                    f"🏢 <b>Empresa:</b> {empresa.title()}\n"
                    f"📍 <b>Local:</b> {local_txt or 'Não informado'}\n"
                    f"👥 <b>Time:</b> {team or 'Não informado'}\n"
                    f"📅 <b>Data:</b> {data_hoje}\n\n"
                    f"🔗 <a href='{link_vaga}'>Aplicar no Lever</a>"
                )
                if enviar_telegram(mensagem):
                    print(f"  ✅ {titulo[:50]}...")
                time.sleep(2)

        except Exception as e:
            print(f"  ⚠️ Erro: {e}")
        time.sleep(2)

    print("\n✅ Lever finalizado!")

# --- 8. PONTO DE ENTRADA ---
if __name__ == '__main__':
    if not TOKEN or not CHAT_ID:
        print("❌ ERRO: Verifique se o arquivo .env contém TELEGRAM_TOKEN e CHAT_ID_GRUPO.")
    else:
        conn, cursor = iniciar_banco()
        buscar_vagas_gupy(conn, cursor)
        buscar_vagas_adzuna(conn, cursor)
        buscar_vagas_greenhouse(conn, cursor)
        buscar_vagas_lever(conn, cursor)
        conn.close()
        print("\n🏁 Todas as varreduras finalizadas!")

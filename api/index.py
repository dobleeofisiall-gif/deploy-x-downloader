from flask import Flask, request, Response
import json
import requests
from bs4 import BeautifulSoup
import re

app = Flask(__name__)

# Configuración de CORS para Vercel
CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type'
}

def json_response(data, status=200):
    return Response(
        json.dumps(data, indent=2),
        status=status,
        headers={'Content-Type': 'application/json', **CORS_HEADERS}
    )

def obtener_mejor_medio(x_url):
    """
    Extrae la mejor URL directa y el tipo de medio (video/image) de savetwitter.net.
    """
    api_url = "https://savetwitter.net/api/ajaxSearch"
    payload = {"q": x_url, "vt": "twitter"}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Referer': 'https://savetwitter.net/es',
        'X-Requested-With': 'XMLHttpRequest',
        'Content-Type': 'application/x-www-form-urlencoded'
    }

    try:
        response = requests.post(api_url, data=payload, headers=headers, timeout=20)
        response.raise_for_status()
        
        res_json = response.json()
        if res_json.get('status') != 'ok':
            return None
            
        html_content = res_json.get('data', '')
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Buscar todos los enlaces de descarga (pueden tener diferentes clases)
        links = soup.find_all('a', href=True)
        
        videos = []
        images = []
        
        for link in links:
            href = link.get('href')
            if not href or "dl.snapcdn.app" not in href: continue
            
            # El título o el texto del enlace nos dice qué es
            title = (link.get('title') or "").lower()
            text = link.get_text(strip=True).lower()
            
            if 'mp4' in text or 'video' in title:
                # Intentar extraer calidad numérica (ej: 720p)
                quality_match = re.search(r'\((\d+)p\)', text)
                quality_num = int(quality_match.group(1)) if quality_match else 0
                videos.append({'url': href, 'q': quality_num})
            elif 'photo' in title or 'image' in title or 'photo' in text:
                images.append(href)

        if videos:
            best_video = max(videos, key=lambda x: x['q'])
            return {"url": best_video['url'], "type": "video"}
        elif images:
            # Retornar la primera imagen encontrada (suele ser la de mayor calidad)
            return {"url": images[0], "type": "image"}
            
        return None
    except Exception:
        return None

@app.route('/download', methods=['GET', 'OPTIONS'])
def download():
    if request.method == 'OPTIONS': return '', 204, CORS_HEADERS
    url_param = request.args.get('url')
    if not url_param: return json_response({"success": False, "message": "Falta el parámetro 'url'"}, 400)
    
    resultado = obtener_mejor_medio(url_param)
    if not resultado: return json_response({"success": False, "message": "No se pudo obtener el enlace"}, 404)
    
    return json_response({
        "success": True,
        "type": resultado["type"],
        "url": resultado["url"]
    }, 200)

@app.route('/', methods=['GET'])
def index():
    return json_response({
        "name": "X Downloader API",
        "status": "online",
        "usage": "/download?url=TWEET_URL"
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

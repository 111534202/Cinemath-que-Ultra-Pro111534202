import requests

API_KEY = "d38123a1f7bdae237bd3d0ac8ab7d42b" 
BASE_URL = "https://api.themoviedb.org/3"

GENRE_MAP = {}

def update_genre_list():
    """從 TMDB 官方獲取最新的類型對照表，防止類型顯示為 '其他'"""
    global GENRE_MAP
    url = f"{BASE_URL}/genre/movie/list?api_key={API_KEY}&language=zh-TW"
    try:
        res = requests.get(url, timeout=5).json()
        for g in res.get('genres', []):
            GENRE_MAP[g['id']] = g['name']
    except:
        # 備用對照表
        GENRE_MAP = {28: "動作", 35: "喜劇", 18: "劇情", 878: "科幻", 16: "動畫", 12: "冒險", 27: "恐怖"}

def get_genre_name(genre_ids):
    if not GENRE_MAP: update_genre_list()
    if not genre_ids: return "其他"
    return GENRE_MAP.get(genre_ids[0], "其他")

def format_movie_data(item):
    """格式化 API 資料，確保包含所有必要的鍵值"""
    return {
        "title": item.get("title") or item.get("name") or "未知作品",
        "genre": get_genre_name(item.get("genre_ids", [])),
        "year": (item.get("release_date", "2025") + "----")[:4],
        "api_rating": round(item.get("vote_average", 0), 1),
        "user_rating": 0.0,
        "favorite": False,
        "overview": item.get("overview", "暫無簡介。") if item.get("overview") else "暫無簡介。",
        "poster_url": f"https://image.tmdb.org/t/p/w500{item.get('poster_path')}" if item.get('poster_path') else ""
    }

def fetch_bulk_data(pages=2):
    update_genre_list()
    movies = []
    try:
        for p in range(1, pages + 1):
            url = f"{BASE_URL}/movie/top_rated?api_key={API_KEY}&language=zh-TW&page={p}"
            res = requests.get(url, timeout=5).json()
            for item in res.get('results', []):
                movies.append(format_movie_data(item))
        return movies
    except: return []

def search_one(title):
    update_genre_list()
    url = f"{BASE_URL}/search/movie?api_key={API_KEY}&query={title}&language=zh-TW"
    try:
        res = requests.get(url, timeout=5).json()
        if res.get('results'):
            return format_movie_data(res['results'][0])
    except: pass
    return None
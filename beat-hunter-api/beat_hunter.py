import yt_dlp
from flask import Flask, request, jsonify
from flask_cors import CORS
import concurrent.futures

app = Flask(__name__)
CORS(app)

def fetch_results(query, ydl_opts):
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(query, download=False)
            return info.get('entries', []) if info else []
        except:
            return []

def search_youtube(base_query, min_views, max_views, limit, exclude_ids=None):
    exclude_ids = set(exclude_ids or [])
    results = []
    
    # ვიყენებთ ytsearch500-ს, რომ ძალიან ბევრი ვიდეო გადავამოწმოთ
    # ეს გარანტიას იძლევა, რომ მცირენახვიანი ბიტები აუცილებლად მოხვდება სიაში
    search_queries = [
        f"ytsearch500:{base_query} type beat",
        f"ytsearch500:{base_query} instrumental"
    ]
    
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'force_generic_extractor': True,
        'dump_single_json': True,
    }

    MUST_HAVE = ["beat", "instrumental", "prod", "type", "free", "mix"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(fetch_results, q, ydl_opts) for q in search_queries]
        
        for future in concurrent.futures.as_completed(futures):
            entries = future.result()
            for entry in entries:
                if not entry or len(results) >= limit:
                    break
                
                v_id = entry.get('id')
                title = entry.get('title', '').lower()
                
                if v_id in exclude_ids: continue
                
                # მკაცრი ფილტრი, რომ მხოლოდ ბიტები იყოს
                if not any(word in title for word in MUST_HAVE):
                    continue
                
                views = entry.get('view_count', 0) or 0
                if min_views <= views <= max_views:
                    results.append({
                        "id": v_id,
                        "title": entry.get('title'),
                        "thumbnail": f"https://i.ytimg.com/vi/{v_id}/mqdefault.jpg",
                        "url": f"https://www.youtube.com/watch?v={v_id}",
                        "views": views,
                        "author": entry.get('uploader', "Artist")
                    })
                    exclude_ids.add(v_id)
            
            if len(results) >= limit:
                break

    return results[:limit]

@app.route('/api/search', methods=['POST'])
def search():
    try:
        data = request.json
        res = search_youtube(
            data.get('q', ''),
            int(data.get('min_views', 0)),
            int(data.get('max_views', 1000000)),
            int(data.get('limit', 20)),
            data.get('exclude_ids', [])
        )
        return jsonify(res)
    except Exception as e:
        print(f"Error: {e}")
        return jsonify([])

if __name__ == '__main__':
    app.run(port=5000, debug=True)
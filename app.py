import os
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")
load_dotenv(PROJECT_DIR / ".env.local", override=True)

from api.movies import (
    MOVIES,
    backdrops,
    cast,
    countdown,
    has_tmdb,
    utc_now_iso,
)


app = Flask(__name__)


@app.get("/")
def index():
    return send_file(Path(__file__).resolve().parent / "index.html")


@app.get("/api/movies")
def movies_api():
    movie_id = request.args.get("id")

    if "debug" in request.args:
        return jsonify({
            "ok": True,
            "tmdbConfigured": has_tmdb(),
            "movieCount": len(MOVIES),
            "time": utc_now_iso(),
            "path": request.path,
            "envKeys": [key for key in ("TMDB_API_KEY", "TMDB_TOKEN") if os.environ.get(key)],
        })

    if movie_id:
        movie = next((item for item in MOVIES if item["id"] == movie_id), None)
        if not movie:
            return jsonify({"error": f"Movie not found: {movie_id}"}), 404

        media = backdrops(movie)
        response = {
            "serverTime": utc_now_iso(),
            "movie": {**movie, **media},
            "countdown": countdown(movie["releaseDate"]),
            "backdropUrl": media["backdropUrl"],
            "posterUrl": media["posterUrl"],
            "cast": cast(movie),
            "tmdb": {"configured": has_tmdb()},
        }
        return jsonify(response), 200

    catalog = []
    for movie in MOVIES:
        catalog.append({**movie, **backdrops(movie)})

    response = jsonify({
        "serverTime": utc_now_iso(),
        "movies": catalog,
    })
    response.headers["Cache-Control"] = "public, s-maxage=300, stale-while-revalidate=3600"
    return response


@app.errorhandler(Exception)
def server_error(error):
    app.logger.exception("Unhandled Flask request error")
    return jsonify({
        "error": "Server error",
        "message": str(error),
    }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9878, debug=False)

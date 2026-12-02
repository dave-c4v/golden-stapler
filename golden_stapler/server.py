"""Tiny web server for the game UI. Standard library only.

    python -m golden_stapler.server                      # plays the fixture game
    python -m golden_stapler.server --game <game-id>     # plays a game from sandbox/

Open http://localhost:8000
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from golden_stapler.game import Game, give_hint, judge_accusation

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "ui" / "index.html"
GAME: Game = None  # set in main()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._send(200, UI.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/game":
            return self._send(200, GAME.public_view())
        self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        try:
            if self.path == "/api/hint":
                hint = give_hint(GAME.solution(), body.get("found", []), body.get("message") or "Can we have a hint?")
                GAME.log("hint", body, hint, file="play_log.jsonl")
                return self._send(200, {"hint": hint})
            if self.path == "/api/accuse":
                ruling = judge_accusation(GAME.solution(), body.get("accusation", ""))
                GAME.log("accuse", body, json.dumps(ruling), file="play_log.jsonl")
                return self._send(200, ruling)
        except Exception as e:  # surface API errors in the UI instead of hanging
            return self._send(500, {"error": str(e)})
        self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


def main():
    global GAME
    p = argparse.ArgumentParser()
    p.add_argument("--game", help="game id in sandbox/ (default: the fixture game)")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()
    GAME = Game(args.game) if args.game else Game("game_001", root=ROOT / "fixtures")
    print(f"Golden Stapler: game {GAME.game_id} at http://localhost:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

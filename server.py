#!/usr/bin/env python3
"""Palate web server. Python 3 standard library only.

Serves the web app and the JSON API of plan Section 9.
Run: python3 server.py  (port from env PORT, default 8000, binds 127.0.0.1)
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from palate.catalog import CatalogStore, CATEGORIES
from palate.profile import build_profile, ProfileError
from palate.recommend import recommend, group_recommendations
from palate.explain import explain
from palate.card import build_card

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")

STORE = None


def get_store():
    global STORE
    if STORE is None:
        STORE = CatalogStore.from_file()
    return STORE


def public_profile(profile):
    """Profile shape for HTTP responses: vector omitted, values rounded."""
    return {
        "pick_ids": profile["pick_ids"],
        "pick_count": profile["pick_count"],
        "category_counts": profile["category_counts"],
        "tag_affinity": {k: round(v, 4) for k, v in profile["tag_affinity"].items()},
        "theme_affinity": {k: round(v, 4) for k, v in profile["theme_affinity"].items()},
        "attribute_means": {k: round(v, 4) for k, v in profile["attribute_means"].items()},
    }


def error_body(code, message):
    return {"error": {"code": code, "message": message}}


def parse_picks(body_bytes):
    """Parse and validate a picks request body. Returns (picks, error)."""
    try:
        data = json.loads(body_bytes.decode("utf-8") if body_bytes else "")
    except Exception:
        return None, (400, "bad_request", "request body must be valid JSON")
    if not isinstance(data, dict) or "picks" not in data:
        return None, (400, "bad_request", "request body must be an object with a picks list")
    picks = data["picks"]
    if not isinstance(picks, list) or not all(isinstance(p, str) for p in picks):
        return None, (400, "bad_request", "picks must be a list of strings")
    return picks, None


def build_profile_or_error(store, picks):
    """Returns (profile, loved_items, error_tuple)."""
    try:
        profile = build_profile(store, picks)
    except ProfileError as exc:
        return None, None, (400, exc.code, exc.message)
    loved = [store.get(pid) for pid in profile["pick_ids"]]
    return profile, loved, None


def handle_catalog(store, query):
    """GET /api/catalog logic. Returns (status, payload)."""
    category = query.get("category", [None])[0]
    q = query.get("q", [None])[0]
    limit_raw = query.get("limit", [None])[0]
    if category is not None and category not in CATEGORIES:
        return 400, error_body("bad_request", f"unknown category: {category}")
    limit = 200
    if limit_raw is not None:
        try:
            limit = int(limit_raw)
        except ValueError:
            return 400, error_body("bad_request", "limit must be an integer")
        if limit < 1 or limit > 200:
            return 400, error_body("bad_request", "limit must be from 1 to 200")
    items = store.search(query=q, category=category)[:limit]
    return 200, {"items": items, "count": len(items)}


def handle_profile(store, body):
    picks, err = parse_picks(body)
    if err:
        return err[0], error_body(err[1], err[2])
    profile, _loved, err = build_profile_or_error(store, picks)
    if err:
        return err[0], error_body(err[1], err[2])
    return 200, public_profile(profile)


def handle_recommendations(store, body):
    picks, err = parse_picks(body)
    if err:
        return err[0], error_body(err[1], err[2])
    profile, loved, err = build_profile_or_error(store, picks)
    if err:
        return err[0], error_body(err[1], err[2])
    recs = recommend(profile, store)
    for rec in recs:
        rec_out = {
            "item": rec["item"],
            "score": rec["score"],
            "kind": rec["kind"],
            "category": rec["category"],
            "explanation": explain(rec, profile, loved),
        }
        rec.clear()
        rec.update(rec_out)
    groups = group_recommendations(recs)
    # Strip the internal category key from each pick; the group carries it.
    for group in groups:
        for pick in group["picks"]:
            pick.pop("category", None)
    return 200, {"recommendations": groups}


def handle_card(store, body):
    picks, err = parse_picks(body)
    if err:
        return err[0], error_body(err[1], err[2])
    profile, loved, err = build_profile_or_error(store, picks)
    if err:
        return err[0], error_body(err[1], err[2])
    titles = [it["title"] for it in loved]
    card = build_card(profile, titles=titles, loved_items=loved)
    card["share_path"] = "/card.html?p=" + ",".join(profile["pick_ids"])
    return 200, card


STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/card.html": ("card.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/card.js": ("card.js", "text/javascript; charset=utf-8"),
    "/vocab-display.js": ("vocab-display.js", "text/javascript; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status, text, content_type="text/plain; charset=utf-8"):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        store = get_store()
        if path == "/api/catalog":
            status, payload = handle_catalog(store, parse_qs(parsed.query))
            self._send_json(status, payload)
            return
        if path.startswith("/api/catalog/"):
            item_id = path[len("/api/catalog/"):]
            item = store.get(item_id)
            if item is None:
                self._send_json(404, error_body("unknown_item", f"unknown item id: {item_id}"))
            else:
                self._send_json(200, {"item": item})
            return
        if path.startswith("/api/"):
            self._send_json(404, error_body("not_found", f"unknown api route: {path}"))
            return
        if path in STATIC:
            filename, content_type = STATIC[path]
            full = os.path.join(WEB, filename)
            if os.path.exists(full):
                with open(full, "rb") as fh:
                    body = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        self._send_text(404, "Not found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else b""
        store = get_store()
        handlers = {
            "/api/profile": handle_profile,
            "/api/recommendations": handle_recommendations,
            "/api/card": handle_card,
        }
        if path in handlers:
            status, payload = handlers[path](store, body)
            self._send_json(status, payload)
            return
        if path.startswith("/api/"):
            self._send_json(404, error_body("not_found", f"unknown api route: {path}"))
            return
        self._send_text(404, "Not found")


def main():
    if os.environ.get("PALATE_ENABLE_LLM_POLISH", "0") == "1" and not os.environ.get("PALATE_LLM_API_KEY"):
        print("LLM polish enabled but no key set; using templates")
    store = get_store()
    print(f"Catalog loaded: {len(store.all_items())} items")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Palate running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

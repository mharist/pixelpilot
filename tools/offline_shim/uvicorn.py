import asyncio, json, signal, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from fastapi.responses import JSONResponse

def run(app, host="127.0.0.1", port=8000, log_level="warning"):
    loop = asyncio.new_event_loop()
    cm = app.lifespan(app)
    loop.run_until_complete(cm.__aenter__())
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def _go(self, method):
            fn = app.routes.get((method, self.path.split("?")[0]))
            if fn is None:
                code, out = 404, {"detail": "not found"}
            else:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    res = fn(json.loads(self.rfile.read(n) or b"{}")) if method == "POST" and fn.__code__.co_argcount else fn()
                    if isinstance(res, JSONResponse): code, out = res.status_code, res.content
                    else: code, out = 200, res
                except Exception as e:
                    code, out = 500, {"detail": repr(e)}
            data = json.dumps(out).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
        def do_GET(self): self._go("GET")
        def do_POST(self): self._go("POST")
    srv = ThreadingHTTPServer((host, port), H)
    srv.daemon_threads = True
    def stop(*_): threading.Thread(target=srv.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    try: srv.serve_forever()
    finally:
        loop.run_until_complete(cm.__aexit__(None, None, None))

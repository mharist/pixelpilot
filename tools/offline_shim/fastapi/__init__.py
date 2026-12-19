"""Minimal stdlib stand-in for FastAPI (offline dev only): just what gga.gateway uses."""
class FastAPI:
    def __init__(self, lifespan=None):
        self.lifespan = lifespan
        self.routes = {}
    def _reg(self, method, path):
        def deco(fn):
            self.routes[(method, path)] = fn
            return fn
        return deco
    def get(self, path): return self._reg("GET", path)
    def post(self, path): return self._reg("POST", path)

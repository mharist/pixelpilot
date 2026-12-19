class JSONResponse:
    def __init__(self, content, status_code=200):
        self.content, self.status_code = content, status_code

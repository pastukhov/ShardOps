class BackendAPIError(Exception):
    def __init__(self, detail: str, *, status_code: int, body: object | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
        self.body = body


class BackendTransportError(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail

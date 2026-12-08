import json
import os
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


PORT = 5555
MAX_REQUEST_BYTES = 1024 * 1024
CLIENT_TIMEOUT = 15
MODEL_TIMEOUT = 60


def ask_model(endpoint, model, api_key, query):
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {"model": model, "messages": [{"role": "user", "content": query}]}
    request = Request(endpoint, json.dumps(payload).encode("utf-8"), headers, method="POST")
    with urlopen(request, timeout=MODEL_TIMEOUT) as response:
        result = json.load(response)
    answer = result["choices"][0]["message"]["content"]
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("The model returned no text")
    return answer


class AskHandler(BaseHTTPRequestHandler):
    timeout = CLIENT_TIMEOUT

    def __init__(self, *args, ask):
        self.ask = ask
        super().__init__(*args)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlsplit(self.path).path != "/ask":
            self.send_json(404, {"error": "Endpoint not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Content-Type must be application/json"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            self.send_json(400, {"error": "A JSON request body is required"})
            return
        if length > MAX_REQUEST_BYTES:
            self.send_json(413, {"error": "Request body is too large"})
            return

        try:
            payload = json.loads(self.rfile.read(length))
            query = payload["query"]
            if not isinstance(query, str) or not query.strip():
                raise ValueError
            query.encode("utf-8")
        except (ValueError, KeyError, TypeError, RecursionError):
            self.send_json(400, {"error": "query must be a non-empty JSON string"})
            return
        except TimeoutError:
            self.send_json(408, {"error": "Request body timed out"})
            return

        try:
            answer = self.ask(query)
            answer.encode("utf-8")
        except (URLError, OSError, ValueError, KeyError, IndexError, TypeError, RecursionError) as error:
            self.log_error("Model request failed (%s)", type(error).__name__)
            self.send_json(502, {"error": "The model did not return a usable response"})
            return
        self.send_json(200, {"answer": answer})


def main():
    base_url = os.environ.get("OPENAI_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "").strip()
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    try:
        url = urlsplit(base_url)
    except ValueError:
        raise SystemExit("Set OPENAI_BASE_URL to an HTTP(S) API base URL") from None
    if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment:
        raise SystemExit("Set OPENAI_BASE_URL to an HTTP(S) API base URL")
    if not model:
        raise SystemExit("Set OPENAI_MODEL to the name served by the API")

    ask = partial(ask_model, f"{base_url}/chat/completions", model, api_key)
    handler = partial(AskHandler, ask=ask)
    with ThreadingHTTPServer(("0.0.0.0", PORT), handler) as server:
        print(f"Listening on port {PORT}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()

import numpy as np
import json
import traceback

from time import time
from http.server import BaseHTTPRequestHandler, HTTPServer


INIT_DONE = False


# ============================================================
# Matrix multiplication
# ============================================================

def matmul(n):
    A = np.random.rand(n, n)
    B = np.random.rand(n, n)

    # Measure only matrix multiplication latency
    start = time()
    C = np.matmul(A, B)
    latency = time() - start

    # Explicitly delete execution-related objects
    del A
    del B
    del C

    return latency


# ============================================================
# Function handler
# ============================================================

def main(event):
    latencies = {}
    timestamps = {}

    timestamps["starting_time"] = time()

    n = int(event["n"])
    metadata = event["metadata"]

    result = matmul(n)

    latencies["function_execution"] = result

    timestamps["finishing_time"] = time()

    return {
        "latencies": latencies,
        "timestamps": timestamps,
        "metadata": metadata
    }


# ============================================================
# OpenWhisk HTTP handler
# ============================================================

class OpenWhiskHandler(BaseHTTPRequestHandler):

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        return json.loads(body.decode("utf-8")) if body else {}

    def send_json(self, status, response):
        data = json.dumps(response).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()

        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {
                "status": "ok",
                "init_done": INIT_DONE
            })
        else:
            self.send_json(404, {
                "error": "not found"
            })

    def do_POST(self):
        global INIT_DONE

        try:
            if self.path == "/init":
                self.read_json()

                INIT_DONE = True

                self.send_json(200, {
                    "ok": True
                })

            elif self.path == "/run":
                payload = self.read_json()

                # Support OpenWhisk and direct JSON payloads
                event = payload.get("value", payload)

                result = main(event)

                self.send_json(200, result)

            else:
                self.send_json(404, {
                    "error": "not found"
                })

        except Exception as exc:
            self.send_json(502, {
                "error": str(exc),
                "traceback": traceback.format_exc()
            })


# ============================================================
# Start HTTP server
# ============================================================

if __name__ == "__main__":
    print("Listening on 0.0.0.0:8080", flush=True)

    server = HTTPServer(
        ("0.0.0.0", 8080),
        OpenWhiskHandler
    )

    server.serve_forever()

# Start the local web server for the GreenCart interface

from http.server import HTTPServer
import webbrowser

from web_interface.routes import RestockHandler


class ExclusiveHTTPServer(HTTPServer):
    allow_reuse_address = False


def start_server(port=8000):
    server = ExclusiveHTTPServer(("127.0.0.1", port), RestockHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"GreenCart running at {url}  (Press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()
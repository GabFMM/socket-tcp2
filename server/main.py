from constants import HOST, PORT

import socket
import threading
from datetime import datetime, timezone
from pathlib import Path

def sendResponse(conn, version: str, status: int, info: str, endpoint: str):
    response =  f"{version} {status} {info}\r\n"

    now = datetime.now(timezone.utc)
    response += f"Date: {now.strftime('%a, %d %b %Y %H:%M:%S GMT')}\r\n"
    
    response += "Server: PythonServer/1.0\r\n"

    file = Path(endpoint)
    extension = file.suffix
    
    if extension == ".html":
        response += "Content-Type: text/html\r\n"
    elif extension == ".png":
        response += "Content-Type: image/png\r\n"
    else:
        raise Exception("Extensão não tratada: " + extension)

    with open(f"www{endpoint}", "rb") as f:
        body = f.read()

    response += f"Content-Length: {len(body)}\r\n"
    response += "Connection: close\r\n\r\n"

    conn.sendall(response.encode() + body)

def sendIndex(conn, version: str):
    sendResponse(conn, version, 200, "OK", "/index.html")

def sendFile(conn, version: str, endpoint: str):
    root = Path("www").resolve()

    file = root / endpoint.lstrip("/")

    if root in file.parents and file.is_file():
        sendResponse(conn, version, 200, "OK", endpoint)
    else:
        sendResponse(conn, version, 404, "Not Found", "/notfound.html")

def client_thread(conn):
    while True:
        try:
            request = conn.recv(4096).decode()

            if not request:
                break

            firstLine = request.split("\r\n")[0]
            method, endpoint, version = firstLine.split()

            if method == "GET":
                if endpoint == "/" or endpoint == "/index.html":
                    sendIndex(conn, version)
                else:
                    sendFile(conn, version, endpoint)

        except (OSError, ConnectionResetError):
            break
        
    conn.close()

if __name__ == "__main__":
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, PORT))
        sock.listen(10)

        while True:
            conn, addr = sock.accept()

            threading.Thread(
                target=client_thread,
                args=(conn,),
                daemon=True
            ).start()
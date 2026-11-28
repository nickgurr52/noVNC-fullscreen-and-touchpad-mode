"""Run websockify with handshake timeouts.

On Windows websockify starts one python.exe per incoming connection and never
times out the TLS/HTTP handshake. Connections that open and stall (port
scanners, browser preconnects, dropped clients) leave those processes alive
forever until Windows runs out of commit memory (0xc000012d).
"""
from websockify import websocketproxy, websockifyserver

HANDSHAKE_TIMEOUT = 15  # seconds per socket op during TLS + HTTP request

_do_handshake = websockifyserver.WebSockifyServer.do_handshake
_handle_websocket = websockifyserver.WebSockifyRequestHandler.handle_websocket


def do_handshake(self, sock, address):
    sock.settimeout(HANDSHAKE_TIMEOUT)
    return _do_handshake(self, sock, address)


def handle_websocket(self):
    # Upgraded to a VNC session: idle is normal here, --heartbeat catches dead peers
    self.connection.settimeout(None)
    return _handle_websocket(self)


# Module level so spawned child processes (re-import of this file) get the patch too
websockifyserver.WebSockifyServer.do_handshake = do_handshake
websockifyserver.WebSockifyRequestHandler.handle_websocket = handle_websocket

if __name__ == '__main__':
    websocketproxy.websockify_init()

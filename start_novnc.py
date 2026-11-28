"""Run websockify in a single process.

On Windows websockify starts a new python.exe for every incoming connection.
Loading vnc.html alone opens ~90 connections (one per file), and any process
that fails to start (0xc0000142 / 0xc000012d) stays alive behind its error
dialog, so they pile up. Here each connection runs in a thread instead, and
the TLS/HTTP handshake gets a timeout so stalled connections can't hang forever.
"""
import threading

from websockify import websocketproxy, websockifyserver

HANDSHAKE_TIMEOUT = 15  # seconds per socket op during TLS + HTTP request


class ConnectionThread(threading.Thread):
    """Stand-in for multiprocessing.Process(target=top_new_client, args=(sock, addr))."""

    def __init__(self, target, args):
        sock, address = args
        # websockify closes its socket right after start(), so keep our own handle
        super().__init__(target=self._run, args=(target, sock.dup(), address), daemon=True)

    @staticmethod
    def _run(target, sock, address):
        try:
            target(sock, address)
        finally:
            sock.close()

    def terminate(self):
        pass  # daemon thread, ends with the process


class ThreadingInsteadOfMultiprocessing:
    Process = ConnectionThread

    @staticmethod
    def active_children():
        return [t for t in threading.enumerate() if isinstance(t, ConnectionThread)]


_do_handshake = websockifyserver.WebSockifyServer.do_handshake
_handle_websocket = websockifyserver.WebSockifyRequestHandler.handle_websocket


def do_handshake(self, sock, address):
    sock.settimeout(HANDSHAKE_TIMEOUT)
    return _do_handshake(self, sock, address)


def handle_websocket(self):
    # Upgraded to a VNC session: idle is normal here, --heartbeat catches dead peers
    self.connection.settimeout(None)
    return _handle_websocket(self)


websockifyserver.multiprocessing = ThreadingInsteadOfMultiprocessing
websockifyserver.WebSockifyServer.do_handshake = do_handshake
websockifyserver.WebSockifyRequestHandler.handle_websocket = handle_websocket

if __name__ == '__main__':
    websocketproxy.websockify_init()

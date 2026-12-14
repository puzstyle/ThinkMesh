"""Exercise the Dart repository against a private temporary Ubuntu TLS workspace."""
import asyncio
import os
from pathlib import Path
import socket
import subprocess
import tempfile

import uvicorn

from demo import ROOT, Store, create_app, review, sessions_dir


async def relay(reader, writer):
    """Relay opaque bytes in one direction for the fixed test connection."""
    try:
        while chunk := await reader.read(16384):
            writer.write(chunk)
            await writer.drain()
    finally:
        writer.close()


async def exercise(folder):
    """Make two independent HTTPS clients share one synthetic review."""
    cert, key = folder / "server.crt", folder / "server.key"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                    "-keyout", str(key), "-out", str(cert)], check=True, cwd=folder, stderr=subprocess.DEVNULL)
    store = Store(folder / "test.sqlite")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        config = uvicorn.Config(create_app(store, review), ssl_keyfile=str(key), ssl_certfile=str(cert),
                                access_log=False, proxy_headers=False, log_level="error")
        server = uvicorn.Server(config)
        task = asyncio.create_task(server.serve(sockets=[sock]))
        connected = asyncio.Event()

        async def tunnel(reader, writer):
            """Accept only CONNECT to this test's ephemeral loopback TLS server."""
            try:
                header = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5)
                if not header.startswith(f"CONNECT 127.0.0.1:{port} HTTP/".encode()):
                    return
                upstream, stream = await asyncio.open_connection("127.0.0.1", port)
                connected.set()
                writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                await asyncio.gather(relay(reader, stream), relay(upstream, writer))
            except (OSError, asyncio.IncompleteReadError):
                pass
            finally:
                writer.close()

        try:
            while not server.started:
                if task.done():
                    await task
                    raise RuntimeError("TLS startup failed")
                await asyncio.sleep(.05)
            env = dict(os.environ, DEMO_ORIGIN=f"https://127.0.0.1:{port}", DEMO_CA=str(cert),
                       DEMO_PAIR_ONE=store.issue_code(), DEMO_PAIR_TWO=store.issue_code())
            async with await asyncio.start_server(tunnel, "127.0.0.1", 0) as proxy:
                env["DEMO_PROXY"] = str(proxy.sockets[0].getsockname()[1])
                await asyncio.to_thread(subprocess.run, ["dart", str(ROOT / "client/tool/workspace_probe.dart")],
                                        cwd=folder, env=env, check=True, timeout=60)
                if not connected.is_set():
                    raise RuntimeError("Proxy route not exercised")
        finally:
            server.should_exit = True
            await task


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="tls-test-", dir=sessions_dir()) as work:
        asyncio.run(exercise(Path(work)))

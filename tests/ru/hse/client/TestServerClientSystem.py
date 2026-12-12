import base64
import json
import os
import shutil
import socket
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client

# java.io.ObjectOutputStream for Long.valueOf(0), captured independently in Java.
_SERIALIZED_SESSION_ZERO = base64.b64encode(
    bytes.fromhex(
        "aced00057372000e6a6176612e6c616e672e4c6f6e673b8be490cc8f23df0200014a0005"
        "76616c7565787200106a6176612e6c616e672e4e756d62657286ac951d0b94e08b020000"
        "78700000000000000000"
    )
).decode("ascii")


class AuthFixtureServer(ThreadingHTTPServer):
    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), AuthFixtureHandler)
        self.passwords = {}
        self.active_sessions = set()


class AuthFixtureHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        login = data["login"]
        if self.path == "/register" and login not in self.server.passwords:
            self.server.passwords[login] = data["password"]
            result = self._start_session(login)
        elif self.path == "/login" and self.server.passwords.get(login) == data.get(
            "password"
        ):
            result = self._start_session(login)
        elif self.path == "/account/logout":
            if login in self.server.active_sessions and data["session"] == 0:
                self.server.active_sessions.remove(login)
                result = "0"
            else:
                result = "6"
        else:
            result = "3"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(result.encode("utf-8"))

    def _start_session(self, login: str) -> str:
        self.server.active_sessions.add(login)
        return f"0|2|{_SERIALIZED_SESSION_ZERO}"


def _wait_port(port: int, process: subprocess.Popen, log_path: Path) -> None:
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(
        f"Java server did not start on port {port}\n{log_path.read_text()}"
    )


@pytest.fixture(scope="module")
def server_url(tmp_path_factory):
    external_url = os.getenv("SERVER_URL")
    if external_url:
        yield external_url
        return

    jar = Path(__file__).resolve().parents[4] / "server" / "HomeTask04Java.jar"
    if jar.is_file():
        temp_dir = tmp_path_factory.mktemp("java-server")
        java = shutil.which("java")
        if java is None:
            pytest.fail("The supplied Java server requires a JDK on PATH")
        with socket.socket() as reserve_port:
            reserve_port.bind(("127.0.0.1", 0))
            port = reserve_port.getsockname()[1]
        log_path = temp_dir / "server.log"
        with (
            log_path.open("w", encoding="utf-8") as log,
            subprocess.Popen(
                [str(Path(java).resolve()), "-jar", str(jar), str(port)],
                cwd=temp_dir,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            ) as process,
        ):
            try:
                _wait_port(port, process, log_path)
                yield f"http://127.0.0.1:{port}"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
        return

    with AuthFixtureServer() as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


class TestServerClientSystem:
    def test_client_register_success(self, server_url):
        client = Client(server_url, None)
        login = f"loginRegisterCorrect_{uuid4().hex[:12]}"

        account = client.register(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

    def test_client_login_success(self, server_url):
        client = Client(server_url, None)
        login = f"loginCorrectForRelogin_{uuid4().hex[:12]}"
        account = client.register(login, "somePassword")
        assert client.logout(account)

        account = client.login(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

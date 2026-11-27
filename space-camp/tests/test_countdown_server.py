"""CountdownServer tests with a fake UDP socket (no network needed)."""
import json
from unittest import mock

import pytest

from network import countdown_server as cs


class FakeSocket:
    def __init__(self, *args, **kwargs):
        self.sent = []
        self.inbox = []

    def setsockopt(self, *args):
        pass

    def bind(self, addr):
        pass

    def getsockname(self):
        return ("192.168.4.1", 5005)

    def sendto(self, data, addr):
        self.sent.append(json.loads(data))

    def settimeout(self, t):
        pass

    def setblocking(self, flag):
        pass

    def recvfrom(self, n):
        if self.inbox:
            return self.inbox.pop(0), ("192.168.4.2", 5005)
        raise cs.socket.timeout()

    def close(self):
        pass


@pytest.fixture
def server():
    with mock.patch.object(cs.socket, "socket", FakeSocket):
        srv = cs.CountdownServer()
    yield srv
    srv.close()


def test_start_and_reset_broadcast(server):
    server.start(60)
    server.reset()
    assert server.sock.sent[:2] == [{"cmd": "start", "ms": 60000}, {"cmd": "reset"}]


def test_start_game_broadcast(server):
    server.start_game("kabelsalat")
    assert server.sock.sent[-1] == {"cmd": "game", "mode": "kabelsalat"}


def test_wait_for_result_returns_win(server):
    server.sock.inbox = [b"garbage", json.dumps({"cmd": "sync"}).encode(),
                         json.dumps({"cmd": "result", "win": True}).encode()]
    assert server.wait_for_result(timeout=2) is True


def test_wait_for_result_timeout_returns_none(server):
    assert server.wait_for_result(timeout=0.05) is None


def test_wait_for_start_skips_other_messages(server):
    server.sock.inbox = [json.dumps({"cmd": "result", "win": True}).encode(),
                         json.dumps({"cmd": "start_mission"}).encode()]
    assert server.wait_for_start(timeout=2) is True


def test_wait_for_start_timeout(server):
    assert server.wait_for_start(timeout=0.05) is False


def test_flush_drops_stale_packets(server):
    server.sock.inbox = [json.dumps({"cmd": "start_mission"}).encode(),
                         json.dumps({"cmd": "result", "win": False}).encode()]
    assert server.flush() == 2
    assert server.wait_for_start(timeout=0.05) is False

from __future__ import annotations

import json
import socket
from dataclasses import dataclass
from typing import Any

LOBBY_PREFIX = "LOBBY_STATE "
GAME_PREFIX = "GAME_STATE "

@dataclass
class Player:
    name: str
    sock: socket.socket
    buffer: bytearray

    @classmethod
    def connect(cls, name: str, port: int = 2024, timeout: float = 3.0) -> "Player":
        sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        sock.settimeout(timeout)
        return cls(name=name, sock=sock, buffer=bytearray())

    def send_line(self, line: str) -> None:
        data = (line + "\n").encode("utf-8")
        self.sock.sendall(data)

    def read_line(self) -> str | None:
        while True:
            newline_idx = self.buffer.find(b"\n")
            if newline_idx != -1:
                raw = bytes(self.buffer[:newline_idx])
                del self.buffer[: newline_idx + 1]
                if raw.endswith(b"\r"):
                    raw = raw[:-1]
                return raw.decode("utf-8")
            try:
                chunk = self.sock.recv(4096)
            except TimeoutError as exc:
                raise TimeoutError(f"{self.name}: read timed out") from exc
            if not chunk:
                if not self.buffer:
                    return None
                raw = bytes(self.buffer)
                self.buffer.clear()
                return raw.decode("utf-8")
            self.buffer.extend(chunk)

    def expect_line(
            self,
            expected: str,
            *,
            prefix: bool = False,
            allow_eof: bool = False,
    ) -> str:
        line = self.read_line()
        if line is None:
            if allow_eof:
                return ""
            raise AssertionError(f"{self.name}: server closed the connection")
        ok = line.startswith(expected) if prefix else (line == expected)
        if not ok:
            raise AssertionError(f"{self.name}: expected {expected!r}, got {line!r}")
        return line

    def close(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()

def pass_turn(player: Player) -> None:
    player.send_line("END_TURN")
    player.expect_line("OK END_TURN")

def read_game_state(first: Player, second: Player) -> dict[str, Any]:
    state_a = first.expect_line(GAME_PREFIX, prefix=True)
    state_b = second.expect_line(GAME_PREFIX, prefix=True)
    if state_a != state_b:
        raise AssertionError(
            f"Players received different game states.\nA: {state_a}\nB: {state_b}"
        )
    return json.loads(state_a[len(GAME_PREFIX) :])

def join_and_ready_match(port: int = 2024) -> tuple[Player, Player, dict[str, Any]]:
    a = Player.connect("A", port=port)
    b = Player.connect("B", port=port)
    try:
        a.send_line("JOIN Artem")
        a.expect_line("OK JOIN")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        a.send_line("ATTACK 4 4")
        a.expect_line("ERR_NOT_IN_MATCH")

        b.send_line("JOIN Nikita")
        b.expect_line("OK JOIN")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        b.expect_line(LOBBY_PREFIX, prefix=True)

        a.send_line("READY")
        a.expect_line("OK READY")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        b.expect_line(LOBBY_PREFIX, prefix=True)

        b.send_line("READY")
        b.expect_line("OK READY")
        a.expect_line("MATCH_START")
        b.expect_line("MATCH_START")

        initial_state = read_game_state(a, b)
        return a, b, initial_state
    except Exception:
        b.close()
        a.close()
        raise

def walk_to_adjacent(a: Player, b: Player) -> None:
    for cell in ("1 0", "2 0", "3 0", "4 0", "4 1", "4 2", "4 3"):
        a.send_line(f"MOVE {cell}")
        a.expect_line("OK MOVE")
        read_game_state(a, b)
        pass_turn(a)
        read_game_state(a, b)
        pass_turn(b)
        read_game_state(a, b)

def player_by_id(state: dict[str, Any], player_id: int) -> dict[str, Any]:
    for p in state["players"]:
        if p["id"] == player_id:
            return p
    raise AssertionError(f"Player id={player_id} not found in state: {state}")
from __future__ import annotations

import argparse

from tests.common import (
    GAME_PREFIX,
    LOBBY_PREFIX,
    Player,
    player_by_id,
)

def expect_game_state(
        a: Player,
        b: Player,
        turn: int,
        can_move: bool,
        ax: int,
        ay: int,
        bx: int,
        by: int,
) -> None:
    state_a = a.expect_line(GAME_PREFIX, prefix=True)
    state_b = b.expect_line(GAME_PREFIX, prefix=True)
    if state_a != state_b:
        raise AssertionError(
            f"Players received different game states.\nA: {state_a}\nB: {state_b}"
        )

    import json

    state = json.loads(state_a[len(GAME_PREFIX) :])
    p1 = player_by_id(state, 1)
    p2 = player_by_id(state, 2)

    if (
            state["turn"] != turn
            or type(state["can_move"]) is not bool
            or state["can_move"] is not can_move
            or type(state["can_attack"]) is not bool
            or state["can_attack"] is not True
            or p1["x"] != ax
            or p1["y"] != ay
            or p2["x"] != bx
            or p2["y"] != by
    ):
        raise AssertionError(f"Unexpected game state: {state_a}")


def run(port: int = 2024) -> None:
    a: Player | None = None
    b: Player | None = None
    try:
        a = Player.connect("A", port=port)
        a.send_line("JOIN Artem")
        a.expect_line("OK JOIN")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        a.send_line("END_TURN")
        a.expect_line("ERR_NOT_IN_MATCH")

        b = Player.connect("B", port=port)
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
        expect_game_state(a, b, 1, True, 0, 0, 4, 4)

        b.send_line("END_TURN")
        b.expect_line("ERR_NOT_YOUR_TURN")
        a.send_line("MOVE 1 0")
        a.expect_line("OK MOVE")
        expect_game_state(a, b, 1, False, 1, 0, 4, 4)

        a.send_line("END_TURN")
        a.expect_line("OK END_TURN")
        expect_game_state(a, b, 2, True, 1, 0, 4, 4)
        b.send_line("MOVE 3 4")
        b.expect_line("OK MOVE")
        expect_game_state(a, b, 2, False, 1, 0, 3, 4)

        b.send_line("END_TURN")
        b.expect_line("OK END_TURN")
        expect_game_state(a, b, 1, True, 1, 0, 3, 4)
        a.send_line("MOVE 2 0")
        a.expect_line("OK MOVE")
        expect_game_state(a, b, 1, False, 2, 0, 3, 4)

        b.close()
        b = None
        a.expect_line("MATCH_ABORTED")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        print("END_TURN tests passed")
    finally:
        if b is not None:
            b.close()
        if a is not None:
            a.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=2024)
    args = parser.parse_args()
    run(args.port)
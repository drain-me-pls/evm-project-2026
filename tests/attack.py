from __future__ import annotations

import argparse

from tests.common import (
    LOBBY_PREFIX,
    Player,
    join_and_ready_match,
    player_by_id,
    read_game_state,
    walk_to_adjacent,
)

def run(port: int = 2024) -> None:
    a: Player | None = None
    b: Player | None = None
    try:
        a, b, _ = join_and_ready_match(port=port)

        a.send_line("ATTACK 4 4")
        a.expect_line("ERR_INVALID_ATTACK")

        walk_to_adjacent(a, b)

        b.send_line("ATTACK 4 3")
        b.expect_line("ERR_INVALID_ATTACK")
        a.send_line("ATTACK x 4")
        a.expect_line("ERR_INVALID_ATTACK")
        a.send_line("ATTACK 3 3")
        a.expect_line("ERR_INVALID_ATTACK")

        a.send_line("ATTACK 4 4")
        a.expect_line("OK ATTACK")
        state = read_game_state(a, b)
        p1 = player_by_id(state, 1)
        p2 = player_by_id(state, 2)
        if (
                p1["hp"] != 10
                or p2["hp"] != 9
                or state["turn"] != 1
                or type(state["can_attack"]) is not bool
                or state["can_attack"] is not False
                or type(state["can_move"]) is not bool
                or state["can_move"] is not True
        ):
            raise AssertionError(f"Unexpected state after ATTACK: {state}")

        a.send_line("ATTACK 4 4")
        a.expect_line("ERR_INVALID_ATTACK")
        a.send_line("MOVE 3 3")
        a.expect_line("OK MOVE")
        state = read_game_state(a, b)
        p2 = player_by_id(state, 2)
        if p2["hp"] != 9:
            raise AssertionError(f"Repeated ATTACK changed player B's HP to {p2['hp']}")

        b.close()
        b = None
        a.expect_line("MATCH_ABORTED")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        print("ATTACK tests passed")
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
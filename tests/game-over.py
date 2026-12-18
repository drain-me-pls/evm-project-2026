from __future__ import annotations

import argparse
import json

from tests.common import (
    LOBBY_PREFIX,
    Player,
    join_and_ready_match,
    pass_turn,
    player_by_id,
    read_game_state,
    walk_to_adjacent,
)

def run(port: int = 2024) -> None:
    a: Player | None = None
    b: Player | None = None
    try:
        a, b, initial_state = join_and_ready_match(port=port)
        walk_to_adjacent(a, b)

        for hp in range(9, -1, -1):
            a.send_line("ATTACK 4 4")
            a.expect_line("OK ATTACK")
            state = read_game_state(a, b)
            p2 = player_by_id(state, 2)
            if p2.get("hp") != hp:
                raise AssertionError(f"Expected player B HP {hp}, got {p2.get('hp')}")
            if hp > 0:
                pass_turn(a)
                read_game_state(a, b)
                pass_turn(b)
                read_game_state(a, b)

        a.expect_line("GAME_OVER 1")
        b.expect_line("GAME_OVER 1")

        for player in (a, b):
            line = player.expect_line(LOBBY_PREFIX, prefix=True)
            lobby = json.loads(line[len(LOBBY_PREFIX) :])
            players = lobby.get("players", [])
            unready = [
                p for p in players if type(p.get("ready")) is bool and p["ready"] is False
            ]
            if len(players) != 2 or len(unready) != 2:
                raise AssertionError(
                    f"{player.name}: expected both players unready, got {line!r}"
                )

        a.send_line("ATTACK 4 4")
        a.expect_line("ERR_NOT_IN_MATCH")

        a.send_line("READY")
        a.expect_line("OK READY")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        b.expect_line(LOBBY_PREFIX, prefix=True)

        b.send_line("READY")
        b.expect_line("OK READY")
        a.expect_line("MATCH_START")
        b.expect_line("MATCH_START")

        rematch_state = read_game_state(a, b)
        if json.dumps(rematch_state, sort_keys=True, separators=(",", ":")) != json.dumps(
                initial_state, sort_keys=True, separators=(",", ":")
        ):
            raise AssertionError("Rematch did not restore the initial game state")

        b.close()
        b = None
        a.expect_line("MATCH_ABORTED")
        a.expect_line(LOBBY_PREFIX, prefix=True)
        print("GAME_OVER tests passed")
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
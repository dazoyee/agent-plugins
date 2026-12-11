#!/usr/bin/env python3
"""Uniformly choose one MCU team pool for a single assemble-mcu invocation."""

from __future__ import annotations

import json
import secrets
import sys
from pathlib import Path
from typing import Any


ROSTER_PATH = Path(__file__).resolve().parents[1] / "teams.json"


def load_teams() -> list[dict[str, Any]]:
    data = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    teams = data.get("teams")
    if not isinstance(teams, list) or not teams:
        raise ValueError("teams.json must contain a non-empty 'teams' array")

    ids: set[str] = set()
    team_characters: set[str] = set()
    member_owners: dict[str, str] = {}
    for team in teams:
        team_id = team.get("id")
        team_character = team.get("team_character")
        team_call_name = team.get("team_call_name")
        members = team.get("members")
        if not isinstance(team_id, str) or not team_id:
            raise ValueError("each team needs a non-empty id")
        if team_id in ids:
            raise ValueError(f"duplicate team id: {team_id}")
        ids.add(team_id)
        if not isinstance(team_character, str) or not team_character:
            raise ValueError(f"team {team_id} needs a team_character")
        if not isinstance(team_call_name, str) or not team_call_name:
            raise ValueError(f"team {team_id} needs a team_call_name")
        if team_character in team_characters:
            raise ValueError(f"duplicate team character: {team_character}")
        team_characters.add(team_character)
        if not isinstance(members, list):
            raise ValueError(f"team {team_id} needs a members array")
        call_names = {team_call_name}
        for member in members:
            name = member.get("name")
            call_name = member.get("call_name")
            if not isinstance(name, str) or not name:
                raise ValueError(f"team {team_id} has a member without a name")
            if not isinstance(call_name, str) or not call_name:
                raise ValueError(f"team {team_id} has a member without a call_name")
            if call_name in call_names:
                raise ValueError(f"team {team_id} has a duplicate call_name: {call_name}")
            call_names.add(call_name)
            if name in member_owners:
                raise ValueError(
                    f"character {name} appears in both {member_owners[name]} and {team_id}"
                )
            if name in team_characters:
                raise ValueError(f"team character {name} is also listed as a member")
            member_owners[name] = team_id

    overlap = team_characters.intersection(member_owners)
    if overlap:
        raise ValueError(f"team characters also appear as members: {', '.join(sorted(overlap))}")
    return teams


def main() -> int:
    try:
        teams = load_teams()
        team = secrets.choice(teams)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"assemble-mcu: {error}", file=sys.stderr)
        return 1

    result = {
        "team_id": team["id"],
        "team_call_name": team["team_call_name"],
        "home_series": team["home_series"],
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

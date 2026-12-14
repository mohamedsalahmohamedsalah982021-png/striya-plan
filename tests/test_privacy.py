"""Guard: the example tree and the tests only ever use the fictional roster.

The real account this project was built for must never appear in a public
repository, so no real name is written down here either. The check is generic:
every phBot profile file name has the shape ``<Server>_<Character>.<Kind>.json``,
and this test requires the server part to be one of ``ALLOWED_SERVERS``. A real
server name cannot creep back in, and adding one fails the suite instead of
publishing it.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: The only server name allowed anywhere in this repository.
ALLOWED_SERVERS = {"TestServer"}

PROFILE_NAME = re.compile(r"(?P<server>[A-Za-z0-9]+)_[A-Za-z0-9_]+\.(?:N|Job|J|Lamp|Exit|AutoStyria)\.json$")

TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".toml", ".yml", ".yaml"}


def test_example_tree_uses_only_the_fictional_server():
    profiles = [path.name for path in (ROOT / "examples").rglob("*.json") if PROFILE_NAME.match(path.name)]
    assert len(profiles) >= 4, "the example tree should still ship profile files"
    for name in profiles:
        server = PROFILE_NAME.match(name).group("server")
        assert server in ALLOWED_SERVERS, f"{name} uses a server name that is not the fictional one"


def test_no_other_server_name_anywhere_in_the_repository():
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES or ".git" in path.parts:
            continue
        for match in PROFILE_NAME.finditer(path.read_text(encoding="utf-8")):
            if match.group("server") not in ALLOWED_SERVERS:
                offenders.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
    assert offenders == [], "a profile reference uses a server name that is not the fictional one: " + "; ".join(
        offenders
    )

"""The plugin's configuration, checked as files (no network, no key).

What broke in 0.3.0: `.mcp.json` declared `"type": "sse"` for a streamable-HTTP endpoint and sent no credential. The
server answers 401, Claude Code falls back to OAuth sign-in, vvuq offers none (404 on dynamic client registration),
and the server never connects. The README also said no key was needed.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP = json.loads((ROOT / ".mcp.json").read_text())
PLUGIN = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
MARKET = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
README = (ROOT / "README.md").read_text()


def test_the_server_is_streamable_http_at_the_mcp_path():
    vvuq = MCP["mcpServers"]["vvuq"]
    assert vvuq["type"] == "http"
    assert vvuq["url"] == "https://vvuq.dirkenglund.org/mcp/"


def test_the_key_comes_from_the_users_own_config_never_from_the_repo():
    assert MCP["mcpServers"]["vvuq"]["headers"] == {"Authorization": "Bearer ${user_config.vvuq_api_key}"}
    option = PLUGIN["userConfig"]["vvuq_api_key"]
    assert option["type"] == "string" and option["sensitive"] is True and option["required"] is True
    assert "vvuq.dirkenglund.org/dashboard" in option["description"]


def test_no_credential_is_committed():
    for path in ROOT.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix in {".json", ".md", ".py", ".yml", ".yaml"}:
            text = path.read_text(errors="replace")
            assert not re.search(r"(Bearer|X-API-Key\"?:?\s*\"?)\s*[A-Za-z0-9_\-]{20,}", text), path


def test_versions_agree_between_the_plugin_and_its_marketplace_entry():
    entry = next(p for p in MARKET["plugins"] if p["name"] == PLUGIN["name"])
    assert entry["version"] == PLUGIN["version"] == MARKET["metadata"]["version"]


def test_the_readme_says_a_key_is_needed_and_where_to_get_it():
    assert "No API key needed" not in README
    assert "vvuq.dirkenglund.org/dashboard" in README
    # The documented way to change an option later, from inside a session, by the plugin's full id.
    assert "/plugin configure vvuq4ai@vvuq4ai" in README
    assert "claude plugin configure vvuq4ai`" not in README


def test_the_listing_icon_is_a_square_png_the_directory_accepts():
    import struct
    data = (ROOT / ".claude-plugin" / "icon.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    w, h = struct.unpack(">II", data[16:24])
    assert w == h and 512 <= w <= 2048 and len(data) < 2 * 1024 * 1024

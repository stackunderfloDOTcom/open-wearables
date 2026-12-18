"""Optional OAuth (GitHub) for the HTTP transport, restricted to an allowlist of GitHub logins.

Disabled unless MCP_GITHUB_CLIENT_ID is set. Needed for Claude.ai / Claude Desktop connectors,
which only accept OAuth-protected remote MCP servers.

Env: MCP_PUBLIC_URL (https://host), MCP_GITHUB_CLIENT_ID, MCP_GITHUB_CLIENT_SECRET,
MCP_ALLOWED_GITHUB_USERS (comma-separated logins, required), MCP_JWT_SIGNING_KEY (stable secret).
"""

import os

from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import Middleware


def build_auth():
    client_id = os.environ.get("MCP_GITHUB_CLIENT_ID")
    if not client_id:
        return None
    from fastmcp.server.auth.providers.github import GitHubProvider

    if not os.environ.get("MCP_ALLOWED_GITHUB_USERS", "").strip():
        raise SystemExit("MCP_ALLOWED_GITHUB_USERS is required when OAuth is enabled")
    return GitHubProvider(
        client_id=client_id,
        client_secret=os.environ["MCP_GITHUB_CLIENT_SECRET"],
        base_url=os.environ["MCP_PUBLIC_URL"],
        jwt_signing_key=os.environ["MCP_JWT_SIGNING_KEY"],
        required_scopes=["read:user"],
    )


class AllowlistMiddleware(Middleware):
    """Reject any call whose authenticated GitHub login is not in the allowlist."""

    def __init__(self) -> None:
        raw = os.environ.get("MCP_ALLOWED_GITHUB_USERS", "")
        self.allowed = {u.strip().lower() for u in raw.split(",") if u.strip()}

    async def on_call_tool(self, context, call_next):
        token = get_access_token()
        login = str((token.claims or {}).get("login", "")).lower() if token else ""
        if login not in self.allowed:
            raise ToolError("Access denied")
        return await call_next(context)

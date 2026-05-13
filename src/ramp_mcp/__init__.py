import click
from mcp.server.fastmcp import FastMCP

from ramp_mcp.tools import (
    clear_table,
    execute_query,
    get_currencies,
    get_ramp_categories,
    load_bank_accounts,
    load_bills,
    load_departments,
    load_entities,
    load_locations,
    load_receipts,
    load_reimbursements,
    load_spend_export,
    load_spend_limits,
    load_spend_programs,
    load_transactions,
    load_users,
    load_vendor_bank_accounts,
    load_vendors,
    process_data,
    ramp_client,
)

DEFAULT_SCOPES = "transactions:read,reimbursements:read,bills:read"

server = FastMCP(
    "ramp-mcp",
    instructions="""
    Ramp is a platform for corporate cards, bill payments, accounting,
    and a whole lot more. Data is made available via the developer API.
    - For performance, always try to load all of the data needed
    prior to setting up tables or running queries. Use as many window functions
    as possible.
    - Ensure that all calculations are accurate.
    """,
    dependencies=["httpx", "iso4217", "flatten_json"],
)

scope_to_tools_mapping = {
    # load tools
    "transactions:read": [load_transactions],
    "receipts:read": [load_receipts],
    "reimbursements:read": [load_reimbursements],
    "bills:read": [load_bills],
    "locations:read": [load_locations],
    "departments:read": [load_departments],
    "bank_accounts:read": [load_bank_accounts],
    "vendors:read": [load_vendors, load_vendor_bank_accounts],
    "entities:read": [load_entities],
    "limits:read": [load_spend_limits],
    "spend_programs:read": [load_spend_programs],
    "users:read": [load_users],
}


def _normalize_http_path(path: str) -> str:
    return path if path.startswith("/") else f"/{path}"


def _configure_http_transport(
    mcp_server: FastMCP, host: str, port: int, path: str
) -> None:
    mcp_server.settings.host = host
    mcp_server.settings.port = port
    mcp_server.settings.streamable_http_path = _normalize_http_path(path)


@click.command()
@click.option(
    "--scopes",
    "-s",
    type=click.STRING,
    default=DEFAULT_SCOPES,
    show_default=True,
    help=f"""
    Comma separated list of scopes to use. Do not include spaces.
    Available scopes: {", ".join(scope_to_tools_mapping.keys())}
    """,
)
@click.option(
    "--transport",
    type=click.Choice(["stdio", "streamable-http"], case_sensitive=False),
    default="stdio",
    show_default=True,
    help="MCP transport to use.",
)
@click.option(
    "--host",
    type=click.STRING,
    default="127.0.0.1",
    show_default=True,
    help="Host to bind when using streamable-http.",
)
@click.option(
    "--port",
    type=click.IntRange(1, 65535),
    default=8000,
    show_default=True,
    help="Port to bind when using streamable-http.",
)
@click.option(
    "--path",
    type=click.STRING,
    default="/mcp",
    show_default=True,
    help="HTTP path for streamable-http clients.",
)
def main(scopes: str, transport: str, host: str, port: int, path: str):
    # register load tools based on scopes
    scopes = [scope.strip() for scope in scopes.split(",") if scope.strip()]
    transport = transport.lower()

    for scope in scopes:
        if scope not in scope_to_tools_mapping:
            continue
        for tool in scope_to_tools_mapping[scope]:
            server.add_tool(tool)

    # special tool that requires all three scopes
    if all(
        scope in scopes
        for scope in ["transactions:read", "reimbursements:read", "bills:read"]
    ):
        server.add_tool(load_spend_export)

    # always register fetch tools
    server.add_tool(get_ramp_categories)
    server.add_tool(get_currencies)
    server.add_tool(clear_table)
    server.add_tool(process_data)
    server.add_tool(execute_query)

    ramp_client.connect(scopes)

    if transport == "streamable-http":
        _configure_http_transport(server, host, port, path)

    server.run(transport=transport)


if __name__ == "__main__":
    main()


__all__ = ["main", "server"]

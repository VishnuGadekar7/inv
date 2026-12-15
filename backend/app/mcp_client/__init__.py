import asyncio
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ..db.session import BACKEND, DATABASE_PATH


@asynccontextmanager
async def connect() -> AsyncIterator[ClientSession]:
    """Yield an initialized SDK session and close its pipes and child on exit."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=str(BACKEND),
        env={"DATABASE_URL": f"sqlite:///{DATABASE_PATH.as_posix()}"},
    )
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            async with asyncio.timeout(15):
                await session.initialize()
            yield session

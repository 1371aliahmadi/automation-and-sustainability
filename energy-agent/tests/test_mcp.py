import asyncio

from mcp import Client

from conftest import make_factory
from waiting_agent.factory import Factory
from waiting_agent.mcp_server import make_server
from waiting_agent.tools import Tools


def test_an_mcp_client_can_be_the_agent():
    f = Factory(make_factory().scenario)

    async def play():
        async with Client(make_server(f)) as client:
            async def use(name, **args):
                return (await client.call_tool(name, args)).content[0].text
            names = {t.name for t in (await client.list_tools()).tools}
            early = await use("machine_status")
            texts = [await use("next_alert"), await use("ask_worker"),
                     await use("lower_power", reason="not needed"), await use("done", reason="ok"), await use("result")]
            return names, early, texts

    names, early, texts = asyncio.run(play())
    assert names == set(Tools.NAMES) | {"next_alert", "result"}
    assert early.startswith("ERROR")
    assert texts[0].startswith("ALERT") and "Turn it down." in texts[1] and texts[2].startswith("Done")
    assert f.outcome.lowered_at is not None

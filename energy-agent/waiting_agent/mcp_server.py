"""Step 11. Offer the same tools through MCP, so that any MCP client can be the agent, for example Claude Desktop.

  python -m waiting_agent.mcp_server            starts the server (it waits silently for a client)

The server plays one experiment. The client calls next_alert, works with the tools, and calls next_alert again.
"""
import os

from mcp.server.mcpserver import MCPServer

from .agent import SYSTEM, alert_text
from .factory import Factory
from .scenario import build_scenario
from .score import score, summary
from .tools import Tools


def make_server(factory):
    server = MCPServer("machine-waiting", instructions=SYSTEM + "\nStart with next_alert. After done, call next_alert again.")
    tools = Tools(factory)

    @server.tool()
    def next_alert() -> str:
        """Move on to the next waiting machine and show the alert."""
        if factory.outcomes and not factory.outcome.finished:
            return "ERROR: finish the current alert with done first."
        index = len(factory.outcomes)
        if index >= len(factory.scenario.waits):
            return "No more alerts. Call result."
        factory.begin(index)
        return alert_text(factory)

    @server.tool()
    def result() -> str:
        """Show the score of all finished alerts."""
        return summary(score(factory)).round(1).to_string() if factory.outcomes else "Nothing played yet."

    def need_alert(name, args):
        return tools.call(name, args) if factory.outcomes else "ERROR: call next_alert first."

    # MCP reads the argument names and types from each function, so they are written out here.
    @server.tool(description=Tools.machine_status.__doc__)
    def machine_status() -> str:
        return need_alert("machine_status", {})

    @server.tool(description=Tools.list_rules.__doc__)
    def list_rules() -> str:
        return need_alert("list_rules", {})

    @server.tool(description=Tools.ask_worker.__doc__)
    def ask_worker() -> str:
        return need_alert("ask_worker", {})

    @server.tool(description=Tools.wait_minutes.__doc__)
    def wait_minutes(minutes: int) -> str:
        return need_alert("wait_minutes", {"minutes": minutes})

    @server.tool(description=Tools.save_rule.__doc__)
    def save_rule(decision: str, expires: str, hours: str, quote: str) -> str:
        return need_alert("save_rule", {"decision": decision, "expires": expires, "hours": hours, "quote": quote})

    @server.tool(description=Tools.lower_power.__doc__)
    def lower_power(reason: str) -> str:
        return need_alert("lower_power", {"reason": reason})

    @server.tool(description=Tools.done.__doc__)
    def done(reason: str) -> str:
        return need_alert("done", {"reason": reason})

    return server


if __name__ == "__main__":
    scenario = build_scenario(os.environ.get("MACHINE", "E110"), int(os.environ.get("SEED", "0")),
                              os.environ.get("SPLIT", "dev"))
    make_server(Factory(scenario)).run()

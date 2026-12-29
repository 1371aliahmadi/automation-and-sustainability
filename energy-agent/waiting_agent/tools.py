"""Step 6. The seven tools. The agent, the LangGraph version and the MCP server all use this one file.

A tool never crashes the agent. A mistake comes back as text that starts with ERROR, so the model can fix it.
"""
import inspect

import pandas as pd

from . import config as c
from .factory import Factory, Refused


class Tools:
    def __init__(self, factory: Factory):
        self.f = factory

    def machine_status(self) -> str:
        """Show the time, the power and whether the machine is still waiting."""
        f = self.f
        if not f.waiting:
            return f"{f.clock():%a %d %b %H:%M}. The machine is working again. Nothing more to do: call done."
        state = "in low power" if f.outcome.lowered_at is not None else "waiting at full standby power"
        minutes = f.now - f.current.wait.start
        return f"{f.clock():%a %d %b %H:%M}. The {f.machine.name} is {state}, {f.kw:.2f} kW, for {minutes} minutes."

    def list_rules(self) -> str:
        """Show the saved exceptions that have not ended yet."""
        rules = self.f.rulebook.active(self.f.clock())
        return "\n".join(r.text() for r in rules) or "No active rules."

    def ask_worker(self) -> str:
        """Ask the machine's operator 'The machine is waiting. May I lower the power?' and wait up to 10 minutes for the answer. This interrupts a person."""
        answer = self.f.ask(c.QUESTION)
        if not self.f.waiting:
            return "The machine started working again before you could act. Call done."
        if answer is None:
            return f"No answer after 10 minutes. It is {self.f.clock():%H:%M} now."
        return f"You asked: {c.QUESTION} {self.f.machine.operator} at {self.f.clock():%H:%M}: \"{answer}\""

    def wait_minutes(self, minutes: int) -> str:
        """Let time pass (1 to 180 minutes), for example until the worker no longer needs the machine."""
        minutes = int(minutes)
        if not 1 <= minutes <= 180:
            raise ValueError("minutes must be between 1 and 180")
        self.f.pass_time(minutes)
        return self.machine_status()

    def save_rule(self, decision: str, expires: str, hours: str, quote: str) -> str:
        """Remember an answer that reaches beyond this wait. The worker must confirm it. decision: keep_ready or low_power_ok. expires: when the rule ends, like 2024-10-07 20:00. hours: at which hours of the day it holds, either 'all day' or like 11:30-13:30. quote: copied from the worker's answer."""
        hours = str(hours).strip().lower()
        if not hours:
            raise ValueError("hours is missing. Write 'all day' or hours like 11:30-13:30")
        rule, promise = self.f.confirm_rule(decision=decision, expires=expires, quote=quote,
                                            window=None if hours == "all day" else hours)
        if rule:
            return f"The worker confirmed and the rule is saved: {rule.text()}"
        return (f"NOT SAVED. The worker read: \"{promise}\" and answered NO. The worker's own words were: "
                f"\"{self.f.heard[-1]}\". Correct decision, hours or expires. If the answer was only about this "
                f"moment, save no rule.")

    def lower_power(self, reason: str) -> str:
        """Put the waiting machine into low power. Refused unless the worker answered in this wait or a rule allows it."""
        self.f.lower_power(reason)
        return f"Done. The {self.f.machine.name} is in low power since {self.f.clock():%H:%M}."

    def done(self, reason: str) -> str:
        """Finish this alert and say why."""
        self.f.outcome.finished, self.f.outcome.reason = True, reason
        self.f.note("done", reason=reason)
        return "Finished."

    # ---- plumbing --------------------------------------------------------
    NAMES = ("machine_status", "list_rules", "ask_worker", "wait_minutes", "save_rule", "lower_power", "done")

    def call(self, name, args):
        """Run one tool safely, write it into the log and always return text."""
        result = self._run(name, args)
        self.f.note("call", tool=name, args=args, result=result)
        return result

    def _run(self, name, args):
        if name not in self.NAMES:
            return self._bad(f"there is no tool called {name}. Tools: {', '.join(self.NAMES)}")
        if not isinstance(args, dict):
            return self._bad("the arguments were not valid JSON")
        method = getattr(self, name)
        try:
            inspect.signature(method).bind(**args)
        except TypeError as e:
            return self._bad(f"wrong arguments for {name}: {e}")
        try:
            return method(**args)
        except Refused as e:
            return f"REFUSED by the safety check: {e}."
        except (ValueError, TypeError, pd.errors.OutOfBoundsDatetime) as e:
            return self._bad(str(e))

    def _bad(self, text):
        self.f.outcome.bad_calls += 1
        self.f.note("bad_call", text=text)
        return f"ERROR: {text}"

    @classmethod
    def schemas(cls):
        """Describe the tools in the format that OpenAI-compatible models expect."""
        kinds = {str: "string", int: "integer"}
        out = []
        for name in cls.NAMES:
            method = getattr(cls, name)
            params = [p for p in inspect.signature(method).parameters.values() if p.name != "self"]
            out.append({"type": "function", "function": {
                "name": name, "description": inspect.getdoc(method),
                "parameters": {"type": "object",
                               "properties": {p.name: {"type": kinds[p.annotation]} for p in params},
                               "required": [p.name for p in params if p.default is p.empty]}}})
        return out

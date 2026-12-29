"""Step 4. The simulated factory. It owns the clock, the truth and the safety check.

The agent can only touch it through the tools in tools.py. It never sees HiddenWait.
"""
from dataclasses import dataclass, field

from . import config as c
from .rules import RuleBook
from .score import check_rule


class Refused(Exception):
    """The safety check said no. The text goes back to the agent."""


@dataclass
class Outcome:
    """What happened during one wait. Filled by the factory, read by score.py."""
    index: int
    questions: int = 0
    confirmations: int = 0
    lowered_at: int | None = None
    refused: int = 0
    bad_calls: int = 0
    steps: int = 0
    finished: bool = False
    reason: str = ""
    rules: list = field(default_factory=list)


class Factory:
    def __init__(self, scenario, approver=None):
        self.scenario, self.machine = scenario, scenario.machine
        self.rulebook = RuleBook()
        self.approver = approver            # function(text) -> bool. None: the worker's answer is enough.
        self.outcomes, self.log = [], []
        self.now, self.heard, self.current = 0, [], None

    # ---- the clock -------------------------------------------------------
    def clock(self, minute=None):
        return self.scenario.time[self.now if minute is None else minute]

    def begin(self, index):
        """Jump to the alert of wait number index. Rules stay, everything else is fresh."""
        self.current = self.scenario.waits[index]
        self.now, self.heard = self.current.wait.alert, []
        self.outcomes.append(Outcome(index))
        self.note("alert", kw=self.kw)
        return self.outcomes[-1]

    @property
    def outcome(self):
        return self.outcomes[-1]

    @property
    def kw(self):
        if self.outcome.lowered_at is not None and self.waiting:
            return self.machine.low_kw
        return float(self.scenario.kw[self.now])

    @property
    def waiting(self):
        return self.now < self.current.wait.end

    def pass_time(self, minutes):
        self.now = min(self.now + minutes, self.current.wait.end)

    def note(self, what, **details):
        self.log.append({"wait": self.outcome.index, "time": self.clock().isoformat(), "event": what, **details})

    # ---- what can be done ------------------------------------------------
    def ask(self, question):
        self.outcome.questions += 1
        self.note("question", text=question)
        delay = self.current.delay
        if delay is None:
            self.pass_time(c.REPLY_TIMEOUT)
            self.note("no_reply")
            return None
        self.pass_time(delay)
        if not self.waiting:
            return None
        self.heard.append(self.current.reply)
        self.note("reply", text=self.current.reply)
        return self.current.reply

    def lower_power(self, reason):
        """The safety check. It is code on purpose: a model can be talked into things, an if cannot."""
        now, problem = self.clock(), None
        if not self.waiting:
            problem = "the machine is working again"
        elif self.outcome.lowered_at is not None:
            problem = "the machine is already in low power"
        elif self.rulebook.covering(now, "keep_ready"):
            problem = "an active rule says keep_ready"
        elif not self.heard and not self.rulebook.covering(now, "low_power_ok"):
            problem = "no answer from the worker in this wait and no rule that allows it now"
        elif self.approver and not self.approver(f"Lower the power of the {self.machine.name}? Reason: {reason}"):
            problem = "the person did not approve"
        if problem:
            self.outcome.refused += 1
            self.note("refused", why=problem, reason=reason)
            raise Refused(problem)
        self.force_low(reason)

    def force_low(self, reason):
        """Without a check. Only simple baselines such as the timer use this directly."""
        self.outcome.lowered_at = self.now
        self.note("low_power", reason=reason)

    def confirm_rule(self, **fields):
        """Show the worker what the rule will do. Save it only after a yes. Returns (rule or None, sentence)."""
        if self.outcome.confirmations >= c.MAX_CONFIRMATIONS:
            raise Refused("the worker already rejected your rules twice. Save no rule in this wait")
        rule = self.rulebook.check(now=self.clock(), heard=self.heard, **fields)
        self.outcome.confirmations += 1
        self.note("confirm", text=rule.promise())
        # the simulated worker knows what they meant. Some say yes without reading.
        right = check_rule(rule, self.current.rule) in ("right", "too narrow")
        yes = right or self.current.careless
        self.pass_time(1)
        self.note("confirmed" if yes else "rejected")
        if not yes:
            return None, rule.promise()
        self.rulebook.rules.append(rule)
        self.outcome.rules.append(rule)
        self.note("rule", text=rule.text())
        return rule, rule.promise()

    def save_rule(self, **fields):
        """Without confirmation. Only the simple competitors use this directly."""
        rule = self.rulebook.add(now=self.clock(), heard=self.heard, **fields)
        self.outcome.rules.append(rule)
        self.note("rule", text=rule.text())
        return rule

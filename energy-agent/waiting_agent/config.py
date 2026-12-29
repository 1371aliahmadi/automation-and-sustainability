"""All numbers and names that you may want to change live here."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"


@dataclass(frozen=True)
class Machine:
    id: str
    name: str
    low_kw: float      # a steady low level seen in the real data. That it can be used as standby is an ASSUMPTION.
    operator: str      # invented name


MACHINES = {
    "E110": Machine("E110", "heavy lathe", 0.44, "Jonas"),
    "CTX800TC": Machine("CTX800TC", "turn-mill machine", 0.28, "Miriam"),
    "Chiron800": Machine("Chiron800", "5-axis milling machine", 0.18, "Deniz"),
    "DMU125MB": Machine("DMU125MB", "large milling machine", 0.48, "Lena"),      # only used in the final test
}
PRACTICE_MACHINES = ("E110", "CTX800TC", "Chiron800")

# When does a machine count as waiting? Same definition as in the data check, but the alert comes earlier:
# after 30 flat minutes only about 20 minutes are left in a typical wait, which is too late to be useful.
FLAT_BAND = 0.05        # power stays within 5 % of its own level
FLAT_MINUTES = 15       # alert after this many flat minutes (try 10 and 30 as an experiment)
BRIDGE_MINUTES = 3      # short disturbances are ignored
ON_KW = 0.010           # above 10 W the machine is on
DAY_START, DAY_END = 6, 20

# Asking people
REPLY_TIMEOUT = 10      # minutes the agent waits for an answer
NO_REPLY_SHARE = 0.15   # share of questions that nobody answers (invented)

CARELESS_SHARE = 0.1    # share of confirmations where the worker says yes without reading (invented)
MAX_CONFIRMATIONS = 2   # per wait: after two wrong rules the agent must stop trying

MAX_RULE_DAYS = 7       # no exception may live longer than this
MAX_STEPS = 12          # tool calls per alert before the agent is stopped

# Money, for the comparison in euro
PRICE_KWH = 0.179       # euro, BDEW autumn 2026, small and medium industry
WAGE = 40.0             # euro per hour of a worker (assumed)
ANSWER_SECONDS = 10     # time a worker loses per question or confirmation (assumed)

# The one question every worker gets. It is fixed, because "yes" means the opposite if the agent asks
# "do you need the machine?". The people who wrote data/sentences.csv answered exactly this question.
QUESTION = "The machine is waiting. May I lower the power?"

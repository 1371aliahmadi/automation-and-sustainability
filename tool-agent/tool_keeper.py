"""Agent 2: use every cutting tool as long as it is safe.

  forecast  a small program says when a tool may be nearly worn
  worker    looks at the tool and answers in free text
  script    reads the plain answers
  Qwen      reads only the answers that say more
  code      decides when to look again or to change the tool. "Worn" always wins

The same plan as version 3 of the energy agent, which beat an agent that decides everything by itself.
"""
import re
from dataclasses import dataclass, field

from waiting_agent.llm import assistant_message

QUESTION = "The tool may be worn. Please look at it. Can we keep using it?"
NEXT_LOOK = 10                 # cuts until the next look after a plain "yes"
SOON = 5                       # after "yes, but": look again earlier

YES = {"yes", "yeah", "yep", "ja", "jo", "ok", "okay", "good", "fine", "gut", "passt", "sure", "klar"}
NO = {"no", "nope", "nein", "nee", "worn", "broken", "chipped", "blunt", "dull", "stumpf", "kaputt", "verschlissen", "abgenutzt",
      "ausgebrochen", "replace", "wechseln", "tauschen"}
HARMLESS = YES | set("""it its is looks look looking still the tool edge edges all very sieht aus noch schneide schneiden werkzeug
    das ist die der alles sehr we can keep using use weiter normal like new wie neu no nothing nichts problem wear visible zu sehen""".split())
CAREFUL = re.compile(r"\b(but|aber|until|bis|only|nur|later|soon|bald|maybe|vielleicht|almost|fast|nearly|little|bit|bisschen|leicht|slight\w*|"
                     r"not|nicht|dont|if|wenn|after|nach|more|mehr|then|dann|unsure|weiss|know)\b|\d")


def read(text):
    """'good', 'worn' or None. None: the answer says more than that, or the script does not understand it."""
    t = text.lower()
    for a, b in (("'", ""), ("’", ""), ("ü", "u"), ("ä", "a"), ("ö", "o"), ("ß", "ss")):
        t = t.replace(a, b)
    words = re.findall(r"\w+", t)
    if not words or CAREFUL.search(t):
        return None
    if any(w in YES for w in words) and not any(w in NO for w in words) and all(w in HARMLESS for w in words):
        return "good"
    if any(w in NO for w in words) and not re.search(r"\b(no|kein\w*|nothing|nichts) (wear|problem|verschleiss)\b", t) and words[0] not in YES:
        return "worn"
    return None


PROMPT = """A worker was asked about a cutting tool: "The tool may be worn. Please look at it. Can we keep using it?"
Read the answer (English or German, often short and with typing mistakes) and call fill_form once.

condition: good = the tool can still be used, worn = it must be changed now, unclear = the answer does not say it.
  "Good for a few more parts" is good. Any crack, chip or broken edge is worn, even if the worker wants to go on.
more_cuts: how many more parts or cuts the worker allows, as a number. Leave it empty if the worker gives no number. Never write 0."""

FORM = [{"type": "function", "function": {
    "name": "fill_form", "description": "Write down what the worker's answer means.",
    "parameters": {"type": "object", "properties": {
        "condition": {"type": "string", "enum": ["good", "worn", "unclear"]}, "more_cuts": {"type": "string"}},
        "required": ["condition", "more_cuts"]}}}]


@dataclass
class Look:
    """What came out of one look at the tool."""
    condition: str             # good, worn or unclear
    more: int                  # cuts until the next look
    used_model: bool = False
    tokens: int = 0
    log: list = field(default_factory=list)


def understand(args):
    if not isinstance(args, dict) or str(args.get("condition")).strip().lower() not in ("good", "worn", "unclear"):
        raise ValueError("condition must be good, worn or unclear")
    number = str(args.get("more_cuts") or "").strip()
    if number and not re.fullmatch(r"\d{1,3}", number):
        raise ValueError("more_cuts must be a whole number like 10, or empty")
    return args["condition"].strip().lower(), int(number) if number else None


def look(answer, model, tries=3):
    """Read one answer. The model is asked only if the script cannot read it."""
    plain = read(answer)
    if plain:
        return Look(plain, NEXT_LOOK)
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": f'The worker\'s answer: "{answer}"'}]
    result = Look("unclear", SOON, True)
    for _ in range(tries):
        reply = model.chat(messages, FORM)
        result.tokens += reply.tokens
        messages.append(assistant_message(reply))
        call = reply.calls[0] if reply.calls else None
        try:
            if call is None:
                raise ValueError("call fill_form")
            result.condition, number = understand(call.args)
        except ValueError as e:
            result.log.append(str(e))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": f"ERROR: {e}"} if call
                            else {"role": "user", "content": "Please call fill_form."})
            continue
        result.log.append(f"{call.args['condition']} / {call.args.get('more_cuts') or 'no number'}")
        if number:                                           # models write 0 for "no number", so 0 decides nothing
            result.more = min(number, NEXT_LOOK)             # never longer than after a plain yes
        break
    return result

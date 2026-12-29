"""Version 3, part 1. A small script reads yes or no. No language model.

Version 2 let the model read everything, and it often turned the direction around: "not today" became
"the machine is not needed today". The question is always "May I lower the power?", so yes and no have one
fixed meaning, and that is a job for code.

A wrong 'no' costs some energy. A wrong 'yes' can spoil a part. So the script is generous with no and strict with yes:
a yes counts as plain only if every other word is known to be harmless. Everything else goes to the model.
"""
import re

YES = {"yes", "yeah", "yep", "yup", "jup", "ja", "jo", "jep", "ok", "okay", "sure", "klar", "gerne"}
NO = {"no", "nope", "nein", "nee", "ne", "never", "niemals"}
# may stand next to a yes without changing it
HARMLESS = YES | set("""please bitte thanks thank you danke of course naturlich go ahead do it mach mal ruhig gern gerne
    pause break breaktime on im i am its it is bin in der for now lunch mittag coffee kaffee
    no material keine kein not here nicht da missing fehlt waiting warte auf dont need brauche brauch ich sie es nicht nobody niemand
    lower turn down the power runter fahren machen kann can""".split())
# a yes with one of these words is not a yes for this moment
NOT_YET = re.compile(r"\b(later|spater|soon|gleich|bald|wait|moment|sec|second|sekunde|yet|noch|when|once|wenn|sobald|if|falls|first|erst|"
                     r"finish\w*|done|fertig|after|nach|in \d+)\b")
NEEDED = re.compile(r"\b(need\w*|brauch\w*|keep|leave|anlassen|working|arbeite\w*)\b")
# "yes should be ready": the first word says yes, but the machine must stay on. That is a no, the safe reading
STAY_ON = re.compile(r"\b(ready|bereit|stay\w*|bleib\w*|keep\w*|anlassen)\b")
# the only ways in which a 'not' after a yes is harmless: "yes, no material", "yes, I don't need it"
FINE_NOT = re.compile(r"\b(no|keine?) (material|problem)\w*|\b(dont|not) need( it)?\b|\b(not|nicht) (here|da)\b|\b(nobody|niemand)\b|"
                      r"\bbrauche? (ich )?(sie |es )?nicht\b")
NOT = re.compile(r"\b(not|nicht|dont|no|nein|kein\w*|never|minute|still|kurz)\b")
NOT_NEEDED = re.compile(r"\b(dont|not|no|nobody|nicht|nichts|niemand|kein\w*)\b")
# how far an answer reaches: then yes or no is not the whole answer
LIMITS = re.compile(r"\d|\b(until|untill|till|bis|after|nach|ab|before|vor|only|nur|but|aber|except|unless|week|woche|today|heute|tomorrow|morgen|"
                    r"day|tag|every|jede\w*|always|immer|again)\b")
ACTION = re.compile(r"\b(problem|worries|go ahead|do it|mach|aus|ausmachen|lower|down|runter)\b")


def read(text):
    """Returns direction ('yes', 'no' or None if unclear) and plain (True: yes or no is the whole answer)."""
    t = text.lower()
    for a, b in (("'", ""), ("’", ""), ("ü", "u"), ("ä", "a"), ("ö", "o"), ("ß", "ss")):
        t = t.replace(a, b)
    words = re.findall(r"\w+", t)
    if not words:
        return None, False
    first, rest = words[0], " ".join(words[1:])
    if first in YES:
        if NOT_YET.search(rest) or NOT.search(FINE_NOT.sub(" ", rest)) or (NEEDED.search(rest) or STAY_ON.search(rest)) and not NOT_NEEDED.search(rest):
            stay = STAY_ON.search(rest) and not NOT_YET.search(rest) and not NOT_NEEDED.search(rest)
            return ("no" if stay else None), False
        return "yes", all(w in HARMLESS for w in words) and not LIMITS.search(t)
    if first in NO or re.match(r"(not|nicht) (now|jetzt|today|heute|until|untill|till|bis|yet|before|vor)\b", t):
        if ACTION.search(rest) or re.search(r"\b(nobody|niemand|dont need|no need)\b", rest):
            return None, False                                      # "no problem, turn it down" is a yes
        return "no", not LIMITS.search(t) and len(words) <= 6
    return None, False

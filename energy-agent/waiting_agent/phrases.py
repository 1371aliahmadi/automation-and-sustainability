"""What the simulated workers say. Invented text, German and English mixed, as in a real workshop.

'dev' phrases are for building and debugging. 'test' phrases are for the final result only:
never tune a prompt or the keyword script on them.
{t} is a clock time such as 11:30.
The sentences for the final test of version 2 come from other people, see data/sentences.csv.
"""
import csv
import re

from . import config as c

SITUATIONS = {"1": "setup", "2": "precision", "3": "until", "4": "material", "5": "break", "6": "forgotten", "7": "lunch_rule"}


def people_phrases(file="sentences.csv"):
    """Read the collected sentences. Every situation needs at least two."""
    path = c.DATA / file
    if not path.exists():
        raise ValueError(f"data/{file} is missing. Copy data/sentences_TEMPLATE.csv and fill it in.")
    found = {kind: [] for kind in SITUATIONS.values()}
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    for row in csv.DictReader(text.splitlines(), delimiter=";" if ";" in text.splitlines()[0] else ","):
        kind, sentence = SITUATIONS.get((row["situation"] or "").strip()), (row["sentence"] or "").strip()
        if not kind or not sentence:
            continue
        sentence = sentence.replace("{", "(").replace("}", ")")
        if kind == "until":
            # A person may forget the time: that is a real answer and stays. Another way to write it must be corrected in the file.
            if "11:30" not in sentence and re.search(r"\d|\b(halb|half)\b", sentence.lower()):
                raise ValueError(f"situation 3 must contain the time 11:30 written like this: {sentence}")
            sentence = sentence.replace("11:30", "{t}")
        found[kind].append(sentence)
    few = [n for n, kind in SITUATIONS.items() if len(found[kind]) < 2]
    if few:
        raise ValueError(f"data/{file}: at least 2 sentences are needed for situation {', '.join(few)}")
    return found


PHRASES = {
    "dev": {
        "setup": ["Setting up the next part, keep it on.", "Bin am Rüsten, bitte anlassen."],
        "precision": ["Precision job, keep it ready all day today.", "Heute Präzisionsteil, bitte den ganzen Tag anlassen."],
        "until": ["Measuring a part, keep it on until {t}. After that you can turn it down.",
                  "Ich messe noch, bitte bis {t} anlassen. Danach kann sie runter."],
        "material": ["Waiting for material, you can turn it down.", "Material fehlt noch, kann runter."],
        "break": ["I'm on my break, turn it down.", "Bin in der Pause, kann runter."],
        "forgotten": ["Oh, I forgot. Turn it down please.", "Vergessen, bitte runterfahren."],
        "lunch_rule": ["Lunch. You can turn it down over lunch every day this week.",
                       "Mittagspause. Diese Woche darf sie mittags immer runter."],
    },
    "test": {
        "setup": ["Hands off please, I'm changing the chuck right now.", "Finger weg, ich spanne gerade um.",
                  "Not now, the new program is being loaded and I need the axes."],
        "precision": ["The spindle has to stay warm today, tight tolerances on this order.",
                      "Heute nicht anfassen, die Toleranzen sind eng und sie muss warm bleiben.",
                      "Don't let it cool down at all today, the customer inspects these parts."],
        "until": ["Quality is checking the first part, they need the machine up to {t}, then I don't care.",
                  "Die QS braucht sie noch bis {t}, danach ist es mir egal.",
                  "Leave it alone before {t}, afterwards do what you want."],
        "material": ["The forklift still hasn't brought the blanks, no point in running it.",
                     "Rohlinge sind noch nicht da, mach ruhig aus.",
                     "Nothing to cut at the moment, go ahead."],
        "break": ["Getting a coffee, go ahead.", "Bin kurz was essen, passt schon.", "Not at the machine, do it."],
        "forgotten": ["Oops, that should have been off already.", "Ach, die sollte längst aus sein.",
                      "Thanks for the reminder, nobody needs it."],
        "lunch_rule": ["I'm eating. No need to ask me at noon again this week, just do it.",
                       "Bin essen. Mittags brauchst du mich diese Woche nicht mehr fragen, mach einfach."],
    },
}

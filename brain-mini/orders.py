# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
orders.py -- The orders Rocky obeys, read in your words by code, not by the LLM.

A small model gets orders wrong now and then ("have you seen my photo?" became
"take a photo"), and it needs a second or two. Here the answer is immediate, and
a sentence that is not clearly an order never moves him. French and English.

find(text) returns an Order (kind, value) or None: then it is conversation.
"""
import collections
import re
import unicodedata

Order = collections.namedtuple("Order", "kind value", defaults=(None,))

_NUMBERS = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9,
            "dix": 10, "onze": 11, "douze": 12, "quinze": 15, "vingt": 20, "vingt cinq": 25, "trente": 30,
            "quarante": 40, "quarante cinq": 45, "cinquante": 50, "soixante": 60,
            "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
            "forty five": 45, "fifty": 50, "sixty": 60}
_NUM = r"(\d+|" + "|".join(sorted(_NUMBERS, key=len, reverse=True)) + r")"
_UNIT = r"(heures?|hours?|minutes?|min|secondes?|seconds?|sec)"
_DELAY = re.compile(rf"\b{_NUM} {_UNIT}\b(?: et (demie?))?")
_HALF_HOUR = re.compile(r"\b(une demi heure|half an hour)\b")
_TIMER = re.compile(r"\b(rappelle moi|rappelle toi de me|previens moi|reveille moi|minuteur|chrono|alarme|remind me|"
                    r"wake me|timer|alarm)\b")
_TIMER_OFF = re.compile(r"\b(annule|laisse tomber|oublie|arrete|coupe|enleve|cancel|forget|stop)\b.*"
                        r"\b(rappels?|minuteurs?|chrono|alarmes?|timers?|reminders?|alarms?)\b")

# "Tourne à gauche", "tu peux tourner à gauche ?", "va tourner..." but not
# "j'ai tourné à gauche" nor "si tu tournes à gauche"
_ASK = (r"^(?:(?:hey|he|ok|okay|bon|alors|et|maintenant|allez|vas y|aller|s il te plait|please|now|and|then|puis|ensuite|"
        r"tu peux|peux tu|tu pourrais|pourrais tu|tu veux bien|est ce que tu peux|je veux que tu|je voudrais que tu|"
        r"il faut que tu|can you|could you|will you|would you|i want you to)\s+)*(?:te |me |nous )?")
_END = r"(?: (?:un peu|encore|maintenant|s il te plait|merci|please|a bit|a little|now|again|vite|doucement|mon ami|toi))*$"


def _order(verbs):
    return re.compile(_ASK + r"(?:" + verbs + r")" + _END)


_SIDE = r"(?:(?:un peu|encore|de nouveau|vers|a|sur|la|ta|to|the|your|a bit|toi) )*"
_LEFT = _order(rf"(?:tournes?|tourner|pivotes?|pivoter|vas?|turn|rotate|go) {_SIDE}(?:gauche|left)")
_RIGHT = _order(rf"(?:tournes?|tourner|pivotes?|pivoter|vas?|turn|rotate|go) {_SIDE}(?:droite|right)")
_HOW_FAR = (r"(?: (?:(?:d |de |de |encore |encore de )?(?:un|une|deux|trois|quelques|a|one|two|three|few|petits?|des)"
            r"(?: petits?)? ?(?:pas|metres?|steps?|peu|bit)?|tout droit|devant toi|straight ahead|en avant|en arriere))*")
_FORWARD = _order(r"(?:avances?|avancer|marches?|marcher|fais (?:un|deux|trois|quelques) pas(?: en avant)?|"
                  r"(?:step|move|walk|go) forward|walk|en avant)" + _HOW_FAR)
_BACK = _order(r"(?:recul(?=$)|recules?|reculer|fais (?:un|deux|trois|quelques) pas en arriere|(?:step|move|walk|go) back(?:wards?)?|"
               r"back up|en arriere)" + _HOW_FAR)
_AROUND = _order(r"(?:fais (?:un )?(?:demi tour|tour sur toi meme)|demi tour|retourne toi|tournes? sur toi meme|"
                 r"tourne en rond|turn around|spin(?: around)?)")
_STOP = re.compile(r"^(?:(?:non|hey|ok|no|et|maintenant) )*(?:stop|halte|arretes?(?: toi| tout| de (?:bouger|marcher|danser|"
                   r"tourner|parler))?|on arrete|ne bouges? plus|bouges? plus|freeze|halt|stop (?:it|moving|walking|dancing|"
                   r"talking|everything|there))(?: (?:stop|tout de suite|maintenant|la|now|right now|s il te plait|please|arrete))*$")
_STOP_WORD = re.compile(r"\b(stop|stoppe|halte|arrete|arretes|arrete toi)\b")
_QUIET = re.compile(r"^(?:(?:ok|bon|allez|please|s il te plait) )*(?:chut|silence|tais toi|taisez vous|be quiet|shut up|hush|"
                    r"(?:bonne nuit|good night|dors|va dormir|go to sleep|sleep)|bouge pas je reviens|attends moi(?: la)?|"
                    r"reste la|stay(?: here| there)?|wait here|deux minutes je .*|je reviens.*|i(?: wi)?ll be (?:right )?back.*)"
                    r"(?: (?:rocky|s il te plait|please|un peu|maintenant|now|je reviens.*))*$")
_DANCE = _order(r"(?:dans(?=$)|danses?|danser|dance|fais(?: nous| moi)? une danse|fais ta danse|on danse|do a dance)"
                r"(?: (?:pour (?:moi|nous)|for (?:me|us)|avec (?:moi|nous)|with (?:me|us)))?")
_HELLO = _order(r"(?:fais(?: moi| nous| lui| leur)?(?: un)? (?:coucou|signe)(?: de la (?:patte|main))?|leve(?: la| ta)? patte|"
                r"dis (?:bonjour|coucou|au revoir|salut) (?:avec|de) (?:ta|la) patte|wave(?: (?:hello|goodbye|your leg|at me|to me))?)")
_LOOK_UP = _order(r"(?:regardes?|leves?|look)(?: (?:en haut|vers le haut|la tete|le nez|up))")
_LOOK_DOWN = _order(r"(?:regardes?|baisses?|look)(?: (?:en bas|vers le bas|devant toi|droit devant|la tete|le nez|down|straight ahead))")
_STAMP = _order(r"(?:tapes? du pied|tape(?: de)? la patte|stomp(?: your foot)?)")
_SHOW_STRONG = _order(r"(?:montre(?: moi| nous)? (?:que tu es fort|tes muscles)|fais(?: moi)? peur|fais le (?:dur|mechant)|"
                      r"show me (?:your muscles|you are strong)|be scary|act tough)")
_VOICE = (("louder", r"(?:parles?|parler|dis le|speak|talk)(?: (?:un peu|beaucoup|a bit))? (?:plus fort|moins bas|louder|up)|"
                     r"(?:monte|augmente) (?:le (?:son|volume)|ta voix)|plus fort|speak up|louder|turn it up"),
          ("softer", r"(?:parles?|parler|speak|talk)(?: (?:un peu|beaucoup|a bit))? (?:moins fort|plus bas|plus doucement|softer|quieter)|"
                     r"(?:baisses?|diminue) (?:le (?:son|volume)|ta voix)|moins fort|softer|quieter|turn it down"),
          ("slower", r"(?:parles?|parler|speak|talk)(?: (?:un peu|beaucoup|a bit))? (?:moins vite|plus lentement|slower|more slowly)|"
                     r"moins vite|plus lentement|slower|slow down"),
          ("faster", r"(?:parles?|parler|speak|talk)(?: (?:un peu|beaucoup|a bit))? (?:plus vite|plus rapidement|faster)|faster"),
          ("normal", r"(?:parles?|parler|speak|talk) (?:normalement|comme avant|normally)"))
_VOICE = [(k, re.compile(_ASK + r"(?:" + p + r")(?: (?:s il te plait|please|un peu|je (?:ne )?t entends.*|i can t hear.*|"
                         r"tu parles.*|maintenant|now|merci|thanks))*$")) for k, p in _VOICE]
# What needs eyes: he says that he cannot, instead of walking blind
_EYES = re.compile(_ASK + r"(?:viens?(?: ici| la| me voir| vers moi)?|approches?(?: toi)?(?: de .*)?|rapproches? toi(?: de .*)?|"
                   r"suis moi|suivre|regardes?(?: moi| ca| ce(?:ci|la|t|tte)?| mon| ma| mes| la| autour).*|cherches?(?: moi)? .*|"
                   r"trouves? (?:moi |le |la |les |mon |ma |mes ).*|va (?:vers|voir|chercher|jusqu) .*|"
                   r"(?:prends?|prendre|fais)(?: moi| nous)?(?: en| une| la)? (?:photo|selfie).*|(?:me |nous )?prendre en photo.*|"
                   r"explores?.*|(?:va te |te )?promene(?:r)?(?: toi)?.*|balade toi.*|fais un (?:petit )?tour(?! sur).*|"
                   r"montre(?: moi)?(?: du doigt)? (?:le|la|les|ou) .*|"
                   r"come(?: here| to me| closer)?|follow me|look (?:at|around|for) .*|look around|find (?:the|my|me) .*|"
                   r"go to the .*|take (?:a|my) (?:photo|picture).*|explore.*)" + _END)
_EYES_ANYWHERE = re.compile(r"\b(cache cache|hide and seek|qu est ce que tu vois|tu vois quoi|tu me vois|que vois tu|"
                            r"what do you see|what can you see|can you see me|"
                            r"prendre (?:moi )?(?:en|une) photo|take a (?:photo|picture))\b")
_RESTART = re.compile(r"\b(?:on repart (?:de|a) zero|oublie tout ce qu on (?:a|vient de) dire?|nouvelle conversation|"
                      r"start over|new conversation)\b")


def plain(text):
    """Lower case, no accent, no punctuation: "L'as-tu vu ?" -> "l as tu vu"."""
    s = unicodedata.normalize("NFD", (text or "").lower().replace("œ", "oe"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def wants_stop(text):
    """Any "stop" in there? Enough when he is moving."""
    return bool(_STOP_WORD.search(plain(text)))


def delay(text):
    """(seconds, the words of the delay) in "dans dix minutes", or None."""
    t = plain(text)
    m = _HALF_HOUR.search(t)
    if m:
        return 1800, m.group(0)
    total, words = 0, []
    for m in _DELAY.finditer(t):
        n = int(m.group(1)) if m.group(1).isdigit() else _NUMBERS[m.group(1)]
        size = 3600 if m.group(2)[0] == "h" else 60 if m.group(2)[0] == "m" else 1
        total += n * size + (size // 2 if m.group(3) else 0)
        words.append(m.group(0))
    return (total, " ".join(words)) if 1 <= total <= 12 * 3600 else None


_TASK = re.compile(r"\b(?:de |d['’]|que |qu['’]|to |pour |that )(.+)$", re.IGNORECASE)
_TASK_DELAY = re.compile(r"\s*,?\s*\b(?:dans|in|d['’]ici)\s+(?:une?\s+demi[- ]heure|half an hour|[\w-]+(?:\s\w+)?\s+(?:heures?|hours?|minutes?|min|"
                         r"secondes?|seconds?))(?:\s+et\s+demie?)?\b", re.IGNORECASE)


def _task(text):
    """What to remind you of, in your words: "sortir le gâteau du four", or ""."""
    rest = _TASK_DELAY.sub("", text.strip(" .!?"))
    rest = re.split(r"\b(?:rappelle[- ]moi|pr[ée]viens[- ]moi|remind me|r[ée]veille[- ]moi|minuteur|timer|alarme|alarm)\b", rest,
                    flags=re.IGNORECASE)[-1]
    if re.search(r"^\s*(?:de|d['’]|for|of)\s*(?:\d|\w+)\s*(?:min|heure|hour|sec)", rest, re.IGNORECASE):
        return ""
    m = _TASK.search(" " + rest.strip())
    return m.group(1).strip(" .,") if m else ""


def find(text):
    """The order in these words, or None."""
    t = plain(text)
    if not t:
        return None
    if _STOP.match(t):
        return Order("stop")
    if _RESTART.search(t):
        return Order("restart")
    if _TIMER_OFF.search(t):
        return Order("timer_off")
    if _TIMER.search(t):
        d = delay(text)
        if d:
            return Order("timer", (d[0], _task(text)))
    for kind, pattern in (("turn_around", _AROUND), ("turn_left", _LEFT), ("turn_right", _RIGHT), ("step_forward", _FORWARD),
                          ("step_back", _BACK), ("quiet", _QUIET), ("dance", _DANCE), ("hello", _HELLO), ("look_up", _LOOK_UP),
                          ("look_down", _LOOK_DOWN), ("stamp", _STAMP), ("strong", _SHOW_STRONG)):
        if pattern.match(t):
            return Order(kind)
    for kind, pattern in _VOICE:
        if pattern.match(t):
            return Order("voice", kind)
    if _EYES.match(t) or _EYES_ANYWHERE.search(t):
        return Order("needs_eyes")
    return None

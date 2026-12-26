# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Mini brain (brain-mini/): what needs no model, microphone or robot."""
import os
import sys
import time

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("requests")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "brain"))
sys.path.append(os.path.join(ROOT, "brain-mini"))

import mind  # noqa: E402
import orders  # noqa: E402
import rocky_mini  # noqa: E402
import voice  # noqa: E402

ORDERS = [
    ("Tourne à gauche.", "turn_left"), ("Tu peux tourner un peu à droite s'il te plaît ?", "turn_right"),
    ("Va à gauche.", "turn_left"), ("Fais demi-tour.", "turn_around"), ("Avance d'un pas.", "step_forward"),
    ("Recule de deux pas.", "step_back"), ("Recul", "step_back"), ("Arrête-toi !", "stop"), ("Stop.", "stop"),
    ("Danse !", "dance"), ("Fais-moi coucou.", "hello"), ("Lève la tête.", "look_up"), ("Fais-moi peur.", "strong"),
    ("Parle plus fort, je ne t'entends pas bien.", "voice"), ("Parle moins vite s'il te plaît.", "voice"),
    ("Bouge pas, je reviens.", "quiet"), ("Attends-moi là.", "quiet"), ("Annule le rappel.", "timer_off"),
    ("Laisse tomber le rappel du gâteau, je l'ai sorti.", "timer_off"), ("Viens ici.", "needs_eyes"),
    ("Suis-moi.", "needs_eyes"), ("Tu peux me prendre en photo ?", "needs_eyes"), ("On joue à cache-cache ?", "needs_eyes"),
    ("Regarde autour de toi.", "needs_eyes"), ("Turn left please", "turn_left"), ("Walk forward", "step_forward"),
]
TALK = ["Tu as vu ma photo de vacances au mur ?", "Hier j'ai marché dix kilomètres.", "J'ai arrêté de fumer.",
        "J'ai tourné à gauche au feu.", "Tu aimes danser ?", "Le bus s'arrête devant chez moi.", "Je vais tourner la page.",
        "Marcher, c'est bon pour la santé.", "Attends, j'ai une question.", "Parle-moi de ta planète.",
        "Rappelle-toi que j'aime le chocolat.", "Dans dix minutes je mange.", "Pourquoi le ciel est bleu ?", ""]


@pytest.mark.parametrize("text, kind", ORDERS)
def test_orders(text, kind):
    assert orders.find(text).kind == kind


@pytest.mark.parametrize("text", TALK)
def test_talk_never_moves_him(text):
    assert orders.find(text) is None


@pytest.mark.parametrize("text, seconds, task", [
    ("Rappelle-moi dans dix minutes de sortir le gâteau du four.", 600, "sortir le gâteau du four"),
    ("Dans une heure et demie, rappelle-moi d'appeler Paul.", 5400, "appeler Paul"),
    ("Mets un minuteur de cinq minutes.", 300, ""),
    ("Remind me in half an hour to call mum", 1800, "call mum")])
def test_timers(text, seconds, task):
    assert orders.find(text) == ("timer", (seconds, task))


def test_sentences_are_cut_as_they_come():
    pieces = ["Bien. L'eau et l'", "air mangent le fer. On", " met de la pein", "ture !"]
    assert list(mind.sentences(pieces)) == ["Bien. L'eau et l'air mangent le fer.", "On met de la peinture !"]


def test_what_is_never_said():
    assert mind.clean("Rocky : *Bien* [move: come] (il rit) 😀 \"oui\"…") == "Bien oui."


def test_his_name_misheard():
    assert rocky_mini.split_name("Croquis, c'est quoi un volcan ?") == (True, "c'est quoi un volcan ?")
    assert rocky_mini.split_name("Je dessine un croquis.")[0] is False


def test_spoken_delays():
    assert rocky_mini.say_delay(5400, "fr") == "1 heure et 30 minutes"
    assert rocky_mini.say_delay(1, "en") == "1 second"


def test_sound_queue():
    out = voice._Output()
    out.push(np.ones(30, np.float32))
    assert out.take(20).sum() == 20 and out.busy()
    assert out.take(20).sum() == 10 and not out.busy()
    assert len(voice.resample(np.zeros(22050, np.float32), 22050)) == 24000


class FakeLink:
    halt_seq = pad_lost = 0
    autonomous = True

    def __init__(self):
        self.sent, self.standing = [], True

    def status(self):
        return {"standing": self.standing}

    def send(self, cmd, quiet=False, **fields):
        self.sent.append(cmd)

    def turn(self, *args):
        self.sent.append("turn")

    def wait_still(self):
        return True

    def halted_since(self, seq):
        return seq != self.halt_seq

    def abort(self):
        self.sent.append("abort")


class FakeVoice:
    t_first = None

    def __init__(self):
        self.said = []

    def say(self, text):
        self.said.append(text)

    def hush(self):
        self.said.append("(hush)")

    def speaking(self, tail=0.0):
        return False

    def wait(self):
        pass


class FakeMind:
    def answer(self, text, note=""):
        yield "Je réponds."

    def tidy(self):
        pass


@pytest.fixture
def rocky(tmp_path):
    import body
    import memory
    args = rocky_mini.parse_args(["--mode", "fr"])
    args.name = "Rocky"
    return rocky_mini.Rocky(args, FakeMind(), FakeVoice(), body.Body(FakeLink()), memory.RockyMemory(str(tmp_path / "m.json")))


def _answer(rocky, *texts):
    for t in texts:
        rocky.heard(t)
    rocky.quit()
    rocky.run()
    return rocky.voice.said


def test_he_waits_for_his_name(rocky):
    assert _answer(rocky, "Tourne à gauche.", "Rocky, tourne à gauche.", "Pourquoi il pleut ?") == [
        "Je tourne à gauche.", "Je réponds."]
    time.sleep(0.05)
    assert rocky.body.link.sent.count("turn") == 1


def test_no_movement_without_control(rocky):
    rocky.body.link.autonomous = False
    assert _answer(rocky, "Rocky, avance.") == [rocky_mini.LINES["fr"]["control"][0]]
    assert "turn" not in rocky.body.link.sent


def test_stop_while_he_moves_needs_no_name(rocky):
    rocky.body.do("dance")
    time.sleep(0.1)
    assert rocky.body.moving
    rocky.heard("Mais stop, ça suffit")
    assert not rocky.body.moving and "abort" in rocky.body.link.sent


def test_timer_rings(rocky):
    _answer(rocky, "Rocky, rappelle-moi dans une seconde de ranger la table.")
    time.sleep(1.3)
    assert rocky.voice.said[-1] == "Ami ! C'est l'heure. Ranger la table."

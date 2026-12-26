# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
rocky_mini.py -- Rocky's mini brain: made to run inside the robot, on a small board
(Raspberry Pi 5), without a graphics card or a network. See README.md.

    microphone -> ears.py (text while you speak)
      -> orders.py: a clear order? done at once, by code
      -> mind.py: else Gemma 4 E2B answers, sentence by sentence
      -> voice.py (Piper) -> speaker; body.py moves him

The big brain (brain/, brain-mac/) is not used, only its light modules: robot link,
name, memory, manner of speaking.

    python rocky_mini.py                       # talk to him, movements only printed
    python rocky_mini.py --robot               # on the robot (address in brain/settings.conf)
    python rocky_mini.py --text                # type instead of talking
"""
import argparse
import os
import queue
import random
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "brain"))

import brain_settings  # noqa: E402
import hexapod_link  # noqa: E402
import memory as rocky_memory  # noqa: E402
import naming  # noqa: E402
import rocky_moves as moves  # noqa: E402
import understand  # noqa: E402
import wake  # noqa: E402

import body as rocky_body  # noqa: E402
import mind as rocky_mind  # noqa: E402
import mini_models  # noqa: E402
import orders  # noqa: E402
import voice as rocky_voice  # noqa: E402

SESSION_S = 40.0     # without a word from you, he waits for his name again
ECHO_TAIL_S = 0.35   # still deaf that long after his last sound

LINES = {
    "fr": {"ready": ["Rocky réveillé. Je t'écoute."],
           "called": ["Oui ?", "Je suis là.", "Je t'écoute."],
           "turn_left": ["Je tourne à gauche."], "turn_right": ["Je tourne à droite."],
           "turn_around": ["Demi-tour !"], "step_forward": ["J'avance."], "step_back": ["Je recule."],
           "dance": ["Je danse ! Six pattes, bon rythme."], "hello": ["Coucou, ami !"], "stamp": ["Boum !"],
           "strong": ["Rocky fort. Très fort."], "look_up": ["Je regarde en haut."], "look_down": ["Je baisse le nez."],
           "stop": ["J'arrête.", "Stop. Compris."], "quiet": ["D'accord. Appelle-moi."],
           "louder": ["Comme ça, plus fort."], "softer": ["Comme ça, moins fort."], "faster": ["Je parle plus vite."],
           "slower": ["Je parle plus lentement."], "normal": ["Voix normale."],
           "needs_eyes": ["Je n'ai pas encore d'yeux. Je ne peux pas faire ça."],
           "control": ["Je ne commande pas mes pattes. Donne-moi le contrôle."],
           "lying": ["Je suis couché. Mets-moi debout."],
           "restart": ["On recommence à zéro."], "timer": ["Compris. Je te préviens dans {delay}."],
           "timer_off": ["Rappel annulé."], "no_timer": ["Aucun rappel en cours."],
           "ring": ["Ami ! C'est l'heure."], "ring_task": ["Ami ! C'est l'heure. {task}."],
           "lost": ["Ma tête a un problème. Répète."]},
    "en": {"ready": ["Rocky awake. I listen."],
           "called": ["Yes?", "I am here.", "I listen."],
           "turn_left": ["I turn left."], "turn_right": ["I turn right."], "turn_around": ["Turn around!"],
           "step_forward": ["I walk."], "step_back": ["I go back."], "dance": ["I dance! Six legs, good rhythm."],
           "hello": ["Hello, friend!"], "stamp": ["Boom!"], "strong": ["Rocky strong. Very strong."],
           "look_up": ["I look up."], "look_down": ["Nose down."], "stop": ["I stop.", "Stop. Understood."],
           "quiet": ["Good. Call me."], "louder": ["Like this, louder."], "softer": ["Like this, softer."],
           "faster": ["I speak faster."], "slower": ["I speak slower."], "normal": ["Normal voice."],
           "needs_eyes": ["I have no eyes yet. I can not do this."],
           "control": ["I do not control my legs. Give me control."], "lying": ["I am lying down. Stand me up."],
           "restart": ["We start again."], "timer": ["Understood. I tell you in {delay}."],
           "timer_off": ["Reminder cancelled."], "no_timer": ["No reminder now."],
           "ring": ["Friend! It is time."], "ring_task": ["Friend! It is time. {task}."],
           "lost": ["My head has a problem. Say again."]},
}
_UNITS = {"fr": (("heure", "heures"), ("minute", "minutes"), ("seconde", "secondes")),
          "en": (("hour", "hours"), ("minute", "minutes"), ("second", "seconds"))}


def say_delay(seconds, language):
    """"1 heure et 30 minutes", to be spoken."""
    h, rest = divmod(int(seconds), 3600)
    parts = [f"{n} {names[n > 1]}" for n, names in zip((h, *divmod(rest, 60)), _UNITS[language]) if n]
    return (" et " if language == "fr" else " and ").join(parts)


# "Rocky" as Kroko sometimes writes it, at the start of a sentence only: some are real
# words. The others are in brain/wake.py.
MISHEARD = {"croquis", "raki", "rki", "warki", "requis", "rockyle"}


def split_name(text):
    """(his name was said, the rest of the sentence)."""
    called, rest = wake.split_wake(text)
    if not called:
        first, _, end = text.strip().partition(" ")
        if orders.plain(first) in MISHEARD:
            return True, end.strip(" ,")
    return called, rest


class Rocky:
    def __init__(self, args, mind, voice, body, memory):
        self.args, self.mind, self.voice, self.body, self.memory = args, mind, voice, body, memory
        self.lang = args.speaks
        self.session = wake.Session(timeout=SESSION_S, always=args.always)
        self.todo = queue.Queue()
        self.timers = []
        self.lock = threading.Lock()
        self.turn = 0          # changes when you stop him: the reply in progress is dropped
        self.replying = False
        self.delays = []       # seconds from your sentence to his first sound
        threading.Thread(target=self._watch, daemon=True).start()

    # -- what comes in ---------------------------------------------------------

    def heard(self, text):
        """A sentence, from the microphone or the keyboard. Quick: called from the
        listening thread."""
        called, rest = split_name(text)
        if orders.wants_stop(text) and self.body.moving:   # even without his name, even half understood
            called, rest = True, "stop"
        if wake.is_filler(text) or wake.for_other_assistant(text):
            return
        if not called and not self.session.is_open():
            print(f"      (not for me: {text})")
            return
        self.session.touch()
        print(f"\n[you]   {text}")
        order = orders.find(rest)
        if order and order.kind == "stop":   # never waits behind a reply
            self.interrupt()
        self.todo.put((rest if called else text, order, called, time.time()))

    def interrupt(self):
        self.turn += 1
        self.voice.hush()
        self.body.stop()

    # -- what goes out ---------------------------------------------------------

    def line(self, key, **words):
        self.say(random.choice(LINES[self.lang][key]).format(**words))

    def say(self, text):
        text = naming.renamed(text, self.args.name)
        print(f"[{self.args.name.lower()}] {text}")
        self.body.express(text)
        self.voice.say(text)

    def run(self):
        """Answers, one sentence after the other. Runs until quit()."""
        while True:
            item = self.todo.get()
            if item is None:
                return
            text, order, called, t = item
            self.replying, self.voice.t_first = True, None
            try:
                if order:
                    self.obey(order)
                elif not orders.plain(text):
                    if called:
                        self.line("called")
                else:
                    self.answer(text)
            except Exception as e:  # noqa: BLE001 -- he says it, and goes on
                print(f"[mini] {type(e).__name__}: {e}")
                self.line("lost")
            finally:
                self.replying = False
            self.voice.wait()
            if self.voice.t_first:
                self.delays.append(self.voice.t_first - t)
                print(f"        ({self.delays[-1]:.1f} s before his first sound)")
            if not (order and order.kind == "quiet"):
                self.session.touch()
            self.mind.tidy()

    def quit(self):
        self.todo.put(None)

    def answer(self, text):
        name = naming.new_name(text)
        if name:
            self.rename(name)
        for fact in understand.store(self.memory, text):
            print(f"[memory] {fact}")
        if moves.wants_wave_check(text) and not self.body.why_not():
            self.body.do("hello")
        turn = self.turn
        for sentence in self.mind.answer(text, naming.RENAME_NOTE.format(name=name) if name else ""):
            if turn != self.turn:
                break
            self.say(sentence)

    def rename(self, name):
        brain_settings.save("ROCKY_NAME", None if name == brain_settings.DEFAULT_NAME else name)
        self.args.name = name
        wake.set_name(name)
        self.mind.prompt = naming.renamed(self.args.prompt, name)   # read at the next shortening
        print(f"[name] {name}")

    def obey(self, order):
        kind = order.kind
        if kind == "stop":
            self.line("stop")
        elif kind == "quiet":
            self.body.stop()
            self.line("quiet")
            self.session.open_until = 0.0
        elif kind == "voice":
            self.voice.change(order.value)
            self.line(order.value)
        elif kind == "timer":
            seconds, task = order.value
            with self.lock:
                self.timers.append((time.time() + seconds, task))
            self.line("timer", delay=say_delay(seconds, self.lang))
        elif kind == "timer_off":
            with self.lock:
                had, self.timers = bool(self.timers), []
            self.line("timer_off" if had else "no_timer")
        elif kind == "restart":
            self.line("restart")
            self.mind.restart()
        elif kind == "needs_eyes":
            self.line("needs_eyes")
        else:   # a movement
            why = self.body.why_not()
            if why:
                self.line(why)
            else:
                self.body.do(kind)
                self.line(kind)

    # -- in the background -------------------------------------------------------

    def _watch(self):
        """Timers, the STOP button, and the state shown by his eye."""
        halt, lost = self.body.link.halt_seq, self.body.link.pad_lost
        while True:
            time.sleep(0.05)
            link = self.body.link
            if (link.halt_seq, link.pad_lost) != (halt, lost):
                halt, lost = link.halt_seq, link.pad_lost
                self.interrupt()
            with self.lock:
                due = [x for x in self.timers if x[0] <= time.time()]
                self.timers = [x for x in self.timers if x not in due]
            for _, task in due:
                self.session.extend(SESSION_S)
                if task:
                    self.line("ring_task", task=task[0].upper() + task[1:])
                else:
                    self.line("ring")
            self.body.state = ("speaking" if self.voice.speaking() else "thinking" if self.replying
                               else "listening" if self.session.is_open() else "standby")

    def deaf(self):
        return self.voice.speaking(tail=ECHO_TAIL_S)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Rocky's mini brain, for a small board.")
    ap.add_argument("--mode", choices=["fr", "en", "mix"], default=None,
                    help="fr, en, or mix: you speak French, he answers in English (default: ROCKY_LANGUAGE of settings.conf, else fr)")
    ap.add_argument("--robot", nargs="?", const=brain_settings.ROBOT_WS, default=None, metavar="ws://...",
                    help="moves the robot (default address: ROBOT_HOST of settings.conf)")
    ap.add_argument("--voice", choices=list(mini_models.VOICES), default=None, help="his voice (default: pierre, or ryan in English)")
    ap.add_argument("--voice-out", choices=["here", "robot", "none"], default="here", help="where he speaks")
    ap.add_argument("--speed", type=float, default=None, help="speed of his voice (1.0: as recorded)")
    ap.add_argument("--pitch", type=float, default=None, help="height of his voice (1.0: as recorded, 1.2: 20 %% higher)")
    ap.add_argument("--mic", default=None, help="microphone: a number or a part of its name (--devices)")
    ap.add_argument("--speaker", default=None, help="speaker: a number or a part of its name (--devices)")
    ap.add_argument("--devices", action="store_true", help="lists microphones and speakers, and stops")
    ap.add_argument("--threads", type=int, default=rocky_mind.default_threads(), help="processor cores for thinking")
    ap.add_argument("--gpu", action="store_true", help="thinks on the graphics card too: faster than the small board will be")
    ap.add_argument("--always", action="store_true", help="answers everything, without waiting for his name")
    ap.add_argument("--text", action="store_true", help="type your sentences instead of talking")
    ap.add_argument("--wav", default=None, help="listens to this recording instead of the microphone (tests)")
    ap.add_argument("--no-memory", action="store_true", help="reads and writes no memory")
    args = ap.parse_args(argv)
    mode = brain_settings.language_mode(args.mode, None, "fr")
    args.hears, args.speaks = {"fr": ("fr", "fr"), "en": ("en", "en"), "mix": ("fr", "en")}[mode]
    args.voice = args.voice or mini_models.DEFAULT_VOICE[args.speaks]
    args.name = brain_settings.robot_name()
    for k in ("mic", "speaker"):
        v = getattr(args, k)
        setattr(args, k, int(v) if v and v.isdigit() else v)
    return args


def make_output(args):
    if args.voice_out == "none":
        return rocky_voice.Mute()
    if args.voice_out == "robot":
        return rocky_voice.RobotSpeaker((args.robot or brain_settings.ROBOT_WS).split("//")[1].split(":")[0].split("/")[0])
    return rocky_voice.Speaker(args.speaker)


def main():
    args = parse_args()
    if args.devices:
        import sounddevice
        print(sounddevice.query_devices())
        return
    if mini_models.missing(args.hears, args.voice):
        mini_models.fetch(args.hears, args.voice)

    t0 = time.time()
    wake.set_name(args.name)
    with open(os.path.join(HERE, f"prompt_{args.speaks}.txt"), encoding="utf-8") as f:
        args.prompt = f.read().strip()
    memory = rocky_memory.RockyMemory(os.path.join(HERE, "memory", "rocky_memory.json"))
    if args.no_memory:
        memory.facts, memory._save = [], lambda: None
    try:
        link = hexapod_link.HexapodLink(args.robot)
    except OSError as e:
        sys.exit(f"The robot does not answer at {args.robot} ({e}). Is it on, or the simulator started?")
    server = rocky_mind.Server(mini_models.llm_path(), args.threads, args.gpu)
    ears = None
    try:
        _, speaker_id, speed, pitch = mini_models.VOICES[args.voice]
        voice = rocky_voice.Voice(mini_models.voice_path(args.voice), make_output(args), speaker_id, args.speed or speed, args.pitch or pitch)
        voice.render("Bonjour.")   # (the first sentence is slower)
        body = rocky_body.Body(link, lambda: voice.output.level)
        mind = rocky_mind.Mind(naming.renamed(args.prompt, args.name), memory, args.speaks)
        mind.warm_up()
        rocky = Rocky(args, mind, voice, body, memory)
        if not args.text:
            import ears as rocky_ears
            recog = rocky_ears.recognizer(mini_models.ears_path(args.hears), args.name)
            detector = rocky_ears.voice_detector(mini_models.detector_path())
        link.start_heartbeat()
        print(f"[mini] ready in {time.time() - t0:.0f} s, {args.threads} cores"
              f"{' and the graphics card' if args.gpu else ''}. Say \"{args.name}\" to talk to him, Ctrl+C to stop.")
        rocky.line("ready")
        voice.wait()
        rocky.session.touch()
        worker = threading.Thread(target=rocky.run, daemon=True)
        worker.start()
        if args.text:
            for line in sys.stdin:
                if line.strip():
                    rocky.heard(line.strip())
            rocky.quit()
            worker.join()
        else:
            mic = rocky_ears.WavMicrophone(args.wav) if args.wav else rocky_ears.Microphone(args.mic)
            ears = rocky_ears.Ears(recog, detector, mic, rocky.heard, rocky.deaf)
            ears.start()
            while worker.is_alive():
                time.sleep(0.2)
                if args.wav and mic.finished and rocky.todo.empty() and not rocky.replying and not rocky.deaf():
                    rocky.quit()
        if rocky.delays:
            d = sorted(rocky.delays)
            print(f"\n[mini] {len(d)} replies, first sound after {d[len(d) // 2]:.1f} s (median), {d[-1]:.1f} s (worst)")
    except KeyboardInterrupt:
        print("\n[mini] bye")
    finally:
        link.abort()
        if ears:
            ears.stop()
        server.stop()
        link.close()


if __name__ == "__main__":
    main()

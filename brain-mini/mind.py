# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
mind.py -- What Rocky answers: Gemma 4 E2B on the processor, through llama.cpp.

On a small board, reading is slow too: about 40 to 100 words or bits of words per
second on a Raspberry Pi 5. Hence a system prompt of 450 tokens instead of 3,300, and
a conversation that only ever grows at the end, so that llama.cpp re-reads nothing.
When it gets long, the oldest half goes, and the rest is read again right away, after
his reply, not when you speak next.
"""
import os
import re
import threading
import time

import llm
import rocky_moves as moves
import rocky_speak as speak

PORT = 8082          # not the one of the big brain (8081)
CONTEXT = 2048
MAX_MESSAGES = 16    # then the oldest go, KEEP_MESSAGES stay
KEEP_MESSAGES = 6
OPTIONS = {"temperature": 0.5, "num_predict": 70, "top_p": 0.9, "top_k": 40}
EXTRA = {"think": False}
MAX_SENTENCES = 4
HERE = os.path.dirname(os.path.abspath(__file__))


def default_threads():
    """All but one core, 3 at most: what a Raspberry Pi 5 has to give, since one
    core must stay free for the legs. The Mac plays by the same rule."""
    return max(1, min(3, (os.cpu_count() or 4) - 1))


class Server(llm.LlamaServer):
    """llama-server, on the processor only unless gpu."""

    def __init__(self, model, threads, gpu=False, log=print):   # (not the parent's: other model, other settings)
        exe = llm.find_server()
        if exe is None:
            raise RuntimeError("llama.cpp is missing: run install.sh")
        self.cmd = [exe, "-m", model, "-c", str(CONTEXT), "-t", str(threads), "-np", "1", "--swa-full", "--cache-ram", "0",
                    "--host", "127.0.0.1", "--port", str(PORT), *(["-ngl", "99"] if gpu else ["-ngl", "0", "--device", "none"])]
        self.start_timeout = 120
        self.log = log
        self.log_path = os.path.join(HERE, "logs", "llama_server.log")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        open(self.log_path, "w").close()
        llm.LLAMACPP_URL = f"http://127.0.0.1:{PORT}"
        llm.configure("llamacpp")
        self._start()
        llm.SERVER = self


_SENTENCE_END = re.compile(r"(?<=[.!?])[\s\"»]+")


def sentences(pieces):
    """The stream of the LLM, cut into sentences. Very short ones ("Acier.") wait for
    the next, or the voice would be choppy."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        while True:
            cut = next((m for m in _SENTENCE_END.finditer(buffer) if m.start() >= 12), None)
            if cut is None:
                break
            yield buffer[:cut.start()].strip()
            buffer = buffer[cut.end():]
    if buffer.strip():
        yield buffer.strip()


def clean(text):
    """What must not be said out loud."""
    text = re.sub(r"\[[^\]]*\]?|\([^)]*\)?|\*+|[\U0001F000-\U0001FFFF\u2600-\u27BF#_]", "", text)
    text = re.sub(r"^\s*(?:Rocky|Ami|Friend)\s*:\s*", "", text)
    text = re.sub(r"\s*(?:\.\.\.|…)", ".", text)
    return " ".join(text.replace("«", "").replace("»", "").replace('"', "").split())


class Mind:
    """answer(text) -> sentences to say, one by one."""

    def __init__(self, prompt, memory, language="fr"):
        self.prompt, self.memory, self.language = prompt, memory, language
        self.history = []
        self.lock = threading.Lock()
        self.system = self._system()

    def _system(self):
        facts = [f["fact"] for f in self.memory.facts[-15:]]
        if not facts:
            return self.prompt
        head = "Ce que tu sais déjà (l'ami, c'est la personne qui te parle) :" if self.language == "fr" else "What you already know:"
        return self.prompt + "\n" + head + "\n" + "\n".join(f"- {f}" for f in facts)

    def _messages(self):
        return [{"role": "system", "content": self.system}, *self.history]

    def warm_up(self):
        """Makes llama.cpp read the prompt and the conversation, before you speak."""
        with self.lock:
            llm.chat("", [*self._messages(), {"role": "user", "content": "."}], {**OPTIONS, "num_predict": 1}, EXTRA)

    def answer(self, text, note=""):
        """note: what he must know for this reply only (the time...)."""
        with self.lock:
            now = f" ({moves.now_words()})" if moves.wants_time(text) else ""
            self.history.append({"role": "user", "content": text + now + note})
            said, whole = [], []
            try:
                stream = llm.stream_chat("", self._messages(), OPTIONS, EXTRA)
                for s in sentences(self._keep(stream, whole)):
                    s = self.style(clean(s))
                    if s and s not in said:
                        said.append(s)
                        yield s
                    if len(said) >= MAX_SENTENCES:
                        break
                stream.close()
            finally:
                # word for word what the LLM wrote: llama.cpp finds it again in its cache
                self.history.append({"role": "assistant", "content": "".join(whole).strip() or "."})

    def style(self, sentence):
        """French stays plain and correct, for a young audience; English gets Rocky's
        manner of speaking."""
        return speak.rocky_line(sentence) if self.language == "en" else speak.limit_repeats(sentence)

    @staticmethod
    def _keep(stream, whole):
        for piece in stream:
            whole.append(piece)
            yield piece

    def tidy(self):
        """After a reply: a conversation too long is shortened now. True if it was."""
        if len(self.history) <= MAX_MESSAGES:
            return False
        with self.lock:
            self.history = self.history[-KEEP_MESSAGES:]
            self.system = self._system()   # what he learned meanwhile stays, as a memory
        t = time.time()
        self.warm_up()
        print(f"[mind] conversation shortened, read again in {time.time() - t:.1f} s")
        return True

    def restart(self):
        with self.lock:
            self.history = []
            self.system = self._system()
        self.warm_up()

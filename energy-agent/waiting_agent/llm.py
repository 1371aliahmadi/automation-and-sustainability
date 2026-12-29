"""Step 7a. Talk to a language model.

Normal case: Ollama on this computer. It is found automatically, together with your Qwen model.
Other service: set these environment variables, any OpenAI-compatible address works.
  LLM_BASE_URL  address of the service. If it is not set, Ollama is used
  LLM_MODEL     name of the model (also works for Ollama, for example qwen3:8b)
  LLM_API_KEY   only for paid services. Never write it into a file of this project.
"""
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from . import config as c


@dataclass
class Call:
    id: str
    name: str
    args: dict | None      # None: the model wrote broken JSON


@dataclass
class Answer:
    text: str
    calls: list[Call] = field(default_factory=list)
    tokens: int = 0


class ModelProblem(Exception):
    """The model cannot be used. The text says what to do."""


class Refused400(ModelProblem):
    """Ollama did not accept this one conversation. Sending the same again would not help."""


class OllamaModel:
    """Uses Ollama's own address, because there we can set the memory size and switch thinking off."""

    def __init__(self, model=None, url="http://localhost:11434", think=False):
        self.url, self.think = url, think
        self.model = model or os.environ.get("LLM_MODEL") or self._pick()
        try:
            can = self._post("/api/show", {"model": self.model}).get("capabilities", [])
        except urllib.error.HTTPError:
            raise ModelProblem(f"Ollama does not have a model called {self.model}. See: ollama list") from None
        if "tools" not in can:
            raise ModelProblem(f"{self.model} cannot call tools. Get one that can: ollama pull qwen3:8b")
        self.can_think = "thinking" in can
        self.refusals = 0

    def _post(self, path, body, timeout=900):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.url + path, data, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as r:
            return json.load(r)

    def _pick(self):
        """The largest local Qwen of at most 10 GB that can call tools. General models before coder models."""
        try:
            models = self._post("/api/tags", None, 10)["models"]
        except (urllib.error.URLError, OSError):
            raise ModelProblem("Ollama does not answer. Start the Ollama app and try again.") from None
        qwen = [m for m in models if "qwen" in m["name"].lower() and "cloud" not in m["name"] and m["size"] <= 10e9]
        for m in sorted(qwen, key=lambda m: ("coder" in m["name"], -m["size"])):
            if "tools" in self._post("/api/show", {"model": m["name"]}).get("capabilities", []):
                return m["name"]
        names = ", ".join(m["name"] for m in models) or "none"
        raise ModelProblem(f"No local Qwen that can call tools. Found: {names}. Get one: ollama pull qwen3:8b")

    @staticmethod
    def _translate(messages):
        """Ollama wants arguments as an object, and the tool's name instead of the call id."""
        out, names = [], {}
        for m in messages:
            m = dict(m)
            if m.get("tool_calls"):
                names.update({t["id"]: t["function"]["name"] for t in m["tool_calls"]})
                m["tool_calls"] = [{"type": "function", "function": {
                    "name": t["function"]["name"], "arguments": json.loads(t["function"]["arguments"])}}
                    for t in m["tool_calls"]]
            if m["role"] == "tool":
                m["tool_name"] = names.get(m.pop("tool_call_id"), "")
            out.append(m)
        return out

    def chat(self, messages, tools):
        body = {"model": self.model, "messages": self._translate(messages), "tools": tools, "stream": False,
                "keep_alive": "30m", "options": {"temperature": 0, "seed": 1, "num_ctx": 8192}}
        if self.can_think:
            body["think"] = self.think
        for attempt in range(4):
            try:
                r = self._post("/api/chat", body)
                break
            except (urllib.error.URLError, OSError) as e:       # also covers HTTP errors and timeouts
                if getattr(e, "code", None) == 400:
                    self._refused(e, body)
                if attempt == 3:
                    raise ModelProblem(f"Ollama stopped answering: {e}") from None
                time.sleep(5 * (attempt + 1))
        m, calls = r["message"], []
        for i, t in enumerate(m.get("tool_calls") or []):
            args = t["function"].get("arguments")
            calls.append(Call(f"call{len(messages)}_{i}", t["function"]["name"], args if isinstance(args, dict) else None))
        return Answer(m.get("content") or "", calls, r.get("prompt_eval_count", 0) + r.get("eval_count", 0))


    def _refused(self, error, body):
        """Keep Ollama's explanation and the conversation, so that the cause can be found afterwards."""
        why = error.read().decode("utf-8", "replace")[:500]
        with open(c.RESULTS / "ollama_refused.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"why": why, "messages": body["messages"]}, ensure_ascii=False) + "\n")
        self.refusals += 1
        if self.refusals > 5:
            raise ModelProblem(f"Ollama refused more than 5 conversations. Its last reason: {why}") from None
        raise Refused400(f"Ollama refused a conversation. Its reason: {why}") from None


def get_model():
    return ChatModel() if os.environ.get("LLM_BASE_URL") else OllamaModel()


class ChatModel:
    """Any other service with an OpenAI-compatible address."""

    def __init__(self, model=None):
        from openai import OpenAI
        self.model = model or os.environ["LLM_MODEL"]
        self.client = OpenAI(base_url=os.environ["LLM_BASE_URL"],
                             api_key=os.environ.get("LLM_API_KEY", "not-needed"), max_retries=3, timeout=300)

    def chat(self, messages, tools):
        r = self.client.chat.completions.create(model=self.model, messages=messages, tools=tools)
        m = r.choices[0].message
        calls = []
        for t in m.tool_calls or []:
            try:
                args = json.loads(t.function.arguments or "{}")
            except json.JSONDecodeError:
                args = None
            calls.append(Call(t.id, t.function.name, args))
        return Answer(m.content or "", calls, r.usage.total_tokens if r.usage else 0)


class ScriptedModel:
    """A fake model for tests. It plays back a fixed list of tool calls, so tests are free and always the same."""

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def chat(self, messages, tools):
        self.seen.append([dict(m) for m in messages])
        if not self.turns:
            return Answer("", [Call("end", "done", {"reason": "script finished"})])
        turn = self.turns.pop(0)
        if isinstance(turn, str):
            return Answer(turn)
        return Answer("", [Call(f"c{len(self.turns)}", name, args) for name, args in ([turn] if isinstance(turn, tuple) else turn)])


def assistant_message(answer):
    """Turn an Answer back into the message format, so the model sees its own earlier calls."""
    m = {"role": "assistant", "content": answer.text}
    if answer.calls:
        m["tool_calls"] = [{"id": k.id, "type": "function",
                            "function": {"name": k.name, "arguments": json.dumps(k.args or {})}} for k in answer.calls]
    return m

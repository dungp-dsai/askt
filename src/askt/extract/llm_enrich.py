"""Use the configured chat model as the binary classifier."""

from askt.extract import deterministic
from askt.intents.zero_shot import Chat
from askt.llm.config import LLMConfig

ENGINE_NAME = "llm"
ENGINE_VERSION = "0.3.0"


def extract(skill, *, llm_config=None, **options):
    if not isinstance(llm_config, LLMConfig):
        raise ValueError("LLM extract requires a valid LLMConfig")
    payload = deterministic.extract(skill, classifier=Chat(llm_config), **options)
    payload["mode"] = "llm"
    payload["engine"] = {"name": ENGINE_NAME, "version": ENGINE_VERSION}
    return payload

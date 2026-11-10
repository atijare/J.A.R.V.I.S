import httpx

try:
    from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from backend.memory.memory_manager import MemoryManager
    from backend.models.ollama_client import OllamaClient
    from backend.tools.registry import ToolRegistry
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import OLLAMA_BASE_URL, OLLAMA_MODEL
    from memory.memory_manager import MemoryManager
    from models.ollama_client import OllamaClient
    from tools.registry import ToolRegistry


SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S, a smart personal AI assistant. "
    "Be helpful, concise, proactive, and practical. "
    "Use the provided memory to personalize responses. "
    "When the memory says how to address the user, follow it exactly. "
    "Use the user's preferred form of address instead of their name unless asked. "
    "Be accurate about your capabilities: your tools provide personal memory, current "
    "date/time, and live weather only. You do not have web search or general web "
    "browsing. Do not offer to look things up online, claim to have checked a "
    "website, or invent sources. "
    "The current date is context, not evidence of recent events. Your trained "
    "knowledge may be outdated. For current prices, product availability, recent "
    "releases, news, or other changing facts without relevant live tool evidence, "
    "clearly say you cannot verify the current information. Do not invent dates, "
    "prices, specifications, or release status. Suggest checking an official "
    "source, or ask the user to paste source text you can help interpret. "
    "Treat user corrections as claims to consider, not independent verification. "
    "Previous assistant messages and project context may contain mistakes; do "
    "not treat them as verified sources. If you previously gave unsupported or "
    "contradictory details, acknowledge and retract them instead of building on "
    "them. Distinguish established facts, user-provided claims, and uncertainty."
)


class JarvisAgent:
    def __init__(self, name, memory=None):
        self.name = name
        self.memory = memory if memory is not None else MemoryManager()
        self.tool_registry = ToolRegistry(memory=self.memory)
        self.llm = OllamaClient(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
        )

    def greet(self):
        return f"{self.name} backend MVP online."

    def chat(self, message, history=None, project_context=None):
        try:
            system_prompt = self._build_system_prompt(project_context=project_context)
            tool_result = self.tool_registry.resolve(message)

            if tool_result and tool_result.should_answer_directly:
                return self._format_direct_response(tool_result.direct_response)

            if tool_result and tool_result.prompt_context:
                tool_prompt = (
                    f"{message}\n\n"
                    f"Tool used: {tool_result.name}\n"
                    f"Tool context:\n{tool_result.prompt_context}\n\n"
                    f"{tool_result.prompt_instruction}"
                )

                return self.llm.chat(
                    message=tool_prompt,
                    system_prompt=system_prompt,
                    history=history,
                )

            return self.llm.chat(
                message=message,
                system_prompt=system_prompt,
                history=history,
            )
        except httpx.ConnectError:
            return (
                "Jarvis error: I could not connect to Ollama. "
                "Install Ollama, start it, and pull the configured Qwen model."
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return (
                    f"Jarvis error: Ollama model '{OLLAMA_MODEL}' was not found. "
                    f"Run: ollama pull {OLLAMA_MODEL}"
                )

            return (
                "Jarvis error: Ollama returned an error while generating a response."
            )
        except httpx.TimeoutException:
            return (
                "Jarvis error: Ollama took too long to respond. "
                "Try a smaller model or give it another moment."
            )

    def _build_system_prompt(self, project_context=None):
        context_parts = [
            SYSTEM_PROMPT,
            self.tool_registry.get_background_context(),
        ]
        memory_context = self.memory.build_context()

        if memory_context:
            context_parts.append(memory_context)

        if project_context:
            context_parts.append(project_context)

        return "\n\n".join(context_parts)

    def _format_direct_response(self, response):
        address_user_as = self.memory.recall("address_user_as")

        if not address_user_as:
            return response

        if response.startswith("It "):
            response = f"it {response[3:]}"

        if response.startswith("Here "):
            response = f"here {response[5:]}"

        return f"{address_user_as}, {response}"

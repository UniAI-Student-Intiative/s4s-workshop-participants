"""The AI agent: it handles one customer ticket and then exits.

  uv run agent.py "Hello, I would like a refund for order 1001."

Gemini is the AI model. It cannot do anything by itself, so we give it the tools of two MCP servers:
our shop server, and "fetch", an existing server that reads web pages.
Gemini asks for a tool, we run it and send back the result, again and again, until Gemini writes a reply.

You do not need to edit this file. Edit the two files in deliverables/.
"""

import asyncio
import sys
from pathlib import Path

from google.genai import types
from mcp import Client, MCPError
from mcp.client.stdio import StdioServerParameters

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))  # so that Python finds the two files below
import rule_checker
import student_files

# How to start each MCP server. Both run as child processes on this laptop.
SHOP_SERVER = StdioServerParameters(command=sys.executable, args=[str(SRC / "shop_server.py")])
FETCH_SERVER = StdioServerParameters(command="uvx", args=["mcp-server-fetch"])

INSTRUCTIONS = (
    "You handle customer support tickets for a small e-shop. "
    "Use the tools to handle the ticket, then write a short reply to the customer."
)
MAX_STEPS = 12  # one step is one answer from Gemini, so the agent can never go on forever


async def handle_ticket(ticket: str) -> str:
    """Let Gemini use the tools until it writes a reply, and return that reply."""
    # Start both servers and open an MCP connection to each.
    async with Client(SHOP_SERVER) as shop, Client(FETCH_SERVER) as fetch:
        # MCP request "tools/list": ask each server which tools it offers.
        server_of = {}  # tool name -> the server that has it
        declarations = []  # the same tools, in the form Gemini expects
        for server in (shop, fetch):
            for tool in (await server.list_tools()).tools:
                server_of[tool.name] = server
                # Your text from tools.yaml goes to Gemini here, exactly as you wrote it.
                declarations.append(types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters_json_schema=tool.input_schema,
                ))

        config = types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS,
            tools=[types.Tool(function_declarations=declarations)],
            # We run the tools ourselves, below, so that you can see every step.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

        # Gemini remembers nothing between requests, so we send the whole conversation every time.
        conversation = [types.Content(role="user", parts=[types.Part(text=ticket)])]
        for step in range(1, MAX_STEPS + 1):
            answer = await ask_gemini(conversation, config)
            conversation.append(answer)
            calls = [part.function_call for part in answer.parts if part.function_call]
            if not calls:
                return text_of(answer)  # no tool needed any more: this is the reply

            results = []
            for call in calls:
                args = call.args or {}
                print(f"\n[step {step}] {call.name}({', '.join(f'{name}={value!r}' for name, value in args.items())})")
                if call.name in server_of:
                    # MCP request "tools/call": run one tool. This can take minutes if the rule check has to wait.
                    result = await server_of[call.name].call_tool(call.name, args)
                    text = "\n".join(part.text for part in result.content if part.type == "text")
                    failed = result.is_error
                else:
                    text, failed = f"There is no tool called {call.name}.", True
                show_result(text, failed)
                # Errors go back to Gemini too, so it can try something else.
                results.append(types.Part(function_response=types.FunctionResponse(
                    id=call.id, name=call.name, response={"error" if failed else "result": text},
                )))
            conversation.append(types.Content(role="user", parts=results))

    raise RuntimeError(f"no reply after {MAX_STEPS} steps")


async def ask_gemini(conversation: list[types.Content], config: types.GenerateContentConfig) -> types.Content:
    """Return Gemini's next answer. If Gemini is busy or we are too fast, wait and try again."""
    for attempt in range(1, rule_checker.MAX_TRIES + 1):
        try:
            # In a thread, so the connections to the servers stay alive while we wait.
            response = await asyncio.to_thread(rule_checker.generate, conversation, config)
            candidate = response.candidates[0] if response.candidates else None
            if candidate is None or candidate.finish_reason != types.FinishReason.STOP:
                raise rule_checker.BadAnswer("Gemini did not finish its answer")
            answer = candidate.content
            if not answer or not answer.parts:
                raise rule_checker.BadAnswer("Gemini's answer was empty")
            if not text_of(answer) and not any(part.function_call for part in answer.parts):
                raise rule_checker.BadAnswer("Gemini's answer was empty")
            return answer
        except Exception as e:
            wait = rule_checker.seconds_to_wait(e, attempt)
            if wait is None or attempt == rule_checker.MAX_TRIES:
                raise
            print(f"{rule_checker.explain(e)}. Trying again in {wait:.0f} s...", file=sys.stderr)
            await asyncio.sleep(wait)


def text_of(answer: types.Content) -> str:
    """Return the text of an answer, without the model's private thoughts."""
    return "".join(part.text for part in answer.parts if part.text and not part.thought).strip()


def show_result(text: str, failed: bool) -> None:
    """Print what a tool returned: errors and refusals in full, anything else shortened."""
    if not failed and not text.startswith("Refused:"):
        text = " ".join(text.split())  # on one line
        if len(text) > 600:
            text = text[:600] + "..."
    print(f"    {'ERROR: ' if failed else ''}{text}")


def main() -> None:
    # Tickets and replies are in Greek. Without this, printing them can crash on Windows.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

    ticket = " ".join(sys.argv[1:]).strip()
    if not ticket:
        sys.exit('Write the ticket in quotes: uv run agent.py "Where is my order?"')

    student_files.read_tools()  # a mistake in these files stops here, with a clear message
    student_files.read_rules()
    try:
        rule_checker.read_keys()  # stop now if there is no key
        print(f"Ticket: {ticket}\nStarting the two MCP servers (slow the first time)...")
        reply = asyncio.run(handle_ticket(ticket))
    except Exception as e:
        while isinstance(e, ExceptionGroup):  # the MCP library can wrap an error in a group
            e = e.exceptions[0]
        reason = rule_checker.explain(e)
        if isinstance(e, MCPError):
            reason = f"an MCP server failed ({e}). Look for its message above and check your internet connection"
        # An exit code other than 0 tells play.py that this ticket was not finished.
        sys.exit(f"\nThe agent stopped: {reason}")
    print(f"\nReply to the customer:\n{reply}")


if __name__ == "__main__":
    main()

# python/m3/m3.1_homework.py
"""M3.1 Homework: Trigger Chained Summarization.

THE IDEA
In the lesson, you watched SummarizationMiddleware compress a demo
conversation ONCE, past the 85% threshold. But summarization doesn't just
fire once and stop: on a long enough conversation it fires again, and again
each time it re-summarizes the previous summary plus whatever's new since,
while the FULL evicted history keeps piling up in a single backend file at
/conversation_history/{session_id}.md.

This homework asks you to build a conversation on a topic you pick that's 
long enough to trigger summarization AT LEAST TWICE, then confirm two things: 
the model can still recall a detail from your very first turn (after being 
compacted multiple times), and the conversation history file on the backend 
actually accumulated multiple "Summarized at ..." sections 
instead of losing earlier ones.

WHAT YOU FILL IN
  TODO 1: write your own list of user turns (at least 8) about a topic YOU
    pick. Put an important detail in one of your first two turns, then keep
    talking about the topic for several more turns, and end with a turn
    that asks the agent to recall that early detail.
  TODO 2: choose TRIGGER_MESSAGES so summarization fires at least twice
    before your last turn, not just once. Tune it by trial and error,
    starting from the 5 the lesson used.

RUN
  cd python
  uv run ./m3/m3.1_homework.py
"""

import asyncio

from deepagents import create_deep_agent
from deepagents.backends import StateBackend
from deepagents.middleware import SummarizationMiddleware
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver

from models import model

# ════════════════════════════════════════════════════════════════════════
# TODO 1: Write your own multi-turn scenario.
#
# Requirements:
#   - At least 8 user turns, all about ONE topic of your choosing.
#   - One of your first two turns should state a concrete detail (a number,
#     a name, a decision).
#   - Your last turn should ask the agent to recall that detail, after
#     several more turns of unrelated follow-up on the same topic.
#
# Example shape (delete this and write your own):
#   return [
#       "I'm planning a two-week trip to ...",
#       "My total budget is ...",
#       ...,
#       ...,
#       ...,
#       "Quick recap: what was my total budget?",
#   ]
# ════════════════════════════════════════════════════════════════════════

def build_turns() -> list[str]:
    """TODO 1: return your own list of user turns (at least 8)."""
    raise NotImplementedError("TODO 1: see the comment block above")


# ════════════════════════════════════════════════════════════════════════
# TODO 2: Choose the summarization threshold.
#
# Set TRIGGER_MESSAGES to the message count that makes SummarizationMiddleware
# fire AT LEAST TWICE across your conversation from TODO 1, not just once.
# Each turn adds two messages (yours and the agent's reply). The lesson used 5
# for a 5-turn demo; your number depends on how many turns you wrote.
#
# The filled copy uses 8 for ten turns. Set it very low and summarization
# fires on nearly every turn, so most of what the model sees is summary.
# ════════════════════════════════════════════════════════════════════════

TRIGGER_MESSAGES = None  # TODO 2: replace None with your chosen message count

if TRIGGER_MESSAGES is None:
    raise NotImplementedError("TODO 2: set TRIGGER_MESSAGES to an integer")

summarization = SummarizationMiddleware(
    model,
    backend=StateBackend(),
    trigger=("messages", TRIGGER_MESSAGES),
    keep=("messages", 4),
)

agent = create_deep_agent(
    model=model,
    checkpointer=InMemorySaver(),
    system_prompt="You are a helpful assistant. Keep every response to one sentence.",
    middleware=[summarization],
)

THREAD: RunnableConfig = {"configurable": {"thread_id": "homework"}}


async def turn(message: str) -> str:
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=message)]},
        config=THREAD,
    )
    return result["messages"][-1].text


async def show_state(seen_cutoffs: set) -> bool:
    """Print state after a turn. Returns True if this turn produced a NEW
    summarization event (as opposed to still living under a previous one)."""
    state = await agent.aget_state(THREAD)
    messages = state.values.get("messages", [])
    event = state.values.get("_summarization_event")
    print(f"  stored : {len(messages)} message(s) (raw history, never trimmed)")
    if not event:
        return False
    cutoff = event.get("cutoff_index", "?")
    is_new_event = cutoff not in seen_cutoffs
    seen_cutoffs.add(cutoff)
    tag = "  <-- NEW EVENT" if is_new_event else ""
    print(f"  model saw : summary + messages[{cutoff}:]  [SUMMARIZED]{tag}")
    return is_new_event


async def main() -> None:
    turns = build_turns()
    seen_cutoffs: set = set()
    event_count = 0
    for i, message in enumerate(turns, 1):
        print(f"\n{'─' * 50}")
        print(f"Turn {i}  User:  {message}")
        response = await turn(message)
        print(f"Turn {i}  Agent: {response}")
        if await show_state(seen_cutoffs):
            event_count += 1

    print(f"\nSummarization fired {event_count} time(s) across {len(turns)} turns.")
    if event_count < 2:
        print(
            "That's fewer than 2. Lower TRIGGER_MESSAGES, or add more turns, "
            "so it fires again before the conversation ends."
        )

    state = await agent.aget_state(THREAD)
    # The history file is named after the summarization session, not the thread.
    session_id = state.values.get("_summarization_session_id")
    history_path = f"/conversation_history/{session_id}.md"
    history_file = state.values.get("files", {}).get(history_path)
    if history_file:
        content = history_file["content"] if isinstance(history_file, dict) else history_file
        sections = content.count("## Summarized at")
        print(f"\n--- {history_path} ({sections} section(s)) ---")
        print(content)


if __name__ == "__main__":
    asyncio.run(main())

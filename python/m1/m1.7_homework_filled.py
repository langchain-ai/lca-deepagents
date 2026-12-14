# python/m1/m1.7_homework_filled.py
"""Reference copy of m1.7_homework.py with TODOs 1 and 2 filled in so you
can run it end to end and see what "done" looks like. This is just one
possible answer, so yours might be different. Explore!"""

import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

from deepagents import create_deep_agent
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver

from models import model

agent = create_deep_agent(
    model=model,
    checkpointer=InMemorySaver(),
)

# TODO 1 filled in
thread_a: RunnableConfig = {"configurable": {"thread_id": "m1-7-homework-thread-a"}}
thread_b: RunnableConfig = {"configurable": {"thread_id": "m1-7-homework-thread-b"}}

FACT_QUESTION = "What's my iguana's name and what does he eat?"


# TODO 2 filled in
def run_scenario():
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Remember that my pet iguana is named Steve and only eats dandelion greens."}]},
        config=thread_a,
    )
    print("Thread A, turn 1:")
    print(result["messages"][-1].text)

    result = agent.invoke(
        {"messages": [{"role": "user", "content": FACT_QUESTION}]},
        config=thread_a,
    )
    print("\nThread A, turn 2 (same thread, should remember Steve):")
    print(result["messages"][-1].text)

    result = agent.invoke(
        {"messages": [{"role": "user", "content": FACT_QUESTION}]},
        config=thread_b,
    )
    print("\nThread B, turn 1 (different thread, should NOT know):")
    print(result["messages"][-1].text)

    # A brand-new agent with its own fresh InMemorySaver has no history to
    # load, even reused on thread_a's exact thread_id.
    fresh_agent = create_deep_agent(model=model, checkpointer=InMemorySaver())
    result = fresh_agent.invoke(
        {"messages": [{"role": "user", "content": FACT_QUESTION}]},
        config=thread_a,
    )
    print("\nFresh agent, thread_a's thread_id (should NOT know):")
    print(result["messages"][-1].text)
    print(
        "Same thread_id, but a different InMemorySaver instance has no record "
        "of it: persistence is scoped to the checkpointer, not the thread_id "
        "string alone."
    )


run_scenario()

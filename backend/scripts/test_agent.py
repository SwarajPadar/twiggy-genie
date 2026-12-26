
import asyncio
from app.agent.agent import run_agent


async def main():
    print("TWIGGY GENIE AI AGENT")
    print("---------------------")

    question = "Find open vegetarian restaurants in Pune."

    print("Customer:", question)
    print("\nAssistant:")

    answer = await run_agent(question)

    print(answer)


if __name__ == "__main__":
    asyncio.run(main())

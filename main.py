import asyncio
import aiohttp


async def fetch_todo(session, todo_id):
  url = f"https://jsonplaceholder.typicode.com/todos/{todo_id}"
  async with session.get(url) as response:
    data = await response.json()
    return data["title"]


async def main():
  async with aiohttp.ClientSession() as session:
    tasks = [
        fetch_todo(session, 1),
        fetch_todo(session, 2),
        fetch_todo(session, 3),
    ]
    results = await asyncio.gather(*tasks)
    print(results)


asyncio.run(main())
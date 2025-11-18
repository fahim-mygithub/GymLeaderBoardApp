import os
import asyncio
from dotenv import load_dotenv
import agentql
from playwright.async_api import async_playwright

# Load environment variables from .env file
load_dotenv()

# Set the AgentQL API key from the environment
os.environ["AGENTQL_API_KEY"] = os.getenv("AGENTQL_API_KEY")

async def main():
    async with async_playwright() as playwright, await playwright.chromium.launch() as browser:
        context = await browser.new_context()
        page = await agentql.wrap_async(await context.new_page())
        await page.goto("https://books.toscrape.com/")
        QUERY = """
        {
            page_title
        }
        """
        result = await page.query_data(QUERY)
        print("Page title:", result.get("page_title"))

if __name__ == "__main__":
    asyncio.run(main()) 
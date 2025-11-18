import json
import logging
import os
import asyncio

import agentql
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

async def scrape_product_data():
    """Scrape product data from a demo e-commerce site using AgentQL."""
    async with async_playwright() as playwright, await playwright.chromium.launch() as browser:
        log.info("Browser launched")
        
        # Create a new browser context
        context = await browser.new_context()
        
        # Create a new page and wrap it with AgentQL
        page = await agentql.wrap_async(await context.new_page())
        
        # Navigate to the target website
        await page.goto("https://books.toscrape.com/")
        log.info("Navigated to target website")

        # Define the query to extract product information
        QUERY = """
        {
            books[] {
                name
                price
                rating
            }
        }
        """

        books = []
        
        # Collect data from multiple pages
        pages_to_scrape = 3
        pages_scraped = 0
        
        while pages_scraped < pages_to_scrape:
            # Wait for the page to be fully loaded
            await page.wait_for_page_ready_state()
            
            # Extract data using AgentQL query
            log.info(f"Extracting data from page {pages_scraped + 1}")
            response = await page.query_data(QUERY)
            
            # Add the extracted books to our collection
            books.extend(response["books"])
            
            # Get pagination info
            pagination_info = await page.get_pagination_info()
            
            # Move to the next page if available and we haven't reached our limit
            if pagination_info.has_next_page and pages_scraped < pages_to_scrape - 1:
                await pagination_info.navigate_to_next_page()
                pages_scraped += 1
            else:
                break
        
        # Save the data to a JSON file
        output_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, "books.json")
        with open(output_file, "w") as f:
            json.dump(books, f, indent=4)
        
        log.info(f"Scraped {len(books)} books from {pages_scraped + 1} pages")
        log.info(f"Data saved to {output_file}")
        
        return books

async def main():
    """Main entry point for the scraper."""
    try:
        books = await scrape_product_data()
        log.info(f"Successfully scraped {len(books)} books")
    except Exception as e:
        log.error(f"Error during scraping: {e}")

if __name__ == "__main__":
    asyncio.run(main()) 
import json
import logging
import os
import asyncio

import agentql
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

async def search_and_scrape(search_term="python"):
    """Search for products on a demo e-commerce site and scrape the results."""
    async with async_playwright() as playwright, await playwright.chromium.launch() as browser:
        log.info("Browser launched")
        
        # Create a new browser context
        context = await browser.new_context()
        
        # Create a new page and wrap it with AgentQL
        page = await agentql.wrap_async(await context.new_page())
        
        # Navigate to the target website
        await page.goto("https://books.toscrape.com/")
        log.info("Navigated to target website")

        # Define the query to locate the search box
        SEARCH_QUERY = """
        {
            search_form {
                search_input
                search_button
            }
        }
        """

        # Try to find search elements (this site doesn't have a search form, but showing for example)
        try:
            search_elements = await page.query_elements(SEARCH_QUERY)
            
            # Fill the search input and click the search button
            await search_elements.search_form.search_input.fill(search_term)
            await search_elements.search_form.search_button.click()
            
            log.info(f"Searched for '{search_term}'")
            await page.wait_for_page_ready_state()
            
        except Exception as e:
            # The demo site doesn't have a search form, so we'll navigate to a category instead
            log.warning(f"Search form not found: {e}")
            log.info("Navigating to a category page instead")
            
            # Navigate to a category that might have our search term
            await page.goto("https://books.toscrape.com/catalogue/category/books/science_22/index.html")
            await page.wait_for_page_ready_state()
        
        # Define the query to extract product information
        PRODUCTS_QUERY = """
        {
            books[] {
                name
                price
                availability
                rating
            }
        }
        """
        
        # Extract data using AgentQL query
        log.info("Extracting product data")
        response = await page.query_data(PRODUCTS_QUERY)
        
        # Filter results that match our search term (case-insensitive)
        books = response["books"]
        filtered_books = [
            book for book in books 
            if search_term.lower() in book.get("name", "").lower()
        ]
        
        log.info(f"Found {len(filtered_books)} books matching '{search_term}'")
        
        # Save the data to a JSON file
        output_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"search_results_{search_term}.json")
        with open(output_file, "w") as f:
            json.dump(filtered_books, f, indent=4)
        
        log.info(f"Data saved to {output_file}")
        
        return filtered_books

async def main():
    """Main entry point for the search scraper."""
    try:
        search_term = "science"  # Change this to search for different products
        results = await search_and_scrape(search_term)
        log.info(f"Successfully scraped {len(results)} matching products")
    except Exception as e:
        log.error(f"Error during scraping: {e}")

if __name__ == "__main__":
    asyncio.run(main()) 
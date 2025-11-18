import json
import logging
import os
import asyncio
import random

import agentql
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

async def scroll_to_load_more(page, num_scrolls=5, scroll_delay=1.0):
    """Scroll down the page to trigger loading more content."""
    for i in range(num_scrolls):
        log.info(f"Scrolling down ({i+1}/{num_scrolls})")
        await page.keyboard.press("End")
        
        # Add some random delay between scrolls to appear more human-like
        delay = scroll_delay + random.uniform(0.1, 0.5)
        await asyncio.sleep(delay)
        
        # Wait for any new content to load
        await page.wait_for_page_ready_state()

async def scrape_infinite_page():
    """Scrape data from a website with infinite scrolling."""
    async with async_playwright() as playwright, await playwright.chromium.launch() as browser:
        log.info("Browser launched")
        
        # Create a new browser context
        context = await browser.new_context()
        
        # Create a new page and wrap it with AgentQL
        page = await agentql.wrap_async(await context.new_page())
        
        # Navigate to Hacker News - a site with pagination (using this as an example)
        await page.goto("https://news.ycombinator.com/")
        log.info("Navigated to Hacker News")
        
        # Demonstrate scrolling to load more content
        # Note: Hacker News uses pagination, not infinite scroll, but this is for example purposes
        # For a real infinite scroll site, you would use 'scroll_to_load_more'
        # Instead, we'll click the "More" link to load additional pages
        
        # Initialize our results container
        all_posts = []
        pages_loaded = 0
        max_pages = 3
        
        while pages_loaded < max_pages:
            # Define the query to extract post information
            POSTS_QUERY = """
            {
                posts[] {
                    title
                    url
                    score
                    author
                    time
                }
            }
            """
            
            # Extract data using AgentQL query
            log.info(f"Extracting post data from page {pages_loaded + 1}")
            try:
                response = await page.query_data(POSTS_QUERY)
                posts = response.get("posts", [])
                all_posts.extend(posts)
                log.info(f"Extracted {len(posts)} posts from current page")
            except Exception as e:
                log.error(f"Error extracting data: {e}")
                break
            
            # Try to find and click the "More" link to load the next page
            try:
                MORE_LINK_QUERY = """
                {
                    more_link
                }
                """
                more_elements = await page.query_elements(MORE_LINK_QUERY)
                if hasattr(more_elements, "more_link") and more_elements.more_link is not None:
                    await more_elements.more_link.click()
                    await page.wait_for_page_ready_state()
                    pages_loaded += 1
                    log.info(f"Loaded next page ({pages_loaded + 1})")
                else:
                    log.info("No more pages to load")
                    break
            except Exception as e:
                log.warning(f"Error navigating to next page: {e}")
                break
        
        # For a true infinite scroll site, you would use:
        # await scroll_to_load_more(page, num_scrolls=5)
        # Then query for all loaded data at once
        
        # Save the data to a JSON file
        output_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, "hackernews_posts.json")
        with open(output_file, "w") as f:
            json.dump(all_posts, f, indent=4)
        
        log.info(f"Scraped {len(all_posts)} posts from {pages_loaded + 1} pages")
        log.info(f"Data saved to {output_file}")
        
        return all_posts

async def main():
    """Main entry point for the infinite scroll scraper."""
    try:
        posts = await scrape_infinite_page()
        log.info(f"Successfully scraped {len(posts)} posts")
    except Exception as e:
        log.error(f"Error during scraping: {e}")

if __name__ == "__main__":
    asyncio.run(main()) 
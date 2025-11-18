import asyncio
import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger(__name__)

async def run_tests():
    """Run tests to verify our web scraping setup."""
    try:
        log.info("Testing AgentQL and Playwright installation...")
        
        # Import the required libraries
        import agentql
        from playwright.async_api import async_playwright
        
        log.info("✓ Successfully imported AgentQL and Playwright")
        
        # Test browser launch
        log.info("Testing browser launch...")
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch()
            log.info("✓ Successfully launched browser")
            
            # Create a page
            context = await browser.new_context()
            page = await context.new_page()
            log.info("✓ Successfully created a new page")
            
            # Wrap with AgentQL
            aq_page = await agentql.wrap_async(page)
            log.info("✓ Successfully wrapped page with AgentQL")
            
            # Navigate to a test site
            await aq_page.goto("https://books.toscrape.com/")
            log.info("✓ Successfully navigated to test site")
            
            # Test a simple query
            log.info("Testing a simple AgentQL query...")
            TEST_QUERY = """
            {
                page_title
            }
            """
            result = await aq_page.query_data(TEST_QUERY)
            log.info(f"✓ Successfully executed query, result: {result}")
            
            # Close the browser
            await browser.close()
            log.info("✓ Successfully closed browser")
        
        log.info("All tests passed! Your AgentQL web scraping environment is set up correctly.")
        return True
    except Exception as e:
        log.error(f"Test failed: {e}")
        return False

def main():
    """Main entry point for the test script."""
    success = asyncio.run(run_tests())
    if success:
        log.info("Setup verification completed successfully!")
    else:
        log.error("Setup verification failed!")

if __name__ == "__main__":
    main() 
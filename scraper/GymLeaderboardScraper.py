import os
import csv
import logging
import asyncio
import re
from urllib.parse import urlparse
from dotenv import load_dotenv
import agentql
from playwright.async_api import async_playwright, Page
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Always load .env from project root
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# Set the AgentQL API key from the environment
os.environ["AGENTQL_API_KEY"] = os.getenv("AGENTQL_API_KEY")

print("Loaded AGENTQL_API_KEY:", os.getenv("AGENTQL_API_KEY"))

# Path for the output CSV file
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "muscle_exercises.csv")

async def handle_popup(page):
    """Handle any popups that might appear on the page."""
    try:
        # Define the query to identify a popup
        POPUP_QUERY = """
        {
            popup_close_button
        }
        """
        
        # Try to find and click the close button
        popup_elements = await page.query_elements(POPUP_QUERY)
        
        if hasattr(popup_elements, "popup_close_button") and popup_elements.popup_close_button:
            logger.info("Popup detected, attempting to close it")
            await popup_elements.popup_close_button.click()
            await page.wait_for_page_ready_state()
            return True
    except Exception as e:
        logger.debug(f"No popup detected or error handling popup: {e}")
    
    return False

async def select_all_muscle_checkboxes(page):
    """Select all muscle group checkboxes on the directory page."""
    logger.info("Selecting all muscle group checkboxes")
    
    # Define query to find muscle checkboxes
    MUSCLE_CHECKBOXES_QUERY = """
    {
        muscle_checkboxes[] {
            checkbox
            label
        }
    }
    """
    
    try:
        # Get all muscle checkboxes
        checkbox_elements = await page.query_elements(MUSCLE_CHECKBOXES_QUERY)
        
        # If the query doesn't return the expected structure, try alternative approach
        if not checkbox_elements or not hasattr(checkbox_elements, "muscle_checkboxes"):
            logger.info("Using alternative method to select checkboxes")
            
            # Alternative approach: try to find checkboxes by label text
            await page.click('text="Muscles"')  # Ensure the Muscles section is expanded/visible
            
            # Find and click all checkboxes under Muscles section
            checkboxes = await page.query_selector_all('input[type="checkbox"]')
            
            if checkboxes:
                for checkbox in checkboxes:
                    await checkbox.click()
                    await asyncio.sleep(0.2)  # Small delay between clicks
            else:
                logger.warning("No checkboxes found")
        else:
            # Click each checkbox from the original query
            for item in checkbox_elements.muscle_checkboxes:
                if hasattr(item, "checkbox") and item.checkbox:
                    await item.checkbox.click()
                    await asyncio.sleep(0.2)  # Small delay between clicks
        
        # Wait for the page to update after selection
        await page.wait_for_page_ready_state()
        logger.info("All muscle group checkboxes selected")
    except Exception as e:
        logger.error(f"Error selecting muscle checkboxes: {e}")
        raise

async def get_exercise_links(page):
    """Get all exercise links from the directory page after selecting filters."""
    logger.info("Extracting exercise links")
    
    # Define query to find exercise links
    EXERCISE_LINKS_QUERY = """
    {
        exercise_links[] {
            url
            title
        }
    }
    """
    
    try:
        # Get all exercise links
        links_data = await page.query_data(EXERCISE_LINKS_QUERY)
        
        if not links_data or "exercise_links" not in links_data:
            # Fallback to direct selector if AgentQL query doesn't work
            logger.info("Using fallback method to extract exercise links")
            
            # Wait for exercises to load and get their links
            await page.wait_for_selector(".exercise-list a")
            link_elements = await page.query_selector_all(".exercise-list a")
            
            exercise_links = []
            for link in link_elements:
                url = await link.get_attribute("href")
                title = await link.text_content()
                
                if url and title:
                    exercise_links.append({
                        "url": url,
                        "title": title.strip()
                    })
            
            logger.info(f"Found {len(exercise_links)} exercise links")
            return exercise_links
        else:
            # Use the data from the AgentQL query
            exercise_links = links_data["exercise_links"]
            logger.info(f"Found {len(exercise_links)} exercise links")
            return exercise_links
    except Exception as e:
        logger.error(f"Error getting exercise links: {e}")
        raise

async def extract_exercise_data(page, exercise_url, exercise_title):
    """Extract all relevant data from an exercise page."""
    logger.info(f"Extracting data for: {exercise_title}")
    
    # Navigate to the exercise page
    await page.goto(exercise_url)
    await page.wait_for_page_ready_state()
    
    # Handle any popups that might appear
    await handle_popup(page)
    
    # Define the query to extract exercise data
    EXERCISE_DATA_QUERY = """
    {
        exercise_name
        videos[] {
            src
        }
        difficulty
        force
        grips
        mechanic
        instructions[] {
            step_number
            instruction
        }
    }
    """
    
    try:
        # Extract data using AgentQL
        exercise_data = await page.query_data(EXERCISE_DATA_QUERY)
        
        # Extract muscle group from the URL
        parsed_url = urlparse(exercise_url)
        url_parts = parsed_url.path.strip('/').split('/')
        muscle_group = ""
        
        # URL format should be like: /barbell/male/biceps/barbell-curl
        if len(url_parts) >= 3:
            # The muscle group is typically after 'male' or 'female'
            if 'male' in url_parts or 'female' in url_parts:
                gender_index = url_parts.index('male' if 'male' in url_parts else 'female')
                if gender_index + 1 < len(url_parts):
                    muscle_group = url_parts[gender_index + 1]
        
        # If AgentQL query failed, try direct selectors
        if not exercise_data or not exercise_data.get("exercise_name"):
            logger.info("Using fallback method to extract exercise data")
            
            # Get exercise name
            name_element = await page.query_selector("h1")
            exercise_name = await name_element.text_content() if name_element else exercise_title
            
            # Get video links
            video_elements = await page.query_selector_all("video source")
            videos = []
            for video in video_elements:
                src = await video.get_attribute("src")
                if src:
                    videos.append({"src": src})
            
            # Get metadata
            metadata = {}
            metadata_rows = await page.query_selector_all(".exercise-info-row")
            for row in metadata_rows:
                label_element = await row.query_selector(".exercise-info-label")
                value_element = await row.query_selector(".exercise-info-value")
                
                if label_element and value_element:
                    label = await label_element.text_content()
                    value = await value_element.text_content()
                    
                    if label and value:
                        metadata[label.strip().lower()] = value.strip()
            
            # Get instructions
            instruction_elements = await page.query_selector_all(".exercise-step")
            instructions = []
            for i, element in enumerate(instruction_elements):
                text_element = await element.query_selector(".exercise-step-text")
                if text_element:
                    instruction_text = await text_element.text_content()
                    if instruction_text:
                        instructions.append({
                            "step_number": i + 1,
                            "instruction": instruction_text.strip()
                        })
            
            # Create structured data
            exercise_data = {
                "exercise_name": exercise_name,
                "videos": videos,
                "difficulty": metadata.get("difficulty", ""),
                "force": metadata.get("force", ""),
                "grips": metadata.get("grips", ""),
                "mechanic": metadata.get("mechanic", ""),
                "instructions": instructions
            }
        
        # Create the final structured data
        result = {
            "muscle_group": muscle_group,
            "exercise_name": exercise_data.get("exercise_name", exercise_title),
            "video_links": [video.get("src", "") for video in exercise_data.get("videos", [])],
            "difficulty": exercise_data.get("difficulty", ""),
            "force": exercise_data.get("force", ""),
            "grips": exercise_data.get("grips", ""),
            "mechanic": exercise_data.get("mechanic", ""),
            "instructions": [
                f"{step.get('step_number', i+1)}. {step.get('instruction', '')}"
                for i, step in enumerate(exercise_data.get("instructions", []))
            ]
        }
        
        logger.info(f"Successfully extracted data for: {result['exercise_name']}")
        return result
    except Exception as e:
        logger.error(f"Error extracting data for {exercise_title}: {e}")
        return {
            "muscle_group": "",
            "exercise_name": exercise_title,
            "video_links": [],
            "difficulty": "",
            "force": "",
            "grips": "",
            "mechanic": "",
            "instructions": []
        }

async def save_to_csv(exercise_data_list):
    """Save the extracted data to a CSV file."""
    logger.info(f"Saving data for {len(exercise_data_list)} exercises to CSV")
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Define CSV headers
    headers = [
        "Muscle Group",
        "Exercise Name",
        "Video Links",
        "Difficulty",
        "Force",
        "Grips",
        "Mechanic",
        "Instructions"
    ]
    
    try:
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header row
            writer.writerow(headers)
            
            # Write data rows
            for exercise in exercise_data_list:
                writer.writerow([
                    exercise.get("muscle_group", ""),
                    exercise.get("exercise_name", ""),
                    "; ".join(exercise.get("video_links", [])),
                    exercise.get("difficulty", ""),
                    exercise.get("force", ""),
                    exercise.get("grips", ""),
                    exercise.get("mechanic", ""),
                    " | ".join(exercise.get("instructions", []))
                ])
        
        logger.info(f"Data successfully saved to {OUTPUT_FILE}")
    except Exception as e:
        logger.error(f"Error saving data to CSV: {e}")
        raise

async def main():
    """Main function to run the web scraper."""
    logger.info("Starting GymLeaderboardScraper")
    
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=False)  # Set headless=True for production
        
        try:
            # Create a new browser context
            context = await browser.new_context()
            
            # Create a new page and wrap it with AgentQL
            page = await agentql.wrap_async(await context.new_page())
            
            # Navigate to the MuscleWiki directory page
            logger.info("Navigating to MuscleWiki directory")
            await page.goto("https://musclewiki.com/directory")
            await page.wait_for_page_ready_state()
            
            # Handle any initial popups
            await handle_popup(page)
            
            # Select all muscle group checkboxes
            await select_all_muscle_checkboxes(page)
            
            # Get all exercise links
            exercise_links = await get_exercise_links(page)
            
            # Set limit for testing - remove this limit for production
            # exercise_links = exercise_links[:5]  # Limit to 5 exercises for testing
            
            # Extract data for each exercise
            all_exercise_data = []
            
            for i, link in enumerate(exercise_links):
                logger.info(f"Processing exercise {i+1}/{len(exercise_links)}: {link.get('title', '')}")
                
                try:
                    # Create a new page for each exercise to avoid navigation history issues
                    exercise_page = await agentql.wrap_async(await context.new_page())
                    
                    # Extract data for the exercise
                    exercise_data = await extract_exercise_data(
                        exercise_page, 
                        link.get("url", ""), 
                        link.get("title", "")
                    )
                    
                    all_exercise_data.append(exercise_data)
                    
                    # Close the exercise page
                    await exercise_page.close()
                    
                except Exception as e:
                    logger.error(f"Error processing exercise {link.get('title', '')}: {e}")
                    continue
            
            # Save all the collected data to CSV
            await save_to_csv(all_exercise_data)
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
        finally:
            # Close the browser
            await browser.close()
    
    logger.info("GymLeaderboardScraper completed")

if __name__ == "__main__":
    asyncio.run(main()) 
import os
import csv
import logging
import asyncio
from urllib.parse import urlparse
from dotenv import load_dotenv
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "data", "muscle_exercises.csv")

async def main():
    logger.info("Starting GymLeaderboardScraper (Crawl4AI version, Biceps filter)")
    browser_config = BrowserConfig(headless=False, verbose=True, java_script_enabled=True)
    # JavaScript to click the Biceps filter, log to console, and wait 3 seconds
    js_click_biceps = """
    (function() {
        const label = Array.from(document.querySelectorAll('label')).find(l => l.textContent.trim().toLowerCase().includes('biceps'));
        if (label) {
            const checkbox = label.querySelector('input[type=\"checkbox\"]');
            if (checkbox && !checkbox.checked) {
                checkbox.click();
                console.log('Biceps checkbox found and clicked.');
                setTimeout(() => { console.log('Waited 3 seconds after click.'); }, 3000);
            } else {
                console.log('Biceps checkbox already checked or not found.');
            }
        } else {
            console.log('Biceps label not found.');
        }
    })();
    """
    # Wait for a table to appear (after filter click), try a more specific selector if possible
    run_config = CrawlerRunConfig(
        js_code=js_click_biceps,
        wait_for="css:table",  # Could try a more specific selector if known
        cache_mode=None
    )
    async with AsyncWebCrawler(config=browser_config) as crawler:
        url = "https://musclewiki.com/directory"
        logger.info(f"Crawling directory page: {url} (with Biceps filter)")
        logger.info("Executing JS to click Biceps filter and waiting for table...")
        result = await crawler.arun(url=url, config=run_config)
        logger.info("JS click executed and wait_for completed.")
        # Log the first 1000 characters of cleaned HTML always
        if result.cleaned_html:
            logger.info("First 1000 chars of cleaned HTML:\n" + result.cleaned_html[:1000])
        else:
            logger.warning("Cleaned HTML is empty!")
        # Log number of tables and their headers
        tables = result.media.get("tables", [])
        logger.info(f"Number of tables found: {len(tables)}")
        for idx, table in enumerate(tables):
            logger.info(f"Table {idx+1} headers: {table.get('headers', [])}")
        if not tables:
            logger.warning("No tables found! Dumping first 500 chars of cleaned HTML:")
            logger.warning(result.cleaned_html[:500])
        # Find the Biceps table (should be the only visible one)
        exercise_links = []
        for table in tables:
            headers = [h.lower() for h in table.get("headers", [])]
            if "exercise" in headers and "equipment" in headers:
                for row in table.get("rows", []):
                    try:
                        exercise_name = row[headers.index("exercise")].strip()
                        equipment = row[headers.index("equipment")].strip() if "equipment" in headers else ""
                        exercise_cell = row[headers.index("exercise")]
                        import re
                        match = re.search(r'\[(.*?)\]\((.*?)\)', exercise_cell)
                        if match:
                            title = match.group(1)
                            href = match.group(2)
                        else:
                            title = exercise_name
                            href = ""
                        if href and title:
                            exercise_links.append({
                                "url": href,
                                "title": title,
                                "equipment": equipment
                            })
                    except Exception as e:
                        logger.debug(f"Error parsing row: {e}")
                break  # Only process the first matching table
        logger.info(f"Found {len(exercise_links)} exercise links in Biceps table")
        exercise_links = exercise_links[:5]
        all_exercise_data = []
        for i, link in enumerate(exercise_links, 1):
            logger.info(f"Processing exercise {i}/{len(exercise_links)}: {link.get('title', '')}")
            try:
                ex_result = await crawler.arun(url=link["url"], config=CrawlerRunConfig(cache_mode=None))
                exercise_name = link.get("title", "")
                equipment = link.get("equipment", "")
                video_links = []
                for video in ex_result.media.get("videos", []):
                    if video.get("src"):
                        video_links.append(video["src"])
                instructions = []
                for step in ex_result.media.get("steps", []):
                    if step.get("text"):
                        instructions.append(step["text"].strip())
                difficulty = ex_result.media.get("difficulty", "")
                force = ex_result.media.get("force", "")
                grips = ex_result.media.get("grips", "")
                mechanic = ex_result.media.get("mechanic", "")
                parsed_url = urlparse(link["url"])
                url_parts = parsed_url.path.strip('/').split('/')
                muscle_group = ""
                if len(url_parts) >= 3:
                    if 'male' in url_parts or 'female' in url_parts:
                        gender_index = url_parts.index('male' if 'male' in url_parts else 'female')
                        if gender_index + 1 < len(url_parts):
                            muscle_group = url_parts[gender_index + 1]
                all_exercise_data.append({
                    "muscle_group": muscle_group or "Biceps",
                    "exercise_name": exercise_name,
                    "equipment": equipment,
                    "video_links": video_links,
                    "difficulty": difficulty,
                    "force": force,
                    "grips": grips,
                    "mechanic": mechanic,
                    "instructions": instructions
                })
            except Exception as e:
                logger.error(f"Error processing exercise {link.get('title', '')}: {e}")
                continue
        logger.info(f"Saving data for {len(all_exercise_data)} exercises to CSV")
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
        headers = [
            "Muscle Group",
            "Exercise Name",
            "Equipment",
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
                writer.writerow(headers)
                for exercise in all_exercise_data:
                    writer.writerow([
                        exercise.get("muscle_group", ""),
                        exercise.get("exercise_name", ""),
                        exercise.get("equipment", ""),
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
    logger.info("Finished scraping first 5 Biceps exercises (Crawl4AI, Biceps filter test run).")

if __name__ == "__main__":
    asyncio.run(main()) 
import os
import csv
import logging
import asyncio
from urllib.parse import urlparse
from dotenv import load_dotenv
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "data", "muscle_exercises.csv")

async def select_filter(page, filter_name, check=True):
    await page.wait_for_selector(f'label:has-text("{filter_name}")')
    label = await page.query_selector(f'label:has-text("{filter_name}")')
    if not label:
        logger.error(f"Label for filter '{filter_name}' not found!")
        return False
    for_attr = await label.get_attribute('for')
    if not for_attr:
        logger.error(f"Label for filter '{filter_name}' has no 'for' attribute!")
        return False
    checkbox = await page.query_selector(f'input[type="checkbox"]#{for_attr}')
    if not checkbox:
        logger.error(f"Checkbox for filter '{filter_name}' not found!")
        return False
    checked = await checkbox.is_checked()
    if check and not checked:
        await checkbox.click()
        logger.info(f"Checked filter '{filter_name}'.")
        await page.wait_for_timeout(2000)
    elif not check and checked:
        await checkbox.click()
        logger.info(f"Unchecked filter '{filter_name}'.")
        await page.wait_for_timeout(2000)
    return True

async def get_exercise_links_for_filter(page, filter_name):
    await select_filter(page, filter_name, check=True)
    await page.wait_for_selector('table')
    tables = await page.query_selector_all('table')
    exercise_links = []
    for table in tables:
        headers = await table.query_selector_all('thead tr th')
        header_texts = [((await h.inner_text()).strip().lower()) for h in headers]
        if "exercise" in header_texts and "equipment" in header_texts:
            rows = await table.query_selector_all('tbody tr')
            for row in rows:
                cells = await row.query_selector_all('td')
                if not cells or len(cells) < len(header_texts):
                    continue
                exercise_cell = cells[header_texts.index("exercise")]
                equipment = await cells[header_texts.index("equipment")].inner_text()
                link_el = await exercise_cell.query_selector('a')
                if link_el:
                    href = await link_el.get_attribute('href')
                    title = await link_el.inner_text()
                    if href and title:
                        exercise_links.append({
                            "url": href if href.startswith('http') else f"https://musclewiki.com{href}",
                            "title": title.strip(),
                            "equipment": equipment.strip(),
                            "muscle_group": filter_name.lower()
                        })
                if len(exercise_links) >= 5:
                    break
            break
    await select_filter(page, filter_name, check=False)
    return exercise_links

async def scrape_exercise_details_playwright(context, exercise_links):
    """Use Playwright to scrape each exercise page for details."""
    all_exercise_data = []
    for i, link in enumerate(exercise_links, 1):
        logger.info(f"Scraping exercise {i}/{len(exercise_links)}: {link['title']}")
        try:
            page = await context.new_page()
            await page.goto(link["url"])
            await page.wait_for_timeout(3000)
            # Extract exercise name
            exercise_name = link.get("title", "")
            equipment = link.get("equipment", "")
            # Video links
            video_links = []
            video_els = await page.query_selector_all('video source')
            for v in video_els:
                src = await v.get_attribute('src')
                if src:
                    video_links.append(src)
            # Difficulty, Force, Grips, Mechanic (using <dt> and <dd> pairs)
            difficulty = force = grips = mechanic = ""
            dt_els = await page.query_selector_all('dt')
            logger.info(f"Found {len(dt_els)} <dt> elements on {link['title']}")
            for dt in dt_els:
                label = (await dt.inner_text()).strip().lower()
                value = await dt.evaluate('el => el.nextElementSibling && el.nextElementSibling.textContent ? el.nextElementSibling.textContent.trim() : ""')
                logger.info(f"  <dt> Label: {label}, <dd> Value: {value}")
                if label == "difficulty":
                    difficulty = value
                elif label == "force":
                    force = value
                elif label == "grips":
                    grips = value
                elif label == "mechanic":
                    mechanic = value
            # Instructions (new logic)
            instructions = []
            instruction_divs = await page.query_selector_all('div.border-gray-200.flex.items-center')
            logger.info(f"Found {len(instruction_divs)} instruction divs on {link['title']}")
            for div in instruction_divs:
                btn = await div.query_selector('dt button')
                dd = await div.query_selector('dd')
                step_num = (await btn.inner_text()).strip() if btn else ''
                step_text = (await dd.inner_text()).strip() if dd else ''
                if step_num and step_text:
                    logger.info(f"  Step {step_num}: {step_text}")
                    instructions.append(f"{step_num}. {step_text}")
            # Muscle group from URL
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
            await page.close()
        except Exception as e:
            logger.error(f"Error scraping {link['title']}: {e}")
            continue
    return all_exercise_data

async def save_to_csv(all_exercise_data):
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

async def get_muscle_filters(page):
    """Detect all muscle group filters dynamically from the grid."""
    await page.wait_for_selector('div.grid input[type="checkbox"]')
    label_els = await page.query_selector_all('div.grid label')
    filters = []
    for label in label_els:
        name = (await label.inner_text()).strip()
        for_attr = await label.get_attribute('for')
        if name and for_attr:
            filters.append({'name': name, 'for': for_attr})
    logger.info(f"Detected {len(filters)} muscle group filters: {[f['name'] for f in filters]}")
    return filters

async def select_filter_by_for(page, filter_for, check=True):
    # Escape the id using CSS.escape in the browser context
    escaped_id = await page.evaluate('id => CSS.escape(id)', filter_for)
    checkbox = await page.query_selector(f'input[type="checkbox"]#{escaped_id}')
    if not checkbox:
        logger.error(f"Checkbox with id '{filter_for}' (escaped: '{escaped_id}') not found!")
        return False
    checked = await checkbox.is_checked()
    if check and not checked:
        await checkbox.click()
        logger.info(f"Checked filter '{filter_for}'")
    elif not check and checked:
        await checkbox.click()
        logger.info(f"Unchecked filter '{filter_for}'")
    await page.wait_for_timeout(2000)
    return True

async def get_exercise_links(page, muscle_group, max_count=None):
    # Wait for at least one row to appear
    try:
        await page.wait_for_selector('tbody tr', timeout=5000)
    except Exception:
        logger.warning(f"No exercise rows found for {muscle_group}!")
        return []
    # Find the exercise table
    tables = await page.query_selector_all('table')
    exercise_links = []
    for table in tables:
        headers = await table.query_selector_all('thead tr th')
        header_texts = [((await h.inner_text()).strip().lower()) for h in headers]
        if "exercise" in header_texts and "equipment" in header_texts:
            equipment_idx = header_texts.index("equipment")
            rows = await table.query_selector_all('tbody tr')
            for row in rows:
                # Find all <a> tags in the row
                a_tags = await row.query_selector_all('a')
                male_a = None
                for a in a_tags:
                    href = await a.get_attribute('href')
                    if href and '/male/' in href:
                        male_a = a
                        break
                if male_a:
                    url = await male_a.get_attribute('href')
                    title = (await male_a.inner_text()).strip()
                    # Equipment is in the correct column by header index
                    cells = await row.query_selector_all('td')
                    equipment = (await cells[equipment_idx].inner_text()).strip() if len(cells) > equipment_idx else ''
                    exercise_links.append({'url': f'https://musclewiki.com{url}', 'title': title, 'equipment': equipment, 'muscle_group': muscle_group})
                if max_count and len(exercise_links) >= max_count:
                    break
            break
    logger.info(f"Found {len(exercise_links)} exercises for {muscle_group}")
    return exercise_links

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://musclewiki.com/directory")
        filters = await get_muscle_filters(page)
        all_results = []
        first_group = True
        for filter_info in filters:
            name = filter_info['name']
            filter_for = filter_info['for']
            logger.info(f"Processing muscle group: {name}")
            # Select filter
            await select_filter_by_for(page, filter_for, check=True)
            # Scrape all exercises for this group
            links = await get_exercise_links(page, name, max_count=None)
            group_results = []
            for link in links:
                try:
                    await page.goto(link['url'])
                    await page.wait_for_timeout(3000)
                    # Extract exercise name
                    exercise_name = link.get("title", "")
                    equipment = link.get("equipment", "")
                    # Video links
                    video_links = []
                    video_els = await page.query_selector_all('video source')
                    for v in video_els:
                        src = await v.get_attribute('src')
                        if src:
                            video_links.append(src)
                    # Difficulty, Force, Grips, Mechanic (using <dt> and <dd> pairs)
                    difficulty = force = grips = mechanic = ""
                    dt_els = await page.query_selector_all('dt')
                    for dt in dt_els:
                        label = (await dt.inner_text()).strip().lower()
                        value = await dt.evaluate('(el) => el.nextElementSibling ? el.nextElementSibling.textContent.trim() : ""')
                        if label == "difficulty":
                            difficulty = value
                        elif label == "force":
                            force = value
                        elif label == "grips":
                            grips = value
                        elif label == "mechanic":
                            mechanic = value
                    # Instructions (new logic)
                    instructions = []
                    instruction_divs = await page.query_selector_all('div.border-gray-200.flex.items-center')
                    for div in instruction_divs:
                        btn = await div.query_selector('dt button')
                        dd = await div.query_selector('dd')
                        step_num = (await btn.inner_text()).strip() if btn else ''
                        step_text = (await dd.inner_text()).strip() if dd else ''
                        if step_num and step_text:
                            instructions.append(f"{step_num}. {step_text}")
                    group_results.append({
                        "Muscle Group": name,
                        "Exercise Name": exercise_name,
                        "Equipment": equipment,
                        "Video Links": ", ".join(video_links),
                        "Difficulty": difficulty,
                        "Force": force,
                        "Grips": grips,
                        "Mechanic": mechanic,
                        "Instructions": " | ".join(instructions)
                    })
                except Exception as e:
                    logger.error(f"Error scraping {link['title']}: {e}")
            # Write this group's results to CSV
            if group_results:
                write_mode = 'w' if first_group else 'a'
                with open(OUTPUT_FILE, write_mode, newline='', encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=group_results[0].keys())
                    if first_group:
                        writer.writeheader()
                    writer.writerows(group_results)
                logger.info(f"Wrote {len(group_results)} rows for {name} to {OUTPUT_FILE}")
                first_group = False
            # Unselect filter
            await page.goto("https://musclewiki.com/directory")
            await select_filter_by_for(page, filter_for, check=False)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main()) 
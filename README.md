# AgentQL Web Scraping Environment

This project demonstrates web scraping using AgentQL and Playwright. AgentQL is a powerful tool that allows you to interact with web pages and extract data using a simple query language.

## Setup

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd GymLeaderBoardApp
```

2. Create and activate a virtual environment:
```bash
# On Windows
python -m venv venv
.\venv\Scripts\Activate.ps1

# On macOS/Linux
python -m venv venv
source venv/bin/activate
```

3. Install required packages:
```bash
pip install agentql playwright
```

4. Install Playwright browsers:
```bash
playwright install
```

## Project Structure

```
GymLeaderBoardApp/
├── data/                  # Directory for scraped data
├── scraper/
│   ├── scraper.py         # Basic web scraper
│   ├── search_scraper.py  # Scraper for searching and extracting results
│   └── infinite_scroll_scraper.py  # Scraper for infinite scrolling pages
├── venv/                  # Virtual environment (not committed)
└── README.md              # This file
```

## Usage

The project includes several example scrapers that demonstrate different web scraping techniques using AgentQL:

### Basic Web Scraper

This example demonstrates scraping product information from a demo e-commerce site.

```bash
python -m scraper.scraper
```

### Search Scraper

This example shows how to search for products on a website and scrape the search results.

```bash
python -m scraper.search_scraper
```

### Infinite Scroll Scraper

This example demonstrates how to scrape data from a website with infinite scrolling.

```bash
python -m scraper.infinite_scroll_scraper
```

## How AgentQL Works

AgentQL is a query language specifically designed for web scraping. It allows you to:

1. **Navigate** to web pages using Playwright
2. **Query** for elements and extract data using a simple query language
3. **Interact** with elements (clicking, typing, etc.)
4. **Handle** pagination, infinite scrolling, and other dynamic content

### Example Query

```python
QUERY = """
{
    books[] {
        name
        price
        rating
    }
}
"""
```

This query extracts an array of books, where each book includes its name, price, and rating.

## Advanced Features

- **Pagination**: AgentQL provides tools to detect and navigate through paginated content.
- **Element Interactions**: You can easily interact with elements using methods like `click()`, `fill()`, etc.
- **Human-like Behavior**: Add random delays and mouse movements to mimic human behavior.
- **Error Handling**: Robust error handling for dealing with dynamic web content.

## Resources

- [AgentQL Documentation](https://tinyfish-io.github.io/agentql/)
- [Playwright Documentation](https://playwright.dev/python/docs/intro) 
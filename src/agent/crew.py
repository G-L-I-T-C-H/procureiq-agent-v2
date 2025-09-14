from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.tools import BaseTool
from typing import List, Optional
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import requests
import csv
import os
import json
from datetime import datetime

# -------------------------------
# Custom tool: Geolocation
# -------------------------------
class GeolocationTool(BaseTool):
    name: str = "GeolocationTool"
    description: str = "A tool to get geolocation data using Nominatim."

    def _run(self, query: str) -> dict:
        from geopy.geocoders import Nominatim
        geolocator = Nominatim(user_agent="procureiq-agent")
        location = geolocator.geocode(query)
        if location:
            return {
                "latitude": location.latitude,
                "longitude": location.longitude,
                "address": location.address
            }
        return {"error": "Location not found"}


# -------------------------------
# Custom tool: Generic API requests
# -------------------------------
class APITool(BaseTool):
    name: str = "APITool"
    description: str = "A tool to make HTTP requests to any API endpoint."

    def _run(self, url: str, params: Optional[dict] = None) -> dict:
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json()


# -------------------------------
# Custom tool: Alibaba Supplier Finder
# -------------------------------
class SupplierFinderTool(BaseTool):
    name: str = "SupplierFinderTool"
    description: str = "Scrapes Alibaba for suppliers given a product query."

    def _run(self, query: str) -> str:
        suppliers = []

        with sync_playwright() as p:
            # Harden Playwright launch against bot detection
            browser = p.chromium.launch(
                headless=False,   # set to True if you want silent scraping
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage"
                ]
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/114.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()

            search_url = f"https://www.alibaba.com/trade/search?fsb=y&IndexArea=product_en&keyword={query}"
            page.goto(search_url, timeout=60000)

            # Wait for results
            page.wait_for_selector("div.list-no-v2__item", timeout=15000)

            html = page.content()
            browser.close()

        soup = BeautifulSoup(html, "html.parser")
        items = soup.select("div.list-no-v2__item")[:5]  # limit to 5 suppliers

        for idx, item in enumerate(items, start=1):
            title = item.select_one("h2.search-card-e-title a")
            price = item.select_one("div.search-card-e-price span")
            reviews = item.select_one("span.reviews")
            rating = item.select_one("span.rating-score")
            delivery = item.select_one("div.search-card-e-company span")
            verified = "Verified" if item.select_one("span.ui2-icon-verified-s") else "Not Verified"

            if title:
                suppliers.append({
                    "name": title.get_text(strip=True),
                    "price": price.get_text(strip=True) if price else "N/A",
                    "reviews": reviews.get_text(strip=True) if reviews else "0",
                    "rating": rating.get_text(strip=True) if rating else "0",
                    "estimated_delivery_time": delivery.get_text(strip=True) if delivery else "N/A",
                    "verified_status": verified,
                    "email": "22b143@psgitech.ac.in" if idx % 2 != 0 else "sanjithkaran22@gmail.com",
                    "phone": "7010030190"
                })

        # Save to suppliers.csv
        filepath = "suppliers.csv"
        with open(filepath, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(
                csvfile,
                fieldnames=["name", "price", "reviews", "rating", "estimated_delivery_time", "verified_status", "email", "phone"]
            )
            writer.writeheader()
            writer.writerows(suppliers)

        return f"Scraped {len(suppliers)} suppliers for '{query}' and saved to {filepath}'"

# -------------------------------
# Persistent RFx input handler
# -------------------------------
class RFXHandler:
    FILE = "partial_rfx_input.json"

    @staticmethod
    def save_partial(data: dict):
        with open(RFXHandler.FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def load_partial() -> dict:
        if os.path.exists(RFXHandler.FILE):
            with open(RFXHandler.FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    @staticmethod
    def clear():
        if os.path.exists(RFXHandler.FILE):
            os.remove(RFXHandler.FILE)


# -------------------------------
# Procureiq Crew
# -------------------------------
@CrewBase
class Procureiq:
    """Procureiq crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    # ---------------------------
    # Agents
    # ---------------------------
    @agent
    def rfx_generator(self) -> Agent:
        return Agent(
            config=self.agents_config['rfx_generator'],  # type: ignore[index]
            verbose=True
        )

    @agent
    def supplier_finder(self) -> Agent:
        supplier_tool = SupplierFinderTool()
        return Agent(
            config=self.agents_config['supplier_finder'],
            verbose=True,
            tools=[supplier_tool]
        )

    @agent
    def negotiation_strategist(self) -> Agent:
        geolocation_tool = GeolocationTool()
        api_tool = APITool()
        return Agent(
            config=self.agents_config['negotiation_strategist'],  # type: ignore[index]
            verbose=True,
            tools=[geolocation_tool, api_tool]
        )

    # ---------------------------
    # Tasks
    # ---------------------------
    @task
    def rfx_generator_task(self) -> Task:
        return Task(
            config=self.tasks_config['rfx_generator_task'],  # type: ignore[index]
            output_file="rfx.md"
        )

    @task
    def supplier_finder_task(self) -> Task:
        return Task(
            config=self.tasks_config['supplier_finder_task'],
            output_file="suppliers.csv"
        )

    @task
    def negotiation_strategy_task(self) -> Task:
        def load_suppliers_csv():
            filepath = os.path.join(os.path.dirname(__file__), "../../suppliers.csv")
            if os.path.exists(filepath):
                import pandas as pd
                df = pd.read_csv(filepath)
                return df.to_markdown(index=False)
            return "No supplier data found."
        
        def load_rfx_md():
            filepath = os.path.join(os.path.dirname(__file__), "../../rfx.md")
            if os.path.exists(filepath):
                with open(filepath, "r", encoding="utf-8") as f:
                    return f.read()
            return "No RFx document found."
        
        config = self.tasks_config['negotiation_strategy_task'].copy()
        
        config["description"] = config["description"].replace(
        "{supplier_table}", load_suppliers_csv())
        config["description"] = config["description"].replace(
        "{rfx_summary}", load_rfx_md())


        return Task(
            config=config,
        output_file="negotiation_strategy.md",
        dependencies=[self.rfx_generator_task, self.supplier_finder_task],
        )


    # ---------------------------
    # Crew
    # ---------------------------
    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )

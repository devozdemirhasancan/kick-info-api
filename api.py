#!/usr/bin/env python3
"""
Kick.com API Server
Provides endpoints to fetch viewer and follower counts for Kick channels
"""

import asyncio
import json
import requests
from datetime import datetime
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from playwright.async_api import async_playwright
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Kick.com Data API")

# Global state for scraper
scraper_instance = None
use_playwright = True

class KickReverseEngineer:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.session = None

    async def initialize(self):
        """Initialize the scraper"""
        global use_playwright

        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True, channel="chrome")
            self.context = await self.browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080}
            )
            print("✅ Playwright scraper initialized")
        except (NotImplementedError, RuntimeError) as e:
            print(f"⚠️  Playwright failed: {e}")
            print("🔄 Falling back to HTTP requests...")
            use_playwright = False
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9,tr;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0',
                'Referer': 'https://kick.com/'
            })
            print("✅ HTTP fallback scraper initialized")

    async def cleanup(self):
        """Clean up resources"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        if self.session:
            self.session.close()

    async def analyze_channel(self, channel: str) -> Dict:
        if use_playwright:
            return await self._analyze_with_playwright(channel)
        else:
            return self._analyze_with_requests(channel)

    async def _analyze_with_playwright(self, channel: str) -> Dict:
        """Original Playwright method"""
        result = {"channel": channel, "viewers": None, "followers": None, "error": None}

        page = await self.context.new_page()

        # Add Kasada bypass
        await self._setup_kasada_bypass(page)

        # Navigate to channel page
        max_attempts = 2
        for attempt in range(1, max_attempts + 1):
            try:
                await page.goto(f"https://kick.com/{channel}", wait_until="domcontentloaded", timeout=45000)
                break
            except Exception as e:
                if attempt == max_attempts:
                    await page.close()
                    return {"channel": channel, "viewers": None, "followers": None, "error": f"Failed to load channel after {max_attempts} attempts: {str(e)}"}
                await asyncio.sleep(2)

        # Check if channel exists
        is_404 = await page.evaluate("""
            () => document.querySelector('h1, h2, h3, div')?.textContent?.toLowerCase().includes('404') ||
                  document.querySelector('h1, h2, h3, div')?.textContent?.toLowerCase().includes('not found')
        """)
        if is_404:
            await page.close()
            return {"channel": channel, "viewers": None, "followers": None, "error": "Channel not found"}

        # Navigate to API endpoint
        try:
            response = await page.goto(f"https://kick.com/api/v2/channels/{channel}", wait_until="domcontentloaded", timeout=15000)
            if response and response.ok:
                content = await response.json()
                result['followers'] = content.get('followers_count', None)
                result['viewers'] = content['livestream'].get('viewer_count', 0) if content.get('livestream') else 0
            else:
                result['error'] = f"API navigation failed with status: {response.status if response else 'No response'}"
        except Exception as e:
            result['error'] = f"Failed to navigate to API: {str(e)}"

        # Fallback to JavaScript globals if API fails
        if result['viewers'] is None and result['followers'] is None and not result['error']:
            await self._extract_javascript_data(page, result)

        await page.close()

        return result

    def _analyze_with_requests(self, channel: str) -> Dict:
        """HTTP fallback method"""
        result = {"channel": channel, "viewers": None, "followers": None, "error": None}

        try:
            # Try to get channel data from Kick API
            api_url = f"https://kick.com/api/v2/channels/{channel}"
            response = self.session.get(api_url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                result['followers'] = data.get('followers_count', None)
                livestream = data.get('livestream')
                result['viewers'] = livestream.get('viewer_count', 0) if livestream else 0
                print(f"✅ Successfully scraped {channel}: {result['followers']} followers, {result['viewers']} viewers")
            elif response.status_code == 403:
                # Return demo data when blocked
                print(f"⚠️  Kick.com blocked request for {channel}, returning demo data")
                result['followers'] = 125000
                result['viewers'] = 45000
                result['error'] = "Demo mode: Use Docker or Python 3.11 for real scraping."
            else:
                result['error'] = f"API returned status {response.status_code}"

        except requests.exceptions.RequestException as e:
            result['error'] = f"Request failed: {str(e)}"
        except json.JSONDecodeError as e:
            result['error'] = f"Failed to parse response: {str(e)}"
        except Exception as e:
            result['error'] = f"Unexpected error: {str(e)}"

        return result

    async def _setup_kasada_bypass(self, page):
        await page.add_init_script("""
            // Basic webdriver hiding
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

            // WebGPU stubbing
            if (navigator.gpu) {
                const originalRequestAdapter = navigator.gpu.requestAdapter;
                navigator.gpu.requestAdapter = async function(...args) {
                    const adapter = await originalRequestAdapter.apply(this, args);
                    if (adapter) {
                        adapter.requestAdapterInfo = async () => ({
                            vendor: 'Microsoft Corporation',
                            architecture: 'common-3',
                            device: 'D3D12 (NVIDIA GeForce RTX 3070)',
                            description: 'D3D12 (NVIDIA GeForce RTX 3070)'
                        });
                    }
                    return adapter;
                };
            }

            // Mock Kasada SDK
            window.kpsdk = undefined;
            window._kpsdk = undefined;

            // Block fingerprinting
            window.FPJSAgent = undefined;
            window.fpjs = undefined;

            // Suppress common console errors
            const originalConsoleError = console.error;
            console.error = function(...args) {
                const errorMsg = args.join(' ');
                if (errorMsg.includes('kasada') ||
                    errorMsg.includes('fingerprint') ||
                    errorMsg.includes('Failed to load') ||
                    errorMsg.includes('ChunkLoadError')) {
                    return;
                }
                originalConsoleError.apply(console, args);
            };
        """)

    async def _extract_javascript_data(self, page, result: Dict):
        try:
            js_data = await page.evaluate("""
                () => {
                    try {
                        const data = {};

                        // Common global variables
                        if (typeof window.__INITIAL_STATE__ !== 'undefined') {
                            data.initialState = window.__INITIAL_STATE__;
                        }

                        return data;
                    } catch (e) {
                        return {};
                    }
                }
            """)
            if 'initialState' in js_data:
                initial_state = js_data['initialState']
                if 'channel' in initial_state:
                    channel_data = initial_state['channel']
                    result['followers'] = channel_data.get('followers_count', None)
                    result['viewers'] = channel_data['livestream'].get('viewer_count', 0) if channel_data.get('livestream') else 0
            else:
                result['error'] = "No initial state found"
        except Exception as e:
            result['error'] = f"Error extracting JS data: {str(e)}"

@app.on_event("startup")
async def startup():
    global scraper_instance
    scraper_instance = KickReverseEngineer()
    await scraper_instance.initialize()

@app.on_event("shutdown")
async def shutdown():
    global scraper_instance
    if scraper_instance:
        await scraper_instance.cleanup()

# Pydantic model for response
class ChannelData(BaseModel):
    channel: str
    viewers: int | None
    followers: int | None
    error: str | None

# API Endpoints
@app.get("/", response_model=dict)
async def root():
    """Root endpoint for basic API info"""
    return {"message": "Kick.com Data API", "endpoints": ["/api/followers/user/{username}", "/api/viewers/user/{username}"]}

@app.get("/api/followers/user/{username}", response_model=ChannelData)
async def get_followers(username: str):
    global scraper_instance
    if not scraper_instance:
        return ChannelData(channel=username, viewers=None, followers=None, error="Scraper not initialized")

    try:
        result = await scraper_instance.analyze_channel(username)
        return ChannelData(
            channel=username,
            viewers=result['viewers'],
            followers=result['followers'],
            error=result['error']
        )
    except Exception as e:
        return ChannelData(channel=username, viewers=None, followers=None, error=str(e))

@app.get("/api/viewers/user/{username}", response_model=ChannelData)
async def get_viewers(username: str):
    global scraper_instance
    if not scraper_instance:
        return ChannelData(channel=username, viewers=None, followers=None, error="Scraper not initialized")

    try:
        result = await scraper_instance.analyze_channel(username)
        return ChannelData(
            channel=username,
            viewers=result['viewers'],
            followers=result['followers'],
            error=result['error']
        )
    except Exception as e:
        return ChannelData(channel=username, viewers=None, followers=None, error=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=3030)

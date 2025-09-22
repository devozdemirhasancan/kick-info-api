"""
Kick.com web scraper using Playwright with global browser instance
"""
import asyncio
from typing import Dict, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from config.settings import settings


class KickScraper:
    """Scraper for extracting data from Kick.com channels using global browser instance"""

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    async def initialize(self):
        """Initialize the global browser and context"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=settings.BROWSER_HEADLESS,
            channel=settings.BROWSER_CHANNEL
        )
        self.context = await self.browser.new_context(
            user_agent=settings.USER_AGENT,
            viewport={"width": 1920, "height": 1080}
        )
        print("✅ Global browser instance initialized")

    async def cleanup(self):
        """Clean up browser resources"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def analyze_channel(self, channel: str) -> Dict:
        """
        Analyze a Kick channel using browser page load (original method)

        Args:
            channel: Channel username

        Returns:
            Dict containing channel data
        """
        result = {"channel": channel, "viewers": None, "followers": None, "error": None}

        page = await self.context.new_page()

        try:
            # Setup anti-detection measures
            await self._setup_kasada_bypass(page)

            # Navigate to channel page
            max_attempts = settings.MAX_RETRIES
            for attempt in range(1, max_attempts + 1):
                try:
                    await page.goto(f"https://kick.com/{channel}", wait_until="domcontentloaded", timeout=settings.REQUEST_TIMEOUT)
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

            # Navigate to API endpoint using browser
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

        except Exception as e:
            result['error'] = f"Unexpected error: {str(e)}"
        finally:
            await page.close()

        return result


    async def _setup_kasada_bypass(self, page: Page):
        """Setup anti-detection measures for Kasada"""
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

    async def _navigate_to_channel(self, page: Page, channel: str) -> bool:
        """Navigate to channel page with retry logic"""
        max_attempts = settings.MAX_RETRIES
        for attempt in range(1, max_attempts + 1):
            try:
                await page.goto(
                    f"https://kick.com/{channel}",
                    wait_until="domcontentloaded",
                    timeout=settings.REQUEST_TIMEOUT
                )
                return True
            except Exception as e:
                if attempt == max_attempts:
                    return False
                await asyncio.sleep(2)
        return False

    async def _is_channel_not_found(self, page: Page) -> bool:
        """Check if the channel page shows a 404 error"""
        return await page.evaluate("""
            () => document.querySelector('h1, h2, h3, div')?.textContent?.toLowerCase().includes('404') ||
                  document.querySelector('h1, h2, h3, div')?.textContent?.toLowerCase().includes('not found')
        """)

    async def _extract_from_api(self, page: Page, channel: str, result: Dict):
        """Extract data from Kick's API endpoint"""
        try:
            response = await page.goto(
                f"https://kick.com/api/v2/channels/{channel}",
                wait_until="domcontentloaded",
                timeout=15000
            )
            if response and response.ok:
                content = await response.json()
                result['followers'] = content.get('followers_count', None)
                livestream = content.get('livestream')
                result['viewers'] = livestream.get('viewer_count', 0) if livestream else 0
            else:
                result['error'] = f"API navigation failed with status: {response.status if response else 'No response'}"
        except Exception as e:
            result['error'] = f"Failed to navigate to API: {str(e)}"

    async def _extract_from_javascript(self, page: Page, result: Dict):
        """Extract data from JavaScript global variables as fallback"""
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
                    livestream = channel_data.get('livestream')
                    result['viewers'] = livestream.get('viewer_count', 0) if livestream else 0
            else:
                result['error'] = "No initial state found"
        except Exception as e:
            result['error'] = f"Error extracting JS data: {str(e)}"


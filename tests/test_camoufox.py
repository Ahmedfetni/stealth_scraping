import asyncio
import os
from pathlib import Path
from camoufox.async_api import AsyncCamoufox
import pandas as pd
import datetime

class CamoufoxTester:
    """Test Camoufox against detection sites"""
    
    def __init__(self):
        os.environ["MOZ_DISABLE_IPV6"] = "1" # so websites work in firefox DNS
        os.environ["MOZ_DNS_OVER_HTTPS"] = "0"
        os.environ["MOZ_DISABLE_TRR"] = "1"
        self.results_dir = Path("results/camoufox")
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        self.test_sites = {
            "sannysoft": "https://bot.sannysoft.com/",
            #"pixelscan": "https://pixelscan.net/",
            #"fingerprint": "https://fingerprint.com/demo/",
            #"creepjs": "https://abrahamjuliot.github.io/creepjs/",
        }
    
    async def test_site(self, name: str, url: str):
        """Test a single detection site"""
        print(f"\n Testing Camoufox on {name}...")
        
        async with AsyncCamoufox(
            os="windows",
            config={
                # removed because it produced broken fingerptints
                # "os": "Windows",  # Options: Windows, macOS, Linux, Android
        
                # Screen & viewport
                #"screen": {
                #    "width": 1920,
                #    "height": 1080,
                #},
                #"geoip": True,
                "humanize": True,  #  mouse movements                                 
                "fonts": ["Arial", "Times New Roman", "Courier New"],
            },
            headless=False,
        ) as browser:
            
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1920, "height": 1080})
            
            # Navigate to test site
            await page.goto(url, wait_until="networkidle",   timeout=60000)
            
            # Wait for page to load
            await asyncio.sleep(5)
            
            # Take screenshot
            screenshot_path = self.results_dir / f"{name}.png"
            await page.screenshot(path=str(screenshot_path), full_page=True)
            print(f"✅ Screenshot saved: {screenshot_path}")
            
            results = {}
            # Extract detection results (if available)
            results = None
            if name == "sannysoft":
                results = await self.analyze_sannysoft(page)
            elif name == "creepjs":
                results = await self.analyze_creepjs(page)

            if results:
                # saving the version of the results 
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                results_path = self.results_dir / f"{name}_results_{timestamp}.csv"
                columns = results.keys()
                df = pd.DataFrame.from_dict(results, columns=columns, orient="index")
                df.to_csv(results_path)
                print(f"✅ Results saved: {results_path}")
            
            await page.close()
    
    async def analyze_sannysoft(self, page):
        results = {}
        try:
            results["user_agent"] = page.locator("td#user_agent_result")
            results["webdrive"] = page.locator("td#webdriver-result")
            results["webdrive_advenced"] = page.locator("td#advanced-webdriver-result")
            results["chrome"] = page.locator("td#chrome-result")
            results["permission"] = page.locator("td#permissions-result")        
            results["plugins"] = page.locator("td#plugins-length-result")
            results["plugins_type"] = page.locator("td#plugins-type-result")
            results["laguages"] = page.locator("td#languages-result")
            results["wbgl_vendor"] = page.locator("td#webgl-vendor")
            results["wbgl_renderer"] = page.locator("td#webgl-renderer")
            results["broken_image_dimentions"] = page.locator("td#broken-dimensions-result")
        except Exception as e:
            print(f"❌ Error locating Sannysoft results: {e}")
            return None
        for key, locator in results.items():
            try: 
                text = await locator.text_content() or ""
                classes = await locator.get_attribute("class") or ""
            except Exception:
                text = "Empty"
                classes = ""
            results[key] = {
                "text": text.strip(),
                "passed": "passed" if "passed" in  classes else "failled",}
            print(f"result of {key}: {results[key]['text']} - {results[key]['passed']}")
        return results
    
    async def analyze_creepjs(self, page):

        await asyncio.sleep(10)  # CreepJS needs time
        # same js to  retrive reulsts
        scores = await page.evaluate('''
            () => {
                const headlessEl = document.querySelector('.modal-container');
                if (!headlessEl) return null;
                
                const text = headlessEl.textContent;
                const headlessMatch = text.match(/headless.*?(\d+)%/i);
                const stealthMatch = text.match(/stealth.*?(\d+)%/i);
                
                return {
                    headless: headlessMatch ? headlessMatch[1] : 'N/A',
                    stealth: stealthMatch ? stealthMatch[1] : 'N/A'
                };
            }
        ''')
        
        if scores:
            print(f" Results Headless: {scores['headless']}%, Stealth: {scores['stealth']}%")
        return scores
    
    async def run_all_tests(self):
        """Run tests on all detection sites"""
        print("🦊 Starting Camoufox Stealth Tests\n" + "="*50)
        
        for name, url in self.test_sites.items():
            try:
                await self.test_site(name, url)
            except Exception as e:
                print(f"❌ Error testing {name}: {e}")
        
        print("\n✅ All Camoufox tests complete!")
        print(f"📁 Results saved in: {self.results_dir}")


async def main():
    tester = CamoufoxTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
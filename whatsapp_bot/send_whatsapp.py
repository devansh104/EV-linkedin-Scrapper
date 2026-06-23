import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError

# Setup paths
ROOT_DIR = Path(__file__).resolve().parent
SESSION_DIR = ROOT_DIR / "whatsapp_session"
LOG_DIR = ROOT_DIR / "logs"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"

# Ensure directories exist
SESSION_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
SCREENSHOT_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "whatsapp.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def send_whatsapp_message(group_name: str, message: str, headless: bool = False):
    logger.info(f"Starting WhatsApp automation for group: '{group_name}'")

    async with async_playwright() as p:
        # We use a persistent context to save the login session
        logger.info("Launching browser with persistent context...")
        context = await p.chromium.launch_persistent_context(
            user_data_dir=SESSION_DIR,
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ],
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        page = context.pages[0] if context.pages else await context.new_page()

        try:
            logger.info("Navigating to WhatsApp Web...")
            await page.goto("https://web.whatsapp.com/", timeout=60000)

            # Wait for either the chat list (logged in) or the QR code (not logged in)
            logger.info("Checking login status...")
            try:
                # #side is the left panel containing chats, which only appears after login
                await page.wait_for_selector("#side", timeout=15000)
                logger.info("Already logged in.")
            except TimeoutError:
                logger.info("Not logged in. Waiting for QR code scan...")
                print("\n" + "="*50)
                print("ACTION REQUIRED: Please scan the WhatsApp QR code!")
                print("Waiting up to 60 seconds...")
                print("="*50 + "\n")
                try:
                    await page.wait_for_selector("#side", timeout=60000)
                    logger.info("QR code scanned successfully! Logged in.")
                except TimeoutError:
                    raise Exception("Timeout waiting for QR code scan. Please run the script again and scan the code.")

            # Add a small delay to let contacts load
            await page.wait_for_timeout(3000)

            # 1. Search for the group
            logger.info(f"Searching for group: '{group_name}'")
            # The search box placeholder is usually "Search" or "Search or start a new chat"
            search_box = page.get_by_placeholder("Search", exact=False)
            if not await search_box.count():
                search_box = page.locator('div[contenteditable="true"]').first
            
            await search_box.click()
            await search_box.fill(group_name)
            await page.wait_for_timeout(2000)  # Wait for search results to populate

            # 2. Click the group in the search results
            logger.info("Selecting the group from search results...")
            # We look for a span with the exact group name
            group_element = page.locator(f'span[title="{group_name}"]').first
            if not await group_element.is_visible():
                raise Exception(f"Group '{group_name}' not found in search results.")
            await group_element.click()
            await page.wait_for_timeout(2000) # Wait for chat to open

            # 3. Type and send the message
            logger.info("Typing the message...")
            # The message box is in the main chat panel (id="main") or a footer element
            message_box = page.locator('#main div[contenteditable="true"]')
            if not await message_box.count():
                 message_box = page.locator('footer div[contenteditable="true"]')
            if not await message_box.count():
                 message_box = page.get_by_role("textbox", name="Type a message")
            
            await message_box.click()
            
            # Using insert_text perfectly handles multiline strings with \n and emojis
            await page.keyboard.insert_text(message)
            await page.wait_for_timeout(1000)
            
            logger.info("Sending message...")
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(1000)

            # Fallback: if Enter didn't send, click the Send button
            send_selectors = [
                '[data-testid="send"]',
                'span[data-testid="send"]',
                'button[data-testid="compose-btn-send"]',
                'span[data-icon="send"]',
                'div[data-testid="compose-btn-send"]',
                'button:has(span[data-icon="send"])'
            ]
            button_clicked = False
            for selector in send_selectors:
                try:
                    button = page.locator(selector).first
                    if await button.is_visible():
                        logger.info(f"Found send button with selector '{selector}', clicking it...")
                        await button.click()
                        await page.wait_for_timeout(1000)
                        button_clicked = True
                        break
                except Exception as e:
                    logger.info(f"Selector {selector} check failed: {e}")
                    continue
            
            if not button_clicked:
                logger.info("Send button not clicked via fallback selectors. Taking screenshot to debug...")
                debug_screenshot = SCREENSHOT_DIR / "no_send_button.png"
                await page.screenshot(path=debug_screenshot)
                logger.info(f"Saved debug screenshot to {debug_screenshot}")
            
            # Wait for the message to transition from pending (clock icon) to sent (checkmark)
            try:
                logger.info("Waiting for message to be sent (clock icon to disappear)...")
                await page.locator('[data-testid="msg-time"], [data-icon="msg-time"]').first.wait_for(state="detached", timeout=10000)
                logger.info("Message uploaded to WhatsApp servers successfully.")
            except Exception as e:
                logger.warning(f"Timeout waiting for message status update (might still send): {e}")
            
            # Wait a moment for final cleanup
            await page.wait_for_timeout(3000)
            logger.info("Message sent successfully!")

        except Exception as e:
            logger.error(f"An error occurred: {e}")
            screenshot_path = SCREENSHOT_DIR / "error_screenshot.png"
            await page.screenshot(path=screenshot_path)
            logger.info(f"Saved error screenshot to {screenshot_path}")
            raise e
        finally:
            await context.close()


def main():
    parser = argparse.ArgumentParser(description="Send automated WhatsApp messages via WhatsApp Web.")
    parser.add_argument("--group", required=True, help="The exact name of the WhatsApp group")
    parser.add_argument("--message", required=True, help="The message content to send")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode (use this after initial login)")
    
    args = parser.parse_args()

    # If the user explicitly asks for headless, we can override the environment variable or script setting
    # But for now, we will handle headless toggle dynamically if needed.
    
    try:
        asyncio.run(send_whatsapp_message(args.group, args.message, args.headless))
    except Exception as e:
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

import time

import drive
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
driver.set_page_load_timeout(180)

wait = WebDriverWait(driver, 10)

driver.get("https://www.diamondchemistry.com/")
driver.maximize_window()

# Close popup if present
KLAVIYO_CLOSE_BTN = (
    By.CSS_SELECTOR,
    "button.klaviyo-close-form, button[aria-label='Close dialog']"
)

try:
    wait.until(EC.element_to_be_clickable(KLAVIYO_CLOSE_BTN)).click()
except:
    pass

# Search locators
SEARCH_ICON = (By.CSS_SELECTOR, "a[aria-label='Open search modal']")
SEARCH_MODAL = (By.CSS_SELECTOR, "div.quick-search__container")
SEARCH_INPUT = (By.ID, "search")

search_keywords = ["necklace", "rings", "gemstone"]  # you can add rings, gemstone later

for keyword in search_keywords:
    print(f"\n🔍 Searching for: {keyword}")

    # Click search icon
    wait.until(EC.element_to_be_clickable(SEARCH_ICON)).click()

    # ✅ Wait for search modal
    wait.until(EC.visibility_of_element_located(SEARCH_MODAL))

    # ✅ Type keyword in correct input
    search_box = wait.until(EC.visibility_of_element_located(SEARCH_INPUT))
    search_box.clear()
    search_box.send_keys(keyword)
    search_box.send_keys(Keys.ENTER)

    # Validate redirect
    wait.until(EC.url_contains("/search"))
    assert keyword.lower() in driver.current_url.lower()

    print("✅ Redirected to:", driver.current_url)
# ---- SCROLL LOGIC (CORRECT PLACE) ----
page_height = driver.execute_script("return document.body.scrollHeight")
viewport_height = driver.execute_script("return window.innerHeight")

print("Page height:", page_height)
print("Viewport height:", viewport_height)

if page_height > viewport_height:
    print("Page is scrollable")

    for _ in range(5):
        driver.execute_script("window.scrollBy(0, 800);")
        time.sleep(1)

    print("Scrolled search results page")
else:
    print("Page is NOT scrollable (few results)")
    # Go back to homepage
    driver.get("https://www.diamondchemistry.com/")

    try:
        wait.until(EC.element_to_be_clickable(KLAVIYO_CLOSE_BTN)).click()
    except:
        pass

print("\n🎉 Search functionality verified for all keywords")

driver.quit()

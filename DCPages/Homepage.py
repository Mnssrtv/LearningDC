import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
driver.set_page_load_timeout(180)
wait = WebDriverWait(driver, 10)


driver.get("https://www.diamondchemistry.com/")
driver.maximize_window()


# Close Klaviyo popup if present
KLAVIYO_CLOSE_BTN = (
    By.CSS_SELECTOR,
    "button.klaviyo-close-form, button[aria-label='Close dialog']"
)

try:
    wait.until(EC.element_to_be_clickable(KLAVIYO_CLOSE_BTN)).click()
    print("Popup closed")
except:
    print("Popup not shown")

engagement_menu =wait.until(
    EC.element_to_be_clickable(
        (By.CSS_SELECTOR,"a[href='/collections/engagement-rings']")
    )

)
engagement_menu.click()
print("Clicked engagement menu")

driver.get("https://www.diamondchemistry.com/")
try:
    wait.until(EC.element_to_be_clickable(KLAVIYO_CLOSE_BTN)).click()
except:
    pass

wedding_menu = wait.until(
    EC.element_to_be_clickable(
        (By.CSS_SELECTOR, "a[href='/collections/wedding']")
    )
)
wedding_menu.click()
print("Clicked wedding menu")

driver.get("https://www.diamondchemistry.com/")
try:
    wait.until(EC.element_to_be_clickable(KLAVIYO_CLOSE_BTN)).click()
except:
    pass
fine_jewelry_menu = wait.until(
    EC.element_to_be_clickable(
        (By.CSS_SELECTOR,"a[href='/collections/fine-jewelry']")
    )
)
fine_jewelry_menu.click()
print("Clicked fine jewelry")





print("Page Title:", driver.title)

driver.quit()

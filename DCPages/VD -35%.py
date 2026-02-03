from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
import time
import re


# ---------------- HELPERS ---------------- #
def safe_click(driver, el):
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def try_close_cookies(driver):
    xpaths = [
        "//button[contains(.,'Accept')]",
        "//button[contains(.,'I agree')]",
        "//button[contains(.,'OK')]",
        "//button[contains(.,'Got it')]",
        "//button[contains(.,'Allow all')]",
        "//*[contains(@class,'cookie') or contains(@id,'cookie')]//button",
    ]
    for xp in xpaths:
        try:
            btn = WebDriverWait(driver, 4).until(EC.element_to_be_clickable((By.XPATH, xp)))
            safe_click(driver, btn)
            time.sleep(0.5)
            return True
        except Exception:
            pass
    return False


def parse_money_to_float(text):
    if not text:
        return None
    cleaned = re.sub(r"[^\d,\.]", "", text)
    cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except Exception:
        return None


def get_prices_from_card(card):
    # Original / compare-at candidates
    original_xpaths = [
        ".//*[contains(@class,'compare') and contains(@class,'price')]",
        ".//*[contains(@class,'price-item') and contains(@class,'--regular')]",
        ".//*[contains(@class,'price__regular')]//*[contains(@class,'price-item')]",
        ".//*[contains(@class,'was-price') or contains(@class,'old-price')]",
        ".//s[contains(@class,'price') or contains(@class,'money') or contains(@class,'amount')]",
        ".//span[contains(@class,'compare') or contains(@class,'was') or contains(@class,'old')]",
    ]

    # Sale / discounted candidates
    sale_xpaths = [
        ".//*[contains(@class,'price-item') and contains(@class,'--sale')]",
        ".//*[contains(@class,'price__sale')]//*[contains(@class,'price-item')]",
        ".//*[contains(@class,'sale-price') or contains(@class,'current-price')]",
        ".//*[contains(@class,'price') and contains(@class,'sale')]",
        ".//span[contains(@class,'money') or contains(@class,'amount') or contains(@class,'price-item')]",
    ]

    original = None
    discounted = None

    for xp in original_xpaths:
        try:
            el = card.find_element(By.XPATH, xp)
            if el.is_displayed():
                val = parse_money_to_float(el.text.strip())
                if val:
                    original = val
                    break
        except Exception:
            pass

    candidates = []
    for xp in sale_xpaths:
        try:
            els = card.find_elements(By.XPATH, xp)
            for el in els:
                if not el.is_displayed():
                    continue
                val = parse_money_to_float(el.text.strip())
                if val:
                    candidates.append(val)
        except Exception:
            pass

    if candidates:
        if original:
            leq = [c for c in candidates if c <= original]
            discounted = min(leq) if leq else min(candidates)
        else:
            discounted = min(candidates)

    return original, discounted


def find_discount_label_percent(card):
    # Optional label check (not all themes show % label)
    xpaths = [
        ".//*[contains(.,'%') and (contains(.,'35') or contains(.,'-35'))]",
        ".//*[contains(@class,'badge') and contains(.,'%')]",
        ".//*[contains(@class,'tag') and contains(.,'%')]",
        ".//*[contains(@class,'discount') and contains(.,'%')]",
    ]
    for xp in xpaths:
        try:
            el = card.find_element(By.XPATH, xp)
            if el.is_displayed():
                m = re.search(r"(\d{1,2})\s*%", el.text)
                if m:
                    return int(m.group(1))
        except Exception:
            pass
    return None


def scroll_to_load(driver, steps=4, pause=1.0):
    for _ in range(steps):
        driver.execute_script("window.scrollBy(0, document.body.scrollHeight);")
        time.sleep(pause)


def get_product_cards_from_collection(driver):
    """
    Most reliable method:
    - Find all links that contain /products/
    - Take their nearest reasonable container ancestor as the "card"
    """
    # Wait for at least one product link to exist
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.XPATH, "//a[contains(@href,'/products/')]"))
    )

    product_links = driver.find_elements(By.XPATH, "//a[contains(@href,'/products/')]")
    cards = []

    # For each product link, get a likely card/container ancestor
    for a in product_links:
        try:
            card = a.find_element(
                By.XPATH,
                "./ancestor::*["
                "contains(@class,'card') or contains(@class,'product') or contains(@class,'grid__item') "
                "or contains(@class,'product-card') or contains(@class,'card-wrapper') or self::li"
                "][1]"
            )
            if card.is_displayed():
                cards.append(card)
        except Exception:
            pass

    # Remove duplicates (by internal id)
    unique = []
    seen = set()
    for c in cards:
        try:
            key = c.id
        except Exception:
            key = None
        if key and key not in seen:
            seen.add(key)
            unique.append(c)

    return unique


# ---------------- SETUP ---------------- #
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 20)
actions = ActionChains(driver)

try:
    # ---------------- STEP 1: Launch URL ---------------- #
    driver.get("https://www.diamondchemistry.com/")
    try_close_cookies(driver)

    # ---------------- STEP 2: Try clicking announcement/banner (tight) ---------------- #
    # We restrict to announcement/header areas so we don't match the entire page text
    banner_xpaths = [
        "//*[contains(@class,'announcement') or contains(@id,'announcement') or contains(@class,'header')]"
        "//*[contains(normalize-space(.),'25') and contains(normalize-space(.),'%')][1]",
        "//*[@id='shopify-section-announcement-bar']//*[contains(.,'25') and contains(.,'%')][1]",
    ]

    banner_clicked = False
    for xp in banner_xpaths:
        try:
            banner = WebDriverWait(driver, 6).until(EC.visibility_of_element_located((By.XPATH, xp)))
            # Click nearest link if exists, else click the element
            try:
                link = banner.find_element(By.XPATH, "./ancestor::a[1]")
                safe_click(driver, link)
            except Exception:
                safe_click(driver, banner)

            banner_clicked = True
            break
        except Exception:
            pass

    # If banner is not found/clickable, go directly to collection (your target anyway)
    if not banner_clicked:
        driver.get("https://www.diamondchemistry.com/collections/valentine-s-day")

    # ---------------- STEP 3: Confirm we are on Valentine collection ---------------- #
    WebDriverWait(driver, 15).until(lambda d: "valentine" in d.current_url.lower())
    print("✅ On page:", driver.current_url)

    # ---------------- STEP 4: Load products (scroll helps lazy-load) ---------------- #
    scroll_to_load(driver, steps=4, pause=1.2)

    # Try reading cards
    products = get_product_cards_from_collection(driver)

    # If still low, scroll more and retry
    if len(products) < 3:
        scroll_to_load(driver, steps=6, pause=1.2)
        products = get_product_cards_from_collection(driver)

    if not products:
        # Debug dump: show if any /products/ exist at all
        has_links = len(driver.find_elements(By.XPATH, "//a[contains(@href,'/products/')]"))
        raise TimeoutException(f"No product cards found. Product links found: {has_links}. Theme markup may be different.")

    print(f"🔍 Product cards found: {len(products)}")

    # ---------------- STEP 5: Validate 35% discount ---------------- #
    TARGET_DISCOUNT = 35
    validated = 0

    for idx, card in enumerate(products[:20]):  # scan first 20 cards to get 5 good validations
        if validated >= 5:
            break

        try:
            actions.move_to_element(card).perform()
            time.sleep(0.4)

            original, discounted = get_prices_from_card(card)
            if not original or not discounted:
                print(f"⚠️ [{idx}] Could not read prices. original={original}, discounted={discounted}")
                continue

            calc = round(((original - discounted) / original) * 100)
            label = find_discount_label_percent(card)

            print(f"🧾 [{idx}] OP={original} DP={discounted} Calc={calc}% Label={label}")

            if calc != TARGET_DISCOUNT:
                print(f"❌ [{idx}] Discount mismatch (expected {TARGET_DISCOUNT}%)")
                continue

            # label check only if label exists
            if label is not None and label != TARGET_DISCOUNT:
                print(f"❌ [{idx}] Label mismatch (expected {TARGET_DISCOUNT}%)")
                continue

            print(f"✅ [{idx}] 35% validated")
            validated += 1

        except (StaleElementReferenceException, NoSuchElementException) as e:
            print(f"⚠️ [{idx}] Card changed / missing: {e}")
        except Exception as e:
            print(f"⚠️ [{idx}] Unexpected: {e}")

    print(f"\n✅ Done. Validated {validated} products with {TARGET_DISCOUNT}% discount.")

finally:
    driver.quit()

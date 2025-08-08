import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

csv_cols = {
    "NIT/RFP NO": "ref_no",
    "Name of Work / Subwork / Packages": "title",
    "Estimated Cost": "tender_value",
    "Bid Submission Closing Date & Time": "bid_submission_end_date",
    "EMD Amount": "emd",
    "Bid Opening Date & Time": "bid_open_date"
}

def extract_tenders_from_page(driver):
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "table.dataTable tbody tr")))
    rows = driver.find_elements(By.CSS_SELECTOR, "table.dataTable tbody tr")

    tenders = []
    for idx, row in enumerate(rows, start=1):
        try:
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) < 8:
                print(f"Skipping row {idx}: Not enough columns ({len(cols)})")
                continue
            tenders.append({
                csv_cols["NIT/RFP NO"]: cols[1].text.strip(),
                csv_cols["Name of Work / Subwork / Packages"]: cols[2].text.strip().replace('\n', ' '),
                csv_cols["Estimated Cost"]: cols[4].text.strip(),
                csv_cols["Bid Submission Closing Date & Time"]: cols[6].text.strip(),
                csv_cols["EMD Amount"]: cols[5].text.strip(),
                csv_cols["Bid Opening Date & Time"]: cols[7].text.strip()
            })
        except Exception as e:
            print(f"Error parsing row {idx}: {e}")
    return tenders

def main():
    service = Service("chromedriver.exe")  # or use ChromeDriverManager as preferred
    options = Options()
    # options.add_argument("--headless")  # Uncomment for headless mode
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(service=service, options=options)
    wait = WebDriverWait(driver, 15)

    try:
        driver.get("https://etender.cpwd.gov.in/")
        wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "New Tenders"))).click()
        wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "All"))).click()

        all_tenders = []
        current_page = 1

        while len(all_tenders) < 20:
            print(f"Scraping page {current_page}...")
            tenders = extract_tenders_from_page(driver)
            if not tenders:
                print(f"No tenders found on page {current_page}. Ending scrape.")
                break
            all_tenders.extend(tenders)

            if len(all_tenders) >= 20:
                break

            current_page += 1
            try:
                next_page = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, str(current_page))))
                next_page.click()
                time.sleep(2)  # Allow page to load
            except Exception as e:
                print(f"No more pages available after page {current_page - 1}: {e}")
                break

        all_tenders = all_tenders[:20]

        df = pd.DataFrame(all_tenders)
        csv_file = "cpwd_tenders.csv"
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')

        print(f"\nFinished scraping {len(all_tenders)} tenders. Saved to '{csv_file}'.")

    except Exception as e:
        print(f"Fatal error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()

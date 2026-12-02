from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)

driver.get("https://www.myscheme.gov.in/")

time.sleep(6)

# Scroll to load content
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
time.sleep(5)

# Get full page text
body = driver.find_element(By.TAG_NAME, "body").text

print(body[:2000])  # debug

driver.quit()
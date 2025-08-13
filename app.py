from flask import Flask, render_template, request
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import re

app = Flask(__name__)

def connect_to_google_sheets():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
    client = gspread.authorize(creds)
    sheet = client.open('test-project').sheet1
    return sheet


def get_sponsors_from_whatsapp(group_name):
    driver = webdriver.Chrome()  
    driver.get('https://web.whatsapp.com')

    input("Отсканируй QR-код")
    try:
        search_box = driver.find_element(By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='3']")
        search_box.send_keys(group_name)  
        time.sleep(2)
        search_box.send_keys(Keys.RETURN)  
        time.sleep(3)

        messages = driver.find_elements(By.CSS_SELECTOR, "span.selectable-text")
        sponsors = []
        for message in messages:
            text = message.text.strip()
            if not re.search(r"\+[\d\s]+", text) and len(text.split()) > 1:
                sponsors.append(text)

        driver.quit()

        return sponsors
    except Exception as e:
        print(f"Ошибка при получении спонсоров из WhatsApp: {e}")
        driver.quit()
        return []


def check_sponsors_in_sheet(sponsors, sheet):
    existing_sponsors = sheet.get_all_records()  
    try:
        existing_sponsors_names = [sponsor['Name'].strip().lower() for sponsor in existing_sponsors]
    except KeyError as e:
        print(f"Ошибка: столбец '{e.args[0]}' не найден в таблице.")
        return []

    new_sponsors = [sponsor for sponsor in sponsors if sponsor.lower().strip() not in existing_sponsors_names]
    return new_sponsors

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        group_name = request.form['group_name']
        sheet = connect_to_google_sheets()  
        sponsors = get_sponsors_from_whatsapp(group_name)
        
        if sponsors:
            new_sponsors = check_sponsors_in_sheet(sponsors, sheet)
            return render_template('index.html', sponsors=sponsors, new_sponsors=new_sponsors)
        else:
            return render_template('index.html', error="Не удалось найти спонсоров в группе.")
    
    return render_template('index.html')

if __name__ == "__main__":
    app.run(debug=True, port=5001)

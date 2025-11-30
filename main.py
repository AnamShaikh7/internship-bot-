import requests
from bs4 import BeautifulSoup
from datetime import datetime
import json
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from twilio.rest import Client
import os

TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_AUTH = os.getenv("TWILIO_AUTH")
WHATSAPP_FROM = os.getenv("WHATSAPP_FROM")
WHATSAPP_TO = os.getenv("WHATSAPP_TO")
GOOGLE_CREDS = os.getenv("GOOGLE_CREDS")

creds_dict = json.loads(GOOGLE_CREDS)

scope = ["https://spreadsheets.google.com/feeds",
         "https://www.googleapis.com/auth/drive"]

creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
gc = gspread.authorize(creds)
sheet = gc.open("Internship_Automation_Mumbai").sheet1

def scrape_internshala():
    url = "https://internshala.com/internships/non_technical-internship-in-mumbai"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(r.text, "html.parser")
    titles = soup.select(".profile")
    companies = soup.select(".company_name")
    stipends = soup.select(".stipend")
    links = soup.select("a.view_detail_button")
    results = []
    for t, c, s, l in zip(titles, companies, stipends, links):
        stipend_text = s.text.strip().replace("₹", "").replace(",", "")
        try:
            stipend_val = int(stipend_text.split("/")[0])
        except:
            stipend_val = 0
        if stipend_val >= 15000:
            results.append({
                "Company": c.text.strip(),
                "Role": t.text.strip(),
                "Stipend": stipend_val,
                "Location": "Mumbai",
                "Link": "https://internshala.com" + l["href"],
                "Source": "Internshala"
            })
    return results

def scrape_linkedin():
    url = "https://www.linkedin.com/jobs/search/?keywords=internship&location=Mumbai"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(r.text, "html.parser")
    roles = soup.select("h3.base-search-card__title")
    companies = soup.select("h4.base-search-card__subtitle")
    links = soup.select("a.base-card__full-link")
    results = []
    for r1, c1, l in zip(roles, companies, links):
        results.append({
            "Company": c1.text.strip(),
            "Role": r1.text.strip(),
            "Stipend": "N/A",
            "Location": "Mumbai",
            "Link": l["href"],
            "Source": "LinkedIn"
        })
    return results

def send_whatsapp(message):
    try:
        client = Client(TWILIO_SID, TWILIO_AUTH)
        client.messages.create(
            body=message,
            from_=WHATSAPP_FROM,
            to=WHATSAPP_TO
        )
        print("WhatsApp sent!")
    except Exception as e:
        print("WhatsApp error:", e)

def main():
    data_i = scrape_internshala()
    data_l = scrape_linkedin()
    all_data = data_i + data_l
    summary = f"📢 *Internship Summary ({len(all_data)} new roles)*\n\n"
    for d in all_data:
        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            d["Company"],
            d["Role"],
            d["Stipend"],
            d["Location"],
            d["Link"],
            d["Source"]
        ]
        sheet.append_row(row)
        summary += (
            f"🔹 *{d['Role']}* at *{d['Company']}*\n"
            f"Stipend: {d['Stipend']}\n"
            f"Apply: {d['Link']}\n\n"
        )
    send_whatsapp(summary)

if __name__ == "__main__":
    main()

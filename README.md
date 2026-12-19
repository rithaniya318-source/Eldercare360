# ElderCare 360

A Streamlit-based medicine schedule organizer prototype for older adults and caregivers.

## Features
- Dashboard with total, taken, and pending medicines
- Add, view, mark as taken, and delete medicine schedules
- Duplicate medicine-name warning
- Optional prescription image OCR using Tesseract
- Optional Tamil text-to-speech sample reminder using gTTS
- In-app caregiver notes and activity messages
- SQLite database (`medicine.db`) created automatically

## Setup

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Open the local URL shown in the terminal (usually http://localhost:8501).

## OCR setup
The scanner uses `pytesseract`, which also requires the separate Tesseract OCR application to be installed on your computer. If Tesseract is not installed or not on PATH, the rest of the app will still work.

## Notes and limitations
- The app shows due schedules while it is open; it does not send background mobile notifications, SMS, or emails.
- Caregiver messages are stored inside the app; they are not sent externally.
- Tamil voice generation uses gTTS and requires an internet connection.
- OCR output can be inaccurate. Always verify medicine names and dosage with the original prescription or a qualified professional.
- This is a project prototype, not a medical device or a substitute for professional medical advice.

## GitHub upload
Create a new GitHub repository, then upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore`. Do not upload `medicine.db` because it may contain personal data and is generated automatically.
## Technologies Used
- Python
- Streamlit
- SQLite
- Tesseract OCR
- gTTS (Text-to-Speech)
- Pillow

## Project Objective
To help elderly people manage their medicines safely through a simple digital platform with medicine scheduling, reminders and caregiver support.

## Future Improvements
- Advanced medicine reminders
- Improved prescription scanning
- Caregiver notifications
- Medicine interaction alerts
-
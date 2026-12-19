import streamlit as st
import sqlite3
from datetime import datetime, date
from pathlib import Path
import io

# Optional features: the app still runs if these packages are unavailable.
try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

try:
    from PIL import Image
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "medicine.db"

st.set_page_config(
    page_title="ElderCare 360",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- DATABASE ----------
def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT '',
                medicine TEXT NOT NULL,
                dosage TEXT NOT NULL,
                time TEXT NOT NULL,
                taken INTEGER NOT NULL DEFAULT 0,
                taken_date TEXT
            )
        """)
        # Add columns safely when opening an older version of the database.
        cur.execute("PRAGMA table_info(medicines)")
        columns = [row[1] for row in cur.fetchall()]
        if "taken" not in columns:
            cur.execute("ALTER TABLE medicines ADD COLUMN taken INTEGER NOT NULL DEFAULT 0")
        if "taken_date" not in columns:
            cur.execute("ALTER TABLE medicines ADD COLUMN taken_date TEXT")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS caregiver_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

def fetch_medicines():
    today = date.today().isoformat()
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, name, medicine, dosage, time,
                   CASE WHEN taken_date = ? THEN 1 ELSE 0 END AS taken_today
            FROM medicines
            ORDER BY time
        """, (today,)).fetchall()
    return rows

def add_medicine(person_name, medicine, dosage, med_time):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO medicines (name, medicine, dosage, time, taken, taken_date) VALUES (?, ?, ?, ?, 0, NULL)",
            (person_name.strip(), medicine.strip(), dosage.strip(), med_time)
        )
        conn.commit()

def mark_taken(medicine_id):
    today = date.today().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE medicines SET taken = 1, taken_date = ? WHERE id = ?",
            (today, medicine_id)
        )
        conn.execute(
            "INSERT INTO caregiver_notifications (message, created_at) VALUES (?, ?)",
            ("Medicine marked as taken.", datetime.now().strftime("%d-%m-%Y %I:%M %p"))
        )
        conn.commit()

def delete_medicine(medicine_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM medicines WHERE id = ?", (medicine_id,))
        conn.commit()

def add_notification(message):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO caregiver_notifications (message, created_at) VALUES (?, ?)",
            (message, datetime.now().strftime("%d-%m-%Y %I:%M %p"))
        )
        conn.commit()

def fetch_notifications():
    with get_connection() as conn:
        return conn.execute(
            "SELECT message, created_at FROM caregiver_notifications ORDER BY id DESC LIMIT 20"
        ).fetchall()

init_db()

# ---------- SIDEBAR ----------
st.sidebar.title("💊 ElderCare 360")
st.sidebar.caption("Your Personal Medicine Companion")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Medicine", "Medicine Scanner", "Caregiver Center", "About"]
)
st.sidebar.divider()
st.sidebar.caption(f"Today: {date.today().strftime('%d %B %Y')}")

st.title("💊 ElderCare 360")
st.caption("Manage medicines safely and easily.")

medicines = fetch_medicines()
total = len(medicines)
taken_count = sum(1 for row in medicines if row[5] == 1)
pending_count = total - taken_count

# ---------- DASHBOARD ----------
if page == "Dashboard":
    st.subheader("Today's Overview")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Medicines", total)
    c2.metric("Taken", taken_count)
    c3.metric("Pending", pending_count)

    progress = taken_count / total if total else 0
    st.progress(progress, text=f"Daily progress: {int(progress * 100)}%")

    now = datetime.now().strftime("%H:%M")
    due_rows = [row for row in medicines if row[5] == 0 and row[4] <= now]
    if due_rows:
        st.warning("Some medicine schedules are due. Please check the list below.")
        for row in due_rows:
            st.write(f"**{row[2]}** — {row[3]} (scheduled at {row[4]})")
    else:
        st.info("No scheduled medicines are currently due.")

    st.subheader("Medicine Schedule")
    if not medicines:
        st.info("No medicines added yet. Open **Add Medicine** to create your first schedule.")
    else:
        for row in medicines:
            med_id, person, med_name, dosage, med_time, is_taken = row
            with st.container(border=True):
                left, middle, right = st.columns([3, 2, 1])
                with left:
                    st.markdown(f"**{med_name}**")
                    st.caption(f"For: {person or 'User'}")
                with middle:
                    st.write(f"Dosage: {dosage}")
                    st.write(f"Time: {med_time}")
                with right:
                    if is_taken:
                        st.success("Taken ✓")
                    elif st.button("Mark Taken", key=f"taken_{med_id}"):
                        mark_taken(med_id)
                        st.rerun()
                    if st.button("Delete", key=f"delete_{med_id}"):
                        delete_medicine(med_id)
                        st.rerun()

# ---------- ADD MEDICINE ----------
elif page == "Add Medicine":
    st.subheader("Add a Medicine Schedule")
    with st.form("add_medicine_form", clear_on_submit=True):
        person_name = st.text_input("Patient name (optional)")
        medicine_name = st.text_input("Medicine name", placeholder="e.g. Paracetamol")
        dosage = st.text_input("Dosage", placeholder="e.g. 1 tablet")
        med_time = st.time_input("Medicine time", value=datetime.strptime("08:00", "%H:%M").time())
        submitted = st.form_submit_button("Save Medicine", type="primary")

        if submitted:
            if not medicine_name.strip() or not dosage.strip():
                st.error("Please enter both medicine name and dosage.")
            else:
                duplicate = any(
                    row[2].strip().casefold() == medicine_name.strip().casefold()
                    for row in medicines
                )
                add_medicine(person_name, medicine_name, dosage, med_time.strftime("%H:%M"))
                if duplicate:
                    add_notification(f"Duplicate medicine name added: {medicine_name}")
                    st.warning("A medicine with this name already exists. Please verify the schedule.")
                else:
                    st.success("Medicine schedule saved successfully.")
                st.rerun()

    st.caption("Reminder status is shown in the dashboard while this app is open. This version does not send background phone notifications.")

# ---------- MEDICINE SCANNER ----------
elif page == "Medicine Scanner":
    st.subheader("Prescription / Medicine Label Scanner")
    st.write("Upload a clear image to extract text using OCR.")
    uploaded_file = st.file_uploader("Upload prescription image", type=["png", "jpg", "jpeg"])

    if uploaded_file:
        st.image(uploaded_file, caption="Uploaded image", use_container_width=True)
        if OCR_AVAILABLE:
            if st.button("Extract Text", type="primary"):
                try:
                    image = Image.open(uploaded_file)
                    extracted_text = pytesseract.image_to_string(image)
                    if extracted_text.strip():
                        st.text_area("Extracted text", extracted_text, height=220)
                        st.warning("Please verify all extracted medicine names and dosages with the original prescription or a pharmacist. OCR can make mistakes.")
                    else:
                        st.info("No readable text found. Try a brighter, sharper image.")
                except Exception as error:
                    st.error(f"OCR could not process this image: {error}")
                    st.caption("Make sure the Tesseract OCR application is installed on your computer.")
        else:
            st.warning("Scanner dependencies are not installed. Install Pillow and pytesseract, and install the Tesseract OCR application separately.")
    else:
        st.info("Choose a prescription image to begin.")

# ---------- CAREGIVER CENTER ----------
elif page == "Caregiver Center":
    st.subheader("Caregiver Notification Center")
    st.write("This page stores simple in-app activity messages.")
    notifications = fetch_notifications()
    if notifications:
        for message, created_at in notifications:
            with st.container(border=True):
                st.write(message)
                st.caption(created_at)
    else:
        st.info("No notifications yet.")

    st.divider()
    caregiver_message = st.text_input("Add a caregiver note")
    if st.button("Save Note"):
        if caregiver_message.strip():
            add_notification(caregiver_message.strip())
            st.success("Note saved.")
            st.rerun()
        else:
            st.error("Enter a note before saving.")

# ---------- ABOUT ----------
elif page == "About":
    st.subheader("About ElderCare 360")
    st.write(
        "ElderCare 360 is a medicine schedule management prototype designed "
        "to help older adults and caregivers organize daily medicines."
    )
    st.markdown("""
    **Main features**
    - Daily medicine dashboard and progress
    - Add, view, mark as taken, and delete medicine schedules
    - Duplicate medicine-name warning
    - Prescription text extraction (optional OCR)
    - Tamil text-to-speech support (optional)
    - In-app caregiver activity notes
    """)
    st.info("This app is an organizer, not a medical decision tool. It does not recommend medicines or dosages. Always follow a qualified healthcare professional's instructions.")

# ---------- OPTIONAL TAMIL VOICE ----------
st.sidebar.divider()
st.sidebar.subheader("Tamil Voice Assistant")
if st.sidebar.button("Play a sample reminder"):
    if GTTS_AVAILABLE:
        try:
            audio_buffer = io.BytesIO()
            gTTS(text="வணக்கம். உங்கள் மருந்தை எடுத்துக்கொள்ள வேண்டிய நேரம்.", lang="ta").write_to_fp(audio_buffer)
            st.sidebar.audio(audio_buffer.getvalue(), format="audio/mp3")
        except Exception as error:
            st.sidebar.error(f"Voice generation failed: {error}")
    else:
        st.sidebar.info("Install gTTS using: pip install gTTS")

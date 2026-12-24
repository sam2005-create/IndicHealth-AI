# IndicHealth AI

A web health assistant for rural India. You ask a question by typing or speaking, in English, Hindi, Bengali or Odia, and it replies in the same language and can read the answer aloud.

**A team project by Asmita Pal, Rupsa Sarkar, Shreya Kaushik and Samarth Srivastava.** We are building it together as our final-year major project at KIIT (Electronics and Computer Science Engineering). [Who did what](#team)

It is a student prototype, not a medical device. The doctors and clinics in it are sample data, and it does not replace a doctor.

![Dashboard](docs/dashboard.png)

## What it does

- **AI chat.** Your saved age, allergies and medical history go into the Gemini prompt with your question, so someone allergic to penicillin isn't given the same answer as everyone else.
- **Symptom check.** Fixed rules, no AI. Chest pain or trouble breathing is flagged as an emergency first.
- **Prescription scanner.** Upload a photo and Gemini lists the medicines. If it can't read the photo, it says so.
- **Medicine guide.** 500 medicines with uses, dosage, side effects and precautions.
- **Nearby clinics.** Sorted by straight-line distance using the Haversine formula.
- **Bookings and reminders.** Demo OPD bookings and a daily pill schedule.

## How it works

```
Browser (HTML, CSS, JavaScript, Web Speech API)
        |  JSON + JWT
FastAPI backend
        |-- SQLAlchemy --> SQLite (or MySQL)
        |-- rules -------> symptom check
        |-- httpx -------> Gemini API (chat, prescription photos)
```

The symptom check stays out of the AI on purpose. A model can phrase the same warning differently each time, and an emergency alert has to be predictable.

## Run it

You need Python 3.10 or newer.

```bash
git clone https://github.com/sam2005-create/IndicHealth-AI.git
cd IndicHealth-AI
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload
```

Open http://localhost:8000 and create an account. The API docs are at http://localhost:8000/docs.

Add a Gemini key to `.env` for live chat and prescription scans. Without one, chat falls back to a fixed reply and the scanner tells you it isn't set up. Set `SECRET_KEY` too, or everyone is logged out when the server restarts.

## Tests

```bash
python run_tests.py
```

There are 27 tests. They use a temporary database and a fake Gemini, so they run offline and cost nothing. They cover login, profiles, bookings, reminders, clinic search, the scanner's failure cases and access control, such as one user trying to open another user's reminder.

## Security

- Passwords are hashed with bcrypt, and private routes need a JWT that expires after 24 hours.
- There is no default JWT secret in the code.
- Only the origins listed in `CORS_ORIGINS` can call the API from a browser.
- Server errors are logged, not shown to the user.
- Text from users and the AI is escaped in chat, scans and reminders.

## Known gaps

- The offline chat reply is general fever advice, except for emergency symptoms.
- The dashboard runs its own copy of the symptom rules and clinic list. The backend versions exist but the page doesn't call them yet.
- Bookings and reminders are saved, but the page doesn't load them back after a refresh.
- There is no phone OTP, password reset or login rate limit.
- The date on the dashboard is fixed text, and some labels call the sample doctors and clinics "verified".
- Red-flag words are only matched in English.
- No doctor has reviewed the rules or the medicine data.

## Team

The four of us built this together, supervised by Prof. S. K. Sabut.

| Member | Worked on |
|---|---|
| Asmita Pal | Backend, database, login, symptom rules |
| Rupsa Sarkar | Gemini chat, prompts, prescription reading |
| Shreya Kaushik | Web page, languages, voice |
| Samarth Srivastava | Testing, security review and fixes, clinic distance search, GitHub |

The first version is in [Shreya's repo](https://github.com/Shreyaaaaaak/IndicHealth-AI). Its commits are kept in this one.

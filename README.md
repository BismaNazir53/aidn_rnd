# <center>AIDN</center>

**AIDN** is a WhatsApp-based medical chatbot that allows users to:

* Upload their blood reports for deep analysis
* Ask health-related questions
* Maintain and track their health goals

---

## 🧠 Features

* Functional medicine–based blood report analysis
* Natural language health Q\&A powered by OpenAI
* Health goals tracking and daily tips
* Admin dashboard for monitoring user activity

---

## 🗂️ Project Structure

```
.
├── cron_jobs/              # Scheduled jobs for patient alerts
├── features/               # Business logic for Twilio & OpenAI integration
├── frontend/               # REST APIs for admin dashboard
├── models/                 # Pydantic models for API & MongoDB schemas
├── router/                 # FastAPI route handlers
├── static/                 # Public files including admin dashboard frontend
├── utils/                  # Common utility functions
├── config.py               # Project configuration and credentials
├── db.py                   # MongoDB connection setup
├── logging_config.py       # Logging configuration
├── main.py                 # Entry point of the application
├── Procfile                # Heroku app start command
└── requirements.txt        # Python dependencies
```

---

## 📁 File/Folder Descriptions

| File/Folder         | Description                                                               |
| ------------------- | ------------------------------------------------------------------------- |
| `cron_jobs/`        | Contains standalone modules for patient alerts (run via cron jobs).       |
| `features/`         | Core business logic for integrating with Twilio and OpenAI.               |
| `frontend/`         | Contains REST APIs for the admin dashboard.                               |
| `models/`           | Pydantic models for request/response validation and MongoDB schemas.      |
| `static/`           | Public-facing static files, including admin dashboard UI.                 |
| `utils/`            | Utility functions used across the project.                                |
| `config.py`         | Centralized configuration (credentials, constants, environment settings). |
| `db.py`             | MongoDB client setup and connection logic.                                |
| `logging_config.py` | Logging standards and formatting.                                         |
| `main.py`           | The main FastAPI app entry point.                                         |
| `Procfile`          | Defines how to run the app on Heroku.                                     |
| `requirements.txt`  | Lists all Python packages required by the project.                        |

---

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/Ask-AIDN/One5Health.git
cd one5health
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  
# On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the root directory with:

```
MONGODB_URI=your_mongodb_uri
MONGODB_DB_NAME=your_mongodb_db_name
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+1234567890
OPENAI_API_KEY=your_openai_api_key
AWS_ACCESS_KEY_ID=your_aws_access_id
AWS_SECRET_ACCESS_KEY=your_aws_access_key
AWS_DEFAULT_REGION=your_aws_working_default_region
```

### 5. Run the App Locally

```bash
uvicorn main:app --reload
```

App will be available at: `http://localhost:8000`

---

## 🚀 Deployment on Heroku

### 1. Login and Create a Heroku App

```bash
heroku login
heroku create aidn-chatbot
```

### 2. Set Config Vars

```bash
heroku config:set MONGO_URI=...
heroku config:set OPENAI_API_KEY=...
heroku config:set TWILIO_ACCOUNT_SID=...
...
```

### 3. Push Code to Heroku

```bash
git push heroku main
```

### 4. Scale the Web Dyno

```bash
heroku ps:scale web=1
```

Your app will now be live.


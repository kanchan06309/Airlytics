# ✈️ Airlytics
### India's Airfare Price Intelligence Platform

**Turning airfare data into meaningful insights.**

Airlytics is a data-driven airfare intelligence platform designed to analyse flight price movements across India. It combines flight information, airfare observations, historical price analysis and Consumer Price Index (CPI) insights through an interactive analytics dashboard.

The project aims to explore how airfare fluctuations can be monitored systematically and how structured airfare data can support statistical analysis and CPI-related research.

---

## 📌 Problem Statement

**Smart India Hackathon – Problem Statement #56**

**Organization:** Ministry of Statistics and Programme Implementation (MoSPI)

Airfare prices fluctuate frequently due to demand, seasonality, route popularity, airline pricing strategies and booking periods.

However, systematically monitoring these variations and understanding their contribution to overall transportation inflation presents a significant data-analysis challenge.

Airlytics aims to address this challenge by developing a platform that collects, organizes and analyses airfare-related information to identify price movements and generate meaningful insights.

---

## 🎯 Project Objectives

- Collect flight and airfare information from aviation data providers.
- Analyse airfare variations across airlines and domestic routes.
- Maintain historical airfare observations.
- Calculate route-wise and overall Airfare Price Indices.
- Visualize flight routes and aviation information on an interactive map.
- Integrate official MoSPI CPI observations.
- Compare Airlytics airfare trends with published CPI airfare trends.
- Provide an interactive dashboard for exploring aviation and economic data.

---

## ✨ Key Features

### 1. Interactive Landing Page
- Modern travel-inspired interface.
- Introduction to the Airlytics platform.
- Navigation to the application dashboard.

### 2. User Authentication
- User registration and login.
- Protected dashboard access.
- Token-based authentication.

### 3. Flight Data Integration
- Aviationstack API integration for aviation information.
- Airline and airport information.
- Flight status and related information.
- Ignav API integration for airfare searches.

### 4. Interactive India Map
- Visualization of Indian airports.
- Flight route representation.
- Airport and route exploration.
- Aircraft information when available through the connected API.

### 5. Airfare Analytics
- Airline-wise fare comparison.
- Route-wise price analysis.
- Average, minimum and maximum fare calculations.
- Historical airfare observations.
- Price movement visualizations.

### 6. Airfare Price Index

Airlytics uses collected airfare observations to explore price movements over time.

The basic route-level price relative is:

**Route Price Index**

\[
I_t = \frac{P_t}{P_0}\times100
\]

Where:

- \(P_t\) = Current-period average airfare.
- \(P_0\) = Base-period average airfare.

The overall index can be calculated using route weights:

\[
I = \frac{\sum_i w_i I_i}{\sum_i w_i}
\]

Where:

- \(I_i\) = Price index for route \(i\).
- \(w_i\) = Weight assigned to route \(i\).

The methodology and weights need to be validated before the result can be considered a representative statistical index.

### 7. MoSPI CPI Integration

Airlytics incorporates official CPI observations published by the Ministry of Statistics and Programme Implementation.

Current integration includes:

- Importing MoSPI CPI data through CSV.
- Storing monthly CPI observations.
- Preserving item classifications and codes.
- Analysing monthly airfare CPI movements.
- Visualizing historical CPI trends.
- Comparing Airlytics airfare movements with published CPI observations.

**CPI data currently integrated:** Passenger transport by air – Domestic.

The current imported dataset contains 22 observations covering January 2025 to October 2026.

Official expenditure weights are required before calculating a defensible CPI contribution. Airlytics does not claim to calculate India's official CPI.

---

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| Authentication | JWT |
| Aviation Data | Aviationstack API |
| Airfare Data | Ignav API |
| CPI Data | Official MoSPI datasets |
| Data Visualization | Recharts |
| Interactive Maps | Leaflet |
| API Testing | Swagger UI |
| Version Control | Git, GitHub |

---

## 🏗️ System Architecture

```text
                  AIRLYTICS
                      |
                React Frontend
                      |
                FastAPI Backend
                      |
        +-------------+-------------+
        |             |             |
   Aviationstack    Ignav       MoSPI CPI
        |             |             |
   Flight Data    Fare Data    CPI Data
        |             |             |
        +-------------+-------------+
                      |
                  Database
                      |
               Analytics Engine
                      |
       +--------------+--------------+
       |              |              |
    Flight Map    Airfare Index   CPI Analysis
       |              |              |
       +--------------+--------------+
                      |
               Interactive Dashboard
```

---

## 📂 Project Structure

```text
Airlytics/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── data/
│   │   │   └── mospi/
│   │   ├── main.py
│   │   └── ...
│   │
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
│
└── README.md
```

*The structure above represents the main project organization; individual files may vary by version.*

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure you have installed:

- Python 3.10+
- Node.js and npm
- Git
- VS Code (recommended)

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

```bash
cd Airlytics
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the backend directory.

```env
AIRLYTICS_SECRET_KEY=your_generated_secret_key

IGNAV_API_KEY=your_ignav_api_key

AVIATIONSTACK_API_KEY=your_aviationstack_api_key

DATABASE_URL=sqlite:///./airlytics.db
```

Replace the placeholder values with your own credentials.

**Security:** Never commit your `.env` file or expose API credentials in frontend code.

### 4. Start the Backend

```bash
uvicorn app.main:app --reload
```

Backend:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 5. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

---

## 📊 Data Sources

### Aviationstack

Used for aviation-related information, including flight status, airline information and airport information, depending on API plan availability.

Website: https://aviationstack.com/

### Ignav

Used for flight fare searches and related itinerary information.

Website: https://ignav.com/

### Ministry of Statistics and Programme Implementation (MoSPI)

Official source for Consumer Price Index observations.

Website: https://mospi.gov.in/

CPI Data Portal:

https://esankhyiki.mospi.gov.in/

---

## 📈 Current Implementation Status

| Feature | Status |
|---|---|
| Landing page | Implemented |
| User authentication | Implemented |
| Dashboard | Implemented |
| Aviationstack integration | Integrated |
| Ignav integration | Integrated |
| Airport visualization | Implemented |
| Interactive map | Implemented |
| Airfare observations | Implemented |
| Airfare Price Index | Implemented |
| MoSPI CPI CSV import | Implemented |
| Historical CPI visualization | Implemented |
| Official CPI expenditure weight integration | Pending |
| Automated scheduled fare collection | Planned |

---

## 🚀 Future Enhancements

- Automated periodic airfare collection.
- Expanded coverage of Indian domestic routes.
- Long-term historical airfare database.
- Improved route and airline sampling methodology.
- Validated route-weighted Airfare Price Index.
- Official CPI expenditure weight integration.
- Airfare contribution analysis using appropriate CPI methodology.
- Price anomaly detection.
- Advanced statistical analysis.
- Downloadable analytical reports.
- Improved data-quality monitoring.

---

## ⚠️ Important Disclaimer

Airlytics is an independent academic and hackathon project developed for research, experimentation and demonstration.

- Flight and airfare API availability depends on the respective provider's subscription and usage limits.
- Cached or previously collected data may be used during development and demonstrations.
- Airfare observations are not automatically representative of all tickets sold in India.
- Published MoSPI CPI data is distinguished from Airlytics-calculated airfare indices.
- Any estimated CPI contribution requires appropriate official expenditure weights and a documented statistical methodology.
- Airlytics is not an official MoSPI platform and does not publish India's official Consumer Price Index.

---

## 👩‍💻 Developed For

**Smart India Hackathon**

Problem Statement #56  
Ministry of Statistics and Programme Implementation (MoSPI)

### Airlytics
**Making airfare data more transparent, structured and meaningful.**
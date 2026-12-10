# Link Shortener with Analytics

A full-stack URL shortener that converts long URLs into short, shareable links and provides analytics to track link activity.

## Features

- Create short links from long URLs.
- Generate random short codes or choose custom codes.
- Redirect short links to their original URLs.
- View all created links and their total clicks.
- Track daily clicks through an analytics chart.
- Filter analytics by 7-day, 14-day, and 30-day periods.
- Process click events using background batch processing.
- Retrieve webpage titles and descriptions.
- Generate readable titles and summaries using a locally running AI model.
- Fall back to webpage metadata when AI processing fails or times out.

## Tech Stack

- **Frontend:** React, JavaScript, Tailwind CSS, Vite
- **Backend:** Python, FastAPI
- **Database:** SQLite
- **AI:** Ollama, Gemma 3

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Node.js and npm
- Git

### Installation

**1. Clone the repository**

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd link-shortener
```

**2. Start the application**

From the project root, run:

```bash
python run.py
```

The startup script handles the environment setup, dependency installation, frontend build, database initialization and application startup.

Once the server starts, open:

```text
http://localhost:8000
```

The first run requires an internet connection to install dependencies and build the frontend.

## Local AI Setup (Optional)

The application uses Ollama with Gemma 3 for local AI-based title and summary generation.

**1. Install Ollama**

Download it from https://ollama.com/

**2. Download the model**

```bash
ollama pull gemma3:4b
```

**3. Run the model**

```bash
ollama run gemma3:4b
```

Keep Ollama running while using the application.

The application communicates with Ollama through its local API. No external AI API key is required.

AI processing runs in the background. If the model is unavailable, takes too long, or returns an invalid response, the application falls back to the webpage's existing title and description.

## Project Structure

```text
link-shortener/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   ├── db.py
│   │   ├── clicks.py
│   │   └── metadata.py
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   └── src/
│       └── components/
├── run.py
├── .env.example
├── .gitignore
└── README.md
```

## Design Decisions

- **SQLite:** Used as a lightweight database for storing links and click analytics.
- **Unique short codes:** Random Base62 code generation combined with database uniqueness constraints prevents duplicate codes.
- **Modular architecture:** Routes, business logic, database operations, click tracking, and metadata processing are separated.
- **Batched click tracking:** Click events are collected and written to the database in batches to reduce database operations.
- **Background processing:** Metadata enrichment runs separately from link creation.
- **Fallback mechanism:** Webpage metadata is used when AI processing fails or times out.

## Scalability

To support significantly higher traffic, the application could be improved in the following ways:

1. **PostgreSQL:** Replace SQLite to support greater concurrent database activity.
2. **Redis:** Use shared caching for frequently accessed short links.
3. **Message Queue:** Use a durable message queue to process click events and background tasks reliably.
4. **Load Balancing:** Distribute incoming requests across multiple backend servers.
5. **Database Optimization:** Add indexes and optimize frequently used queries.
6. **Monitoring:** Track application performance, errors, and response times.

These are proposed improvements for a larger deployment, not features currently implemented.

## Future Improvements

- User authentication and personalized link management.
- More detailed analytics, including device and geographical information.
- Reliable persistent click-event processing.
- Faster and more reliable AI metadata generation.
- Automated unit and integration testing.
- Production deployment with scalable infrastructure.

## Limitations

- AI metadata generation depends on the availability and response time of the local Ollama model.
- Click events are temporarily stored in memory before being written in batches. An unexpected application shutdown may result in the loss of unflushed events.
- The current setup is intended for local development and has not been optimized for production-scale traffic.

# Margaret: care conversation practice

A voice prototype where a care student practises helping Margaret, a fictional 82-year-old resident with mild memory loss who is reluctant to have a shower.

This is a training simulation, not clinical advice. No real student or resident data is used.

## Conversation Screen 

![Conversation screen](app/static/care_conversation_dashboard.png)

## Feedback screen

![Feedback screen](app/static/feedback.png)

## System Design Architecture

![System Design Architecture](app/static/Margaret%20Voice%20Care%20Training%20Flowchart.png)

## Features

- Voice input and voice reply
- Margaret stays in character and remembers the conversation
- Her trust rises with a patient approach and falls with a rushed or forceful one
- The role play pauses if the student appears distressed, and directs them to a trainer
- Feedback on communication, consent and dignity, with quotes checked against the transcript
- Estimated cost per session

## Tech stack

| Part | Choice |
|---|---|
| Backend | Python, FastAPI |
| Speech-to-text | Gnani Prisma |
| Text-to-speech | Gnani Timbre |
| Language model | Groq, `openai/gpt-oss-20b` |
| Frontend | HTML, CSS, JavaScript |

## How it works

```mermaid
flowchart LR
    A[Student speaks] --> B[Speech to text]
    B --> C{Distress keywords?}
    C -- Yes --> D[Pause and see a trainer]
    C -- No --> E[Groq reply and approach label]
    E -- Distress --> D
    E --> F[Trust limits in code]
    F --> G[Text to speech]
    D --> G
```

The server is stateless. The browser holds the conversation and sends it with each turn.

## Setup (Windows CMD)

```cmd
git clone https://github.com/Ruturaj-007/margareta-asn.git
cd margareta-asn
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
type nul > .env
notepad .env
```

Add your keys to `.env`:

```
GNANI_API_KEY=your_gnani_key_here
GROQ_API_KEY=your_groq_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Start the server and open `http://127.0.0.1:8000` in Chrome:

```cmd
uvicorn app.main:app --reload
```

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/start` | Margaret's opening line |
| POST | `/api/turn` | One spoken turn |
| POST | `/api/feedback` | Feedback and cost estimate |
| GET | `/health` | Health check |

## Project structure

```
app/
  main.py                  application entry point
  exceptions.py            error classes
  exception_handlers.py    error responses
  schemas.py               request and response models
  routes/margaret.py       API endpoints
  services/
    gnani.py               speech services
    llm.py                 Groq client
    margaret.py            character, trust and safety
    feedback.py            feedback and cost
  static/                  web page and images
```

## Limitations

- Reads text only, so tone of voice is not assessed
- Approach labels and distress detection can be wrong
- Not reviewed by a care trainer or tested with students
- Turn by turn, not real-time
- Audio and text are processed by Gnani and Groq under their own policies
- Cost figures are estimates from list prices, excluding GST and hosting

Margaret's portrait is AI-generated and does not depict a real person.
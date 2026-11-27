# Campus Customs Shop + Chatbot (MGT 409 · Homework 4)

A shopping website for Campus Customs (Yale apparel) with an AI shopping assistant.

- **Frontend:** React + Vite + TypeScript (`frontend/`)
- **Backend:** FastAPI (`backend/main.py`) with customer accounts and a PydanticAI agent
  (`backend/agent.py`, `backend/tools.py`, `backend/models.py`, `backend/prompts/prompt.md`)
- **AI model:** `gpt-6-luna`, called directly through OpenAI with your own `OPENAI_API_KEY`
- **Data:** the course database `data/campus_customs.db` and product photos in `data/products/`
  (**not** included in this repository; see step 3)

Full documentation: [`output/harness.md`](output/harness.md).

---

## 1. Requirements
- Python 3.11 or newer (developed with Python 3.15)
- Node.js 20 or newer and npm (developed with Node 26)

## 2. Install the dependencies
From the `hw4` folder:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

## 3. Add the course data pack (not in the repository)
Download the course data pack (`data.zip` from the course site, Homework 4) and unzip it **inside the `hw4` folder**,
so that you have:

```
hw4/
└── data/
    ├── campus_customs.db
    └── products/
        ├── yale-dad-hoodie.jpg
        └── … (102 product photos)
```

The database and photos are excluded by `.gitignore` and must never be committed.

## 4. Configure the API key
Copy the example file and add your own key:

```bash
cp .env.example .env
```

Then edit `.env` and set `OPENAI_API_KEY=` to your key. The backend also finds a `.env` in a parent folder.
The key is only read by the backend; it is never sent to the browser. `.env` is excluded from Git.

## 5. Start the backend
In one terminal, from the `hw4` folder:

```bash
cd backend
../.venv/bin/uvicorn main:app --reload --port 8000
```

Check it: <http://127.0.0.1:8000/api/health> should show `{"status":"ok","products":102}`.

> If port 8000 is already in use on your computer, use another port (e.g. `--port 8010`) and start the
> frontend with `BACKEND_URL=http://127.0.0.1:8010` in step 6.

## 6. Start the frontend
In a second terminal, from the `hw4` folder:

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. The website talks to the backend through Vite's built-in proxy (`/api` and `/media`).

## 7. Try it
- Browse **Products**, search ("navy sweatshirt") and filter by type, color and price.
- Open a product to see sizes and live stock (sold-out sizes are marked).
- **Create account** / **Log in** (course test account: `test@campuscustoms.yale.edu`, password `password`,
  for local development only).
- Click the chat button (bottom right) and ask, e.g. "Show me Yale hoodies" or, on a product page,
  "Is this available in medium?". Signed-in customers' conversations are saved and reloaded at next login.

## 8. Tests and security
- Website build check: `cd frontend && npm run build`
- Test report with screenshots: open `output/app_check.html`. All results are documented in `output/harness.md`.
- Secret check before committing: `sh scripts/install_hooks.sh` (installs a pre-commit hook), or run
  `python3 scripts/check_secrets.py --all`.

## Project structure
```
hw4/
├── AI_prompts.md          my prompts, problem by problem
├── requirements.txt       Python packages
├── .env.example           placeholder settings (copy to .env)
├── backend/
│   ├── main.py            FastAPI app: products, images, accounts, chat
│   ├── agent.py           PydanticAI agent (model, limits, answer checks)
│   ├── tools.py           read-only database tools for the agent
│   ├── models.py          Pydantic models for requests, tool results and responses
│   ├── prompts/prompt.md  the agent's instructions
│   ├── auth.py            password hashing, login, sessions
│   ├── catalogue.py       product and inventory queries
│   ├── chat_store.py      conversation memory
│   ├── database.py        database connection helpers
│   ├── images.py          product photo clean-up for display
│   ├── wishlist.py        saved favorites
│   ├── guard.py           safety checks on every chatbot reply, chat rate limit
│   └── audit.py           audit trail (output/audit_trail.json)
├── frontend/              React + Vite + TypeScript website
├── scripts/               secret scanner + Git pre-commit hook
└── output/
    ├── harness.md         how the whole system works
    ├── usability.md       Problem 9 improvements
    ├── design.md          Problem 10 design
    ├── app_check.html     Problem 11 test report (open in a browser)
    ├── app_check_images/  its screenshots
    └── audit_trail.json   what the chatbot did (appended, never deleted)
```

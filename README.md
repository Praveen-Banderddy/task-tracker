# Task Tracker

[Open the live app](https://task-tracker-app4.onrender.com/static/index.html)
A full-stack task tracker built with FastAPI and HTML, CSS, and JavaScript.

## Features

- User accounts and private task lists
- Add, edit, complete, and delete tasks
- Due dates, priorities, and custom categories (up to 40 characters)
- Monthly calendar with clickable dates to filter tasks and task names to edit them
- Search, filters, and sorting
- Live task updates
- Recurring tasks: daily, weekly, or monthly
- Export tasks to CSV
- In-page due date reminders and optional browser notifications (while the app is open)
- SQLite for local development and PostgreSQL for deployment

## Run locally

1. Create and activate a Python virtual environment.
2. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project folder and set a `SECRET_KEY`.
4. Start the app:

   ```bash
   uvicorn main:app --reload
   ```

5. Open `http://127.0.0.1:8000/static/index.html` in your browser.

Keep secret values out of GitHub. For deployment, set `SECRET_KEY` and `DATABASE_URL` in your hosting service’s environment variables.
![Task Tracker dashboard](dashboard.png)

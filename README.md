# UniLu Schedule Assistant Bot

A Telegram campus assistant built for **University of Luxembourg** students to manage class timetables, track live/upcoming sessions, and locate campus rooms across Belval, Kirchberg, and Limpertsberg.

## Features

- **`.ics` Timetable Import & Parsing:** Upload your official University of Luxembourg `.ics` calendar export to automatically parse courses, rooms, and session types.
- **Session Type Color Coding:** Distinguishes Lectures (`CM`), Supervised Work / Tutorials (`TD`), Practical Labs (`TP`), and University Events (`EV`).
- **Live & Upcoming Class Queries:** Instant inline-keyboard lookups for current class, next class, today's schedule, and weekly overview.
- **Campus Building & Room Support:** Maps University of Luxembourg buildings (`MSA`, `MSH`, `MNO`, `CK`, `CL`) and displays room location visuals.
- **Personalization:** Group filtering, custom course codes, timezone & notification lead-time settings persisted in MongoDB.

## Tech Stack

- **Python 3.11+**
- **Aiogram 3** (Async Telegram Bot Framework + FSM)
- **MongoDB** (Async persistence & indexed schedule queries)
- **python-dotenv** & custom `.ics` schedule parser

## Setup

1. Clone the repository and create a virtual environment:
   ```bash
   git clone https://github.com/digitaleinc/UniLuAssis.git
   cd UniLuAssis
   python3 -m venv .venv
   source .venv/bin/activate
   pip install aiogram motor python-dotenv icalendar
   ```
2. Copy `.env.example` to `.env` and configure your Telegram bot token and MongoDB URI:
   ```env
   TOKEN=your_telegram_bot_token
   MONGO_URI=mongodb://localhost:27017
   DB_NAME=uniluassist
   ```
3. Run the bot:
   ```bash
   python main.py
   ```

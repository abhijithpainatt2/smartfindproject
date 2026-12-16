# SmartFind

**Intelligent Lost and Found Management System for Dublin Business School (DBS)**  
**Repository:** https://github.com/abhijithpainatt2/smartfindproject

## Assignment Cover Sheet
- **Student Name & Number:** Abhijith Painatt Unnikrishnan (20114953)
- **Programme:** Master of Science in Information Systems with Computing (`2627_TMD1`)
- **Lecturer Name:** Paul Laird
- **Module / Subject Title:** Programming for Information Systems (B9IS123)
- **Assignment Title:** SmartFind — Intelligent Lost and Found Management Information System

By submitting this assignment, I confirm that this work is my own except where attributed, sources and AI/external assistance have been declared in accordance with the module brief and DBS policies, and the submission is subject to similarity/code-matching checks.

## Overview
SmartFind is a proof-of-concept web application designed for Dublin Business School to help students, staff, and campus support log lost or found belongings, search records, identify likely matches, and track ownership claims. Because DBS does not currently operate a dedicated digital lost-and-found portal, SmartFind explores how a centralised workflow can reduce manual lookup friction on campus.

> **Academic Prototype Notice:** SmartFind is an educational assignment project for B9IS123. It is not an official Dublin Business School application, does not connect to DBS systems or data, and is not endorsed by DBS.

## Core Capabilities
- **Item Reporting & CRUD:** Create, view, edit, and delete lost or found item entries backed by SQLite (`smartfind.db`).
- **Search & Filtering:** Narrow down items by report type (`lost` or `found`), status (`open`, `matched`, `claimed`, `returned`, `closed`), or search keywords without page reloads.
- **Candidate Matching (`/api/matches/<lost_id>`):** Scores and ranks open found items against a lost report using category, colour, location, date proximity, and description similarity.
- **Claims Tracking:** Submit ownership claims on items and update claim statuses (`approved`, `rejected`, `returned`) through a prototype staff workflow.
- **Input Validation:** Checks required fields, dates (`YYYY-MM-DD`), email format, report types, and allowed statuses, returning clear HTTP status codes (`400`, `404`).

## Architecture & Project Structure
Frontend (`index.html`, `style.css`, `app.js`) communicates asynchronously via JSON `fetch()` requests with a Python Flask backend (`app.py`), which reads and writes records in an auto-initialised SQLite database (`items` and `claims` tables).

| Path | Role |
|------|------|
| `app.py` | Flask REST endpoints, request validation, matching logic, and SQLite persistence |
| `static/index.html` | Page structure, item forms, filters, and claims workspace |
| `static/style.css` | Visual styling, dashboard layout, and status indicators |
| `static/app.js` | Client-side `fetch()` calls and DOM updates |
| `tests/test_api.py` | Automated tests running against a temporary database |
| `ATTRIBUTION.md` | Detailed breakdown of student work, AI assistance, and external sources |
| `README.md` | Cover sheet, setup guide, endpoints, limitations, and summary attribution |

## Getting Started Locally (Windows / VS Code)

1. Clone and open the repository:
   ```powershell
   git clone [https://github.com/abhijithpainatt2/smartfindproject.git](https://github.com/abhijithpainatt2/smartfindproject.git)
   cd smartfindproject
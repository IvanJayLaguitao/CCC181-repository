# KlinikaQ – Initial Presentation Demo Plan

**Duration:** 7 minutes  
**Presentation date:** December 2

## Presentation Schedule

| Time | Part | What I Will Show |
|---|---|---|
| 1 minute | **Problem and MVP** | Introduce KlinikaQ as a clinic queue management system. Explain how patients experience long waiting times and how staff need an organized way to manage queues. Introduce the patient and staff personas and explain the main features of the MVP. |
| 2 minutes | **User Flow** | Open the patient registration page using a phone-width screen. Demonstrate entering a name, email, reason for visit, and selecting a service. Submit the form and show the generated ticket. Show the patient's queue position and waiting status. Then switch to the staff dashboard and demonstrate calling and serving a ticket. |
| 1 minute | **Database and Reports** | Show the Entity Relationship Diagram (ERD) and explain the relationships between Users, Tickets, and Services. Open PostgreSQL using psql and show an actual ticket record. Finally, demonstrate the Reports page and explain the daily ticket summary and service statistics. |
| 2 minutes | **API Testing** | Open Postman and demonstrate the KlinikaQ API collection. Show the available services, list waiting tickets, retrieve a ticket, and check its queue position. Demonstrate creating a ticket or calling the next ticket. Finally, send an invalid request to demonstrate a 422 or 409 response and explain why the API rejects it. |
| 1 minute | **Code Explanation** | Open `api.py` and explain the ticket creation endpoint (`POST /api/v1/tickets`). Discuss how the API receives JSON data, validates the required fields, finds or creates a user, creates a ticket, saves it to the database, and returns a JSON response. |

## December 16 – Additional Presentation

For the December 16 presentation, I will add:

1. **Flutter application (2–3 minutes):** Demonstrate how the Flutter app communicates with the KlinikaQ API and displays relevant queue information.
2. **Feedback improvements:** Present the fixes and improvements made based on the feedback received on December 2.
3. **Updated demonstration:** Show the improved system and explain how the changes make the application easier to use and more reliable.

## Presentation Goal

My goal is to demonstrate how KlinikaQ works from the patient's registration process to staff queue management, explain how the database stores the information, and show how the API connects the system's features.
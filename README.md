# 🗓️ MCP Meeting Bot (Google Calendar Assistant)

This project is a **Multi-Agent MCP (Model Context Protocol) demo** that connects an LLM (like GPT-4) with your **Google Calendar**.  
The bot can:
- Check your availability on a given date or time.
- Show your schedule for a specific day.
- Help you decide if you can book a new meeting.

---

## 📂 Project Structure

mcpmeeting/
│── calendar_server.py # MCP server exposing Google Calendar tools
│── client.py # LLM client that talks to the server + GPT model
│── setup_google_calendar.py # One-time setup for Google API credentials
│── credentials.json # Your Google API OAuth credentials (downloaded)
│── token.json # Generated after first authentication
│── README.md # (this file)


##To run-
1. First create your own credentials.json (for calendar) file from https://console.cloud.google.com/
2. Get OpenAI API key
3. set up .env file in this format-
OPENAI_API_KEY=your key without quotes
EMAIL_USER=your email id
EMAIL_PASSWORD=your password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
GOOGLE_CREDENTIALS_PATH=credentials.json

4. token.json will automatically be created after you login to access the credential for the first time

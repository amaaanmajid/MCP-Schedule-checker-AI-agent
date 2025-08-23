#!/usr/bin/env python3
"""
Google Calendar MCP Server - provides real calendar availability tools
"""

import json
import sys
from datetime import datetime
from typing import Dict, List, Any
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']


class GoogleCalendarMCPServer:
    def __init__(self):
        # Load credentials from token.json (must be generated with setup_google_calendar.py)
        self.creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        self.service = build('calendar', 'v3', credentials=self.creds)
        self.events = self._get_google_events()

    def _get_google_events(self) -> List[Dict[str, Any]]:
        """Fetch upcoming Google Calendar events"""
        now = datetime.utcnow().isoformat() + 'Z'  # current time in UTC
        events_result = self.service.events().list(
            calendarId='primary',
            timeMin=now,
            maxResults=50,
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        events = events_result.get('items', [])
        formatted_events = []

        for e in events:
            start = e['start'].get('dateTime', e['start'].get('date'))
            end = e['end'].get('dateTime', e['end'].get('date'))
            date = start.split("T")[0] if "T" in start else start

            try:
                start_dt = datetime.fromisoformat(start.replace("Z", ""))
                end_dt = datetime.fromisoformat(end.replace("Z", ""))
            except Exception:
                continue  # skip all-day events without times

            formatted_events.append({
                "summary": e.get("summary", "No Title"),
                "start": start_dt,
                "end": end_dt,
                "date": date
            })

        return formatted_events

    def check_availability(self, date: str, time: str = None) -> Dict[str, Any]:
        """Check if user is available on a specific date/time"""
        events_on_date = [e for e in self.events if e["date"] == date]

        if not events_on_date:
            return {
                "available": True,
                "message": f"You are completely free on {date}",
                "events": []
            }

        if time:
            # Check specific time slot
            check_time = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
            for e in events_on_date:
                if e["start"] <= check_time < e["end"]:
                    return {
                        "available": False,
                        "message": f"You are busy at {time} on {date} with {e['summary']}",
                        "events": [
                            {"summary": e["summary"],
                             "time": f"{e['start'].strftime('%H:%M')} - {e['end'].strftime('%H:%M')}"}
                        ]
                    }

            return {
                "available": True,
                "message": f"You are free at {time} on {date}",
                "events": []
            }

        return {
            "available": len(events_on_date) < 8,  # assume busy if packed
            "message": f"You have {len(events_on_date)} event(s) on {date}",
            "events": [
                {"summary": e["summary"],
                 "time": f"{e['start'].strftime('%H:%M')} - {e['end'].strftime('%H:%M')}"}
                for e in events_on_date
            ]
        }

    def get_schedule(self, date: str) -> Dict[str, Any]:
        """Get full schedule for a specific date"""
        events_on_date = [e for e in self.events if e["date"] == date]

        if not events_on_date:
            return {
                "date": date,
                "events": [],
                "message": f"No events scheduled for {date}"
            }

        return {
            "date": date,
            "events": [
                {
                    "summary": e["summary"],
                    "start_time": e["start"].strftime('%H:%M'),
                    "end_time": e["end"].strftime('%H:%M')
                } for e in events_on_date
            ],
            "message": f"Found {len(events_on_date)} event(s) on {date}"
        }

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming MCP requests"""
        method = request.get("method", "")
        params = request.get("params", {})

        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": "check_availability",
                        "description": "Check if the user is available on a specific date",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "date": {"type": "string", "description": "Date in YYYY-MM-DD"},
                                "time": {"type": "string", "description": "Optional time in HH:MM"}
                            },
                            "required": ["date"]
                        }
                    },
                    {
                        "name": "get_schedule",
                        "description": "Get the full schedule for a specific date",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "date": {"type": "string", "description": "Date in YYYY-MM-DD"}
                            },
                            "required": ["date"]
                        }
                    }
                ]
            }

        elif method == "tools/call":
            tool_name = params.get("name", "")
            arguments = params.get("arguments", {})

            if tool_name == "check_availability":
                result = self.check_availability(
                    arguments.get("date", ""),
                    arguments.get("time")
                )
                return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}

            elif tool_name == "get_schedule":
                result = self.get_schedule(arguments.get("date", ""))
                return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}

        return {"error": "Unknown method or tool"}


def main():
    server = GoogleCalendarMCPServer()
    print("Google Calendar MCP Server started", file=sys.stderr)

    try:
        while True:
            line = sys.stdin.readline()
            if not line:
                break
            try:
                request = json.loads(line.strip())
                response = server.handle_request(request)
                print(json.dumps(response))
                sys.stdout.flush()
            except json.JSONDecodeError:
                print(json.dumps({"error": "Invalid JSON"}))
                sys.stdout.flush()
            except Exception as e:
                print(json.dumps({"error": str(e)}))
                sys.stdout.flush()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

# Connect an AI agent

Pixel Planner has an [MCP](https://modelcontextprotocol.io) server, so an AI agent can do what you can do on the site: plan a day, mark events as done, log moods, write the diary, look at statistics and more.

The address is:

```
https://pixel-planner-app.vercel.app/api/mcp/
```

You log in on Pixel Planner itself, so the agent never sees your password. Then you choose what it may do.

## Claude

On the web or in the desktop app:

1. Open **Customize → Connectors**, select **+ Add**, then **Add custom connector**.
2. Enter the address and continue. If you are asked for a sign-in method, choose **OAuth**.
3. Select **Add**, then **Connect**. Log in to Pixel Planner, choose the permissions and select **Allow**.
4. In a chat, turn it on with **+ → Connectors**.

On Team and Enterprise plans an owner has to add the connector first.

## Claude Code

```sh
claude mcp add --transport http pixel-planner https://pixel-planner-app.vercel.app/api/mcp/
```

Then run `/mcp` inside Claude Code, choose `pixel-planner` and log in.

## ChatGPT

OpenAI's help currently describes custom MCP servers for Business, Enterprise and Edu plans, on the web only.

1. Open https://chatgpt.com/plugins, select **+**, then **Add custom MCP server**.
2. Enter a name and the address, choose **OAuth**, and create it.
3. Install it and log in to Pixel Planner. In a chat, type **@** and pick it.

ChatGPT asks before each change by default.

## Cursor and other apps

Add a remote server that uses "streamable HTTP" with the address above. If the app supports OAuth, it opens the login by itself.

If it doesn't, create a token: open the profile menu on Pixel Planner, choose **Connected agents**, then **Create a token**. Send it as a header:

```
Authorization: Bearer <token>
```

Anyone with the token can use your planner until it expires or you disconnect it.

## Permissions

| Permission | Allows |
|---|---|
| Read | See moods, notes, tags, events, hours and your name |
| Private | See the diary and dates. With Write or Delete, also change them |
| Write | Add and change things |
| Delete | Delete things |
| Account | Change the profile, password, Google Calendar link and connected agents. Off unless you turn it on |

Whatever an agent reads is sent to the company that runs it. Leave **Private** off for agents that shouldn't see your diary or dates.

To change permissions, connect the agent again. To stop one, open **Connected agents** and select **Disconnect**. It is refused from its next request on. Changing your password disconnects every agent. The same screen lists the latest changes agents made, without the text itself.

## Things to try

- "How was my week?"
- "Plan tomorrow: two hours of work on the report in the morning and a walk at six."
- "Mark this morning's gym as done and set today to Good."
- "Move Friday's review one hour later."
- "What was I doing on the days I felt great this year?"

## Tools

| Tool | Needs | What it does |
|---|---|---|
| `change_password` | Account | Change the user's password. |
| `clear_moods` | Delete | Remove every mood, tag and note of every day. |
| `convert_date` | Read | The same day in the Gregorian and the Jalali calendar, with its weekday. |
| `create_event` | Write | Add an event to the plan. |
| `delete_date_plan` | Private + Delete | The day stops being a date. |
| `delete_diary` | Private + Delete | Empty a day's diary. |
| `delete_event` | Delete | Delete an event, one occurrence of a repeating event, or the whole series. |
| `delete_mood` | Delete | Remove a day's mood, tags and note. |
| `disconnect_agent` | Account | Disconnect an agent at once. |
| `get_calendar` | Read | Mood and done hours for each day of a month or year. |
| `get_calendar_file` | Read | The events as iCalendar (.ics) text, for adding them to another calendar. |
| `get_calendar_link` | Account | Whether the Google Calendar link is on, its secret address, its dates (none means every event) and the address that adds it to Google. |
| `get_context` | Read | Today's date, time zone, names for moods and tags, all limits, and what the app does. |
| `get_day` | Read | Everything about one day: mood, tags, note, events, and serious and fun hours, done and planned. |
| `get_diary` | Private | What the user wrote about a day, or about every day in a range. |
| `get_event` | Read | One event with its whole repeat setting, the dates it skips and the dates it was done. |
| `get_hours` | Read | Hours of events marked as done, per day, serious and fun. |
| `get_profile` | Read | The user's username, name, nickname, time zone and picture. |
| `get_stats` | Read | Days logged, average mood (1 to 5), top tag, days per mood, and serious and fun hours done in a month or year. |
| `get_year_image` | Read | The year as a PNG picture: a pixel per day colored by mood, with done hours and totals. |
| `list_connected_agents` | Account | Every connected agent, what it may do, when it was last used, and the latest changes agents made. |
| `list_date_plans` | Private | Days in a range that are dates: who with, what about, and the events that belong to each. |
| `list_events` | Read | Events in a range, in order. |
| `list_moods` | Read | Moods, tags and notes for the days in a range, oldest first. |
| `remove_avatar` | Account | Remove the user's profile picture. |
| `remove_calendar_link` | Account | Turn the Google Calendar link off. |
| `save_moods` | Write | Save the moods of many days at once, or bring back cleared moods with a restore code. |
| `search` | Read | Find text in event titles, places and descriptions, and in mood notes and tags. |
| `set_avatar` | Account | Set the user's profile picture. |
| `set_calendar_link` | Account | Turn the Google Calendar link on, or change which events it covers. |
| `set_date_plan` | Private + Write | Make a day a date with someone, or change who with or what about. |
| `set_event_done` | Write | Mark an event, or one occurrence of a repeating event, as done or not done. |
| `set_mood` | Write | Set a day's mood, tags or note. |
| `update_event` | Write | Move, resize, rename or otherwise change an event. |
| `update_profile` | Account | Change the user's name, nickname or time zone. |
| `write_diary` | Private + Write | Write about a day. |

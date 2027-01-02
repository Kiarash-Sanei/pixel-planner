# Connect an AI agent

Pixel has an [MCP](https://modelcontextprotocol.io) server, so an AI agent can do what you can do on the site: plan a day, mark events as done, keep the task board, log moods, sleep, habits and reading, write the diary, review a week, find patterns and more.

The address is:

```
https://pixel-planner-app.vercel.app/api/mcp/
```

You log in on Pixel itself, so the agent never sees your password. Then you choose what it may do.

## Claude

On the web or in the desktop app:

1. Open **Customize → Connectors**, select **+ Add**, then **Add custom connector**.
2. Enter the address and continue. If you are asked for a sign-in method, choose **OAuth**.
3. Select **Add**, then **Connect**. Log in to Pixel, choose the permissions and select **Allow**.
4. In a chat, turn it on with **+ → Connectors**.

On Team and Enterprise plans an owner has to add the connector first.

## Claude Code

```sh
claude mcp add --transport http pixel https://pixel-planner-app.vercel.app/api/mcp/
```

Then run `/mcp` inside Claude Code, choose `pixel` and log in.

## ChatGPT

OpenAI's help currently describes custom MCP servers for Business, Enterprise and Edu plans, on the web only.

1. Open https://chatgpt.com/plugins, select **+**, then **Add custom MCP server**.
2. Enter a name and the address, choose **OAuth**, and create it.
3. Install it and log in to Pixel. In a chat, type **@** and pick it.

ChatGPT asks before each change by default.

## Cursor and other apps

Add a remote server that uses "streamable HTTP" with the address above. If the app supports OAuth, it opens the login by itself.

If it doesn't, create a token: open the profile menu on Pixel, choose **Connected agents**, then **Create a token**. Send it as a header:

```
Authorization: Bearer <token>
```

Anyone with the token can use your planner until it expires or you disconnect it.

## Permissions

| Permission | Allows |
|---|---|
| Read | See moods, notes, tags, events, tasks, sleep, books, habits, hours and your name |
| Private | See the diary, dates and weekly reflections. With Write or Delete, also change them |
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
- "Add a task to book flights by Friday, and make packing wait for it."
- "I read up to page 120 of Dune today."
- "Did I walk today? If I did, mark the habit."
- "Review last week with me and save my thoughts."
- "What was I doing on the days I felt great this year?"

## Tools

| Tool | Needs | What it does |
|---|---|---|
| `change_password` | Account | Change the user's password. |
| `clear_moods` | Delete | Remove every mood, tag and note of every day. |
| `convert_date` | Read | The same day in the Gregorian and the Jalali calendar, with its weekday. |
| `create_book` | Write | Add a book to read. |
| `create_event` | Write | Add an event to the plan. |
| `create_habit` | Write | Add something to do every day. |
| `create_task` | Write | Add a task to the board. |
| `delete_book` | Delete | Delete a book with the progress of every day. |
| `delete_date_plan` | Private + Delete | The day stops being a date. |
| `delete_diary` | Private + Delete | Empty a day's diary. |
| `delete_event` | Delete | Delete an event, one occurrence of a repeating event, or the whole series. |
| `delete_habit` | Delete | Delete a habit with every day it was done. |
| `delete_mood` | Delete | Remove a day's mood, tags and note. |
| `delete_reading` | Delete | Remove the progress of one day. |
| `delete_task` | Delete | Delete a task. |
| `disconnect_agent` | Account | Disconnect an agent at once. |
| `dismiss_message` | Write | Stop the assistant from showing one of its messages again. |
| `export_everything` | Read + Private | All of the user's data as one object: moods, diary, dates, events, tasks, sleep, books, habits, reflections and profile. |
| `get_assistant` | Read | What Pixel, the character on the site, has to say right now, and its settings. |
| `get_book` | Read | One book with its progress: for each day, the page reached and how many pages were read. |
| `get_calendar` | Read | Mood and done hours for each day of a month or year. |
| `get_calendar_file` | Read | The events as iCalendar (.ics) text, for adding them to another calendar. |
| `get_calendar_link` | Account | Whether the Google Calendar link is on, its secret address, its dates (none means every event) and the address that adds it to Google. |
| `get_comment` | Read | What the assistant says right after something was done, with the numbers behind it. |
| `get_context` | Read | Today's date, time zone, names for moods and tags, all limits, and what the app does. |
| `get_day` | Read | Everything about one day: mood, tags, note, events, tasks due, hours of sleep the night before, and serious and fun hours, done and planned. |
| `get_diary` | Private | What the user wrote about a day, or about every day in a range. |
| `get_earlier_years` | Read | Moods and events of the same day in earlier years, newest first. |
| `get_event` | Read | One event with its whole repeat setting, the dates it skips and the dates it was done. |
| `get_hours` | Read | Hours of events marked as done, per day, serious and fun. |
| `get_patterns` | Read | How mood compares with sleep, tags, habits and hours done in the last year, and when events get finished. |
| `get_profile` | Read | The user's username, name, nickname, time zone and picture. |
| `get_review` | Read | A week in numbers next to the week before it: moods, hours, sleep, finished tasks, pages and habits. |
| `get_stats` | Read | Days logged, average mood (1 to 5), top tag, days per mood, average hours of sleep, and serious and fun hours done in a month or year. |
| `get_year_image` | Read | The year as a PNG picture: a pixel per day colored by mood, with done hours, hours of sleep and totals. |
| `list_books` | Read | Every book with its number of pages, the page reached and whether it is finished, newest first. |
| `list_connected_agents` | Account | Every connected agent, what it may do, when it was last used, and the latest changes agents made. |
| `list_date_plans` | Private | Days in a range that are dates: who with, what about, and the events that belong to each. |
| `list_events` | Read | Events in a range, in order. |
| `list_habits` | Read | Every daily habit with its current streak, its longest one and the days it was done. |
| `list_moods` | Read | Moods, tags and notes for the days in a range, oldest first. |
| `list_sleep` | Read | Hours of sleep before each day in a range. |
| `list_tasks` | Read | The task board: tasks that aren't tied to a day, with due dates and which tasks they wait for. |
| `log_reading` | Write | Save how far the user got in a book on a day, replacing what that day had. |
| `remove_avatar` | Account | Remove the user's profile picture. |
| `remove_calendar_link` | Account | Turn the Google Calendar link off. |
| `reset_sleep` | Delete | Remove a correction, so the sleep before that day is calculated from the events again. |
| `restore_everything` | Private + Write + Delete + Account | Replace all of the user's data with an export. |
| `save_moods` | Write | Save the moods of many days at once, or bring back cleared moods with a restore code. |
| `search` | Read | Find text in event titles, places and descriptions, mood notes and tags, tasks, books and habits. |
| `set_assistant` | Write | Show or hide the character on the site, or choose which kinds of messages it gives. |
| `set_avatar` | Account | Set the user's profile picture. |
| `set_calendar_link` | Account | Turn the Google Calendar link on, or change which events it covers. |
| `set_date_plan` | Private + Write | Make a day a date with someone, or change who with or what about. |
| `set_event_done` | Write | Mark an event, or one occurrence of a repeating event, as done or not done. |
| `set_habit_done` | Write | Mark a habit as done or not done on a day. |
| `set_mood` | Write | Set a day's mood, tags or note. |
| `set_sleep` | Write | Set how long the user slept before a day, instead of the time calculated from the events. |
| `set_task_done` | Write | Mark a task as done or not done. |
| `update_book` | Write | Rename a book, or change its number of pages or the day to finish it by. |
| `update_event` | Write | Move, resize, rename or otherwise change an event. |
| `update_habit` | Write | Change a habit's name. |
| `update_profile` | Account | Change the user's name, nickname, time zone or main calendar. |
| `update_task` | Write | Rename a task, or change when it is due or what it waits for. |
| `write_diary` | Private + Write | Write about a day. |
| `write_reflection` | Private + Write | Save the user's thoughts on a week. |

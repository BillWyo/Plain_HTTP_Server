# Plain_HTTP_Server

## Version History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-05-06 | Initial release — transfer.py server, launcher.pyw tkinter launcher |

---

## Purpose

Plain_HTTP_Server allows computers and phones on the same local network to exchange text messages and files using nothing more than a web browser. There is nothing to install on the receiving end — open a browser, type an address, and start transferring.

One machine on the network runs the server program. Every other device — laptop, desktop, or phone — connects to it through a browser tab, exactly like visiting a website, except the "website" is running on a machine in the same room.

---

## Quick Start

1. Copy `C:\Plain_HTTP_Server\` to any Windows machine that will act as a server.
2. Double-click `launcher.pyw` (or a desktop shortcut to it).
3. Note the IP address shown in the launcher window.
4. Click **Start Server**.
5. On any other device, open a browser and go to `http://<ip>:5000`.
6. Send text or drag a file onto the page.

---

## Theory — How This Works

This section explains the technology behind the tool in plain language. No programming experience is required.

---

### 1. Every Device on a Network Has an Address

When your laptop connects to a WiFi router, the router assigns it a unique number called an **IP address** — something like `192.168.1.18`. Think of it as a street address: it tells other devices on the network where to find your machine.

The `192.168.x.x` range is special — it only exists inside your local network. Devices on the internet cannot reach these addresses directly, which is why this tool is safe to run without a password on a home or office network.

---

### 2. Ports — Apartments Inside the Address

A single computer runs many programs at once, and each one that communicates over the network needs its own "door." These doors are called **ports** and are numbered from 0 to 65535.

When Plain_HTTP_Server starts, it opens port **5000** on the machine's IP address. The full address `192.168.1.18:5000` means: *machine at 192.168.1.18, door number 5000*. The browser knocks on that specific door.

Common port numbers you may recognise: web browsers use port 80 for regular websites and port 443 for secure ones. Email uses port 25. This tool uses 5000 because it is unassigned and unlikely to conflict with anything else running on the machine.

---

### 3. What Is a Web Server?

A web server is simply a program that waits for incoming requests and sends back responses. That is the entire job.

When you type an address into a browser, the browser sends a request to that address asking for a page. The server receives the request, prepares the response (the HTML page), and sends it back. The browser displays what it receives.

Plain_HTTP_Server is a web server written in Python. It uses Python's built-in `http.server` module, which handles all the low-level networking automatically. The program only needs to define what to send back for each type of request.

---

### 4. The HTTP Request / Response Cycle

**HTTP** (HyperText Transfer Protocol) is the language that browsers and web servers use to talk to each other. Every interaction follows the same pattern:

```
Browser                          Server
  |                                |
  |── GET / ──────────────────────>|   "Give me the main page"
  |<─ 200 OK + HTML ───────────────|   "Here it is"
  |                                |
  |── POST /text ──────────────────>|  "Store this message"
  |<─ 200 OK ───────────────────────|  "Done"
  |                                |
  |── GET /api/messages ───────────>|  "What messages are stored?"
  |<─ 200 OK + JSON list ───────────|  "Here is the list"
```

The number `200` means success. `404` means not found. These are called **status codes** and they are part of the HTTP standard that every browser and server in the world follows.

---

### 5. GET vs POST — Reading vs Sending

HTTP defines several types of requests. This tool uses two:

| Type | Purpose | Example |
|---|---|---|
| **GET** | Ask the server for something | Load the page, fetch the message list, download a file |
| **POST** | Send something to the server | Submit a text message, upload a file |

GET requests are safe to repeat — you can reload the page as many times as you like. POST requests change something on the server — sending a message twice would store it twice.

---

### 6. What Is an API?

**API** stands for Application Programming Interface. In this context it means: a defined set of URLs that the server understands, each with a specific purpose.

Plain_HTTP_Server's API:

| URL | Method | What it does |
|---|---|---|
| `/` | GET | Returns the main HTML page |
| `/text` | POST | Receives a text message and saves it |
| `/upload` | POST | Receives a file and saves it to `received/` |
| `/api/messages` | GET | Returns the list of stored messages as JSON |
| `/api/files` | GET | Returns the list of received files as JSON |
| `/files/<name>` | GET | Downloads a specific file |
| `/clear` | POST | Clears all stored messages |

The browser's JavaScript code calls these URLs automatically in the background — you never type them manually.

---

### 7. How File Upload Works

When you drag a file onto the upload zone, the browser reads the file into memory as a sequence of bytes. It then sends those bytes to the server using a POST request, with the filename carried in a header (a label attached to the request).

The server receives the bytes, reads the filename from the header, and writes the bytes back to disk in the `received\` folder. The file has crossed the network.

No encoding or conversion happens — if you send a 2 MB image, exactly 2 MB of image data travels across the network and lands on the other machine's disk.

---

### 8. What Is Polling?

The received messages section updates automatically every 3 seconds. It does this by **polling** — the browser sends a GET request to `/api/messages` every 3 seconds and updates the display with whatever the server returns.

This is the simplest approach to keeping a page current. The alternative, **push notifications**, would have the server proactively contact the browser when something new arrives — more efficient but significantly more complex to implement.

For light and sporadic use, a 3-second poll interval is imperceptible to users and imposes negligible load on the network.

---

### 9. JSON — A Standard Way to Package Data

When the browser asks for the list of messages, the server does not send back an HTML page — it sends back **JSON** (JavaScript Object Notation), a lightweight text format for structured data.

Example response from `/api/messages`:

```json
[
  {"time": "2026-05-06 18:30:01", "sender": "192.168.1.10", "text": "Ready when you are"},
  {"time": "2026-05-06 18:29:45", "sender": "192.168.1.25", "text": "File is on its way"}
]
```

The browser's JavaScript reads this list and builds the HTML display from it. JSON is understood natively by every modern browser without any additional software.

---

### 10. Security on a Trusted LAN

Plain_HTTP_Server has no password and no encryption. This is an intentional design choice for use on a private local network.

- **No password**: anyone connected to the same WiFi or network switch can reach the server. On a home or small office network this is the desired behaviour — the network itself is the access control.
- **No encryption**: data travels as plain text. On a local network this is acceptable because the traffic does not leave the building. An attacker would need to be physically connected to the same network.

If this tool were to be exposed to the internet, both authentication and HTTPS encryption would be essential additions.

---

## Program Flow

### Startup

```
User double-clicks launcher.pyw
        │
        ▼
Tkinter window opens
  - Detects and displays machine IP address
  - Displays URL for other users
  - Shows status: STOPPED
        │
User clicks [Start Server]
        │
        ▼
transfer.py starts in background thread
  - Creates received/ folder if it does not exist
  - Loads messages.txt from disk (restores previous messages)
  - Opens port 5000 and begins listening
        │
Launcher status changes to: RUNNING
```

---

### Incoming Request — Main Page

```
Browser sends: GET http://192.168.1.18:5000/
        │
        ▼
Server returns: HTML page (embedded in transfer.py)
        │
        ▼
Browser displays four-section page
Browser starts 3-second polling timer for messages and files
```

---

### Sending a Text Message

```
User types text → clicks Send
        │
        ▼
Browser sends: POST /text  (body = message text)
        │
        ▼
Server receives message
  - Records sender IP from request
  - Adds timestamp
  - Appends to in-memory message list
  - Appends to messages.txt on disk
        │
        ▼
Server returns: 200 OK
        │
        ▼
Browser clears text box
Next poll (within 3 seconds) fetches updated message list
```

---

### Uploading a File

```
User drags file onto drop zone (or clicks to browse)
        │
        ▼
Browser reads file into memory
Browser sends: POST /upload
  Header: X-Filename = filename.ext
  Header: X-Sender-IP = sender's IP
  Body: raw file bytes
        │
        ▼
Server receives bytes
  - Reads filename from header
  - If filename already exists in received/, appends a counter
  - Writes bytes to received\filename.ext
        │
        ▼
Server returns: 200 OK
        │
        ▼
Next poll fetches updated file list
File appears in Received Files section with Download link
```

---

### Clearing Messages

```
User clicks [Clear Messages]
        │
        ▼
Browser sends: POST /clear
        │
        ▼
Server clears in-memory message list
Server overwrites messages.txt with empty content
        │
        ▼
Next poll returns empty list — Received Messages section clears
```

---

### Shutdown

```
User clicks [Stop / Exit] in launcher
        │
        ▼
Launcher signals server thread to stop
Server stops accepting connections
Port 5000 is released
Launcher window closes
```

---

## File Structure

```
C:\Plain_HTTP_Server\
    transfer.py       — HTTP server
    launcher.pyw      — tkinter launcher window
    messages.txt      — persistent message log (created on first message)
    received\         — received files (created on first upload)
```

---

## Installation

**On each machine that will act as a server:**

1. Install Python 3.10 or later from [python.org](https://www.python.org). During installation, check **Add Python to PATH**.
2. Copy the `Plain_HTTP_Server` folder to `C:\Plain_HTTP_Server\`.
3. Right-click `launcher.pyw` → **Create shortcut** → move shortcut to the Desktop.

No `pip install` is required. All libraries used (`tkinter`, `http.server`, `socket`, `json`, `threading`) are included with Python.

**On devices that will only send and receive (phones, other laptops):**

Nothing to install. Open a browser and go to `http://<server-ip>:5000`.

---

## Usage Notes

- The server machine must be running and the script must be started before other devices can connect.
- Text messages received while the browser page is closed are saved to disk and will appear when the page is next opened.
- Files are never deleted automatically — manage the `received\` folder manually.
- To use two laptops as mutual servers, run the script on both. To send to laptop A, open laptop A's IP. To send to laptop B, open laptop B's IP.

---

## Appendix — Project Statement

> **Project 5 — Plain_HTTP_Server**
>
> Purpose: facilitate text and file transfer between computers connected to the same network. The solution is to be browser based to avoid installation issues.
>
> Hardware: computers running Windows 10 or 11 and mobile phones assumed to be Samsung.
>
> Usage Pattern: light and sporadic.
>
> Specific Requirements:
> - Server-based solution — servers can be run on laptops and be true destinations; phones use a download-from-laptop scheme
> - Machines must have Python installed to support this Python app
> - Small launcher window using Python's built-in tkinter to launch the script; button launches the server in the background; window stays open showing a status indicator (running / stopped); closing the window stops the server
> - Launcher has two buttons: Start Server and Exit/Stop
> - Launcher shows machine IP address and URL to give to other users
> - Launcher has a reminder of what the tool does
> - Enter `http://<ip>:5000` in a browser to reach the transfer page
> - Page has four sections: Send Text, Send File, Received Messages (with Clear button, 3-second refresh), Received Files (with Download links)
> - Launcher is the entry point — no command prompt, no typing
> - Files reside in `C:\Plain_HTTP_Server\`
> - Two files: `transfer.py` and `launcher.pyw`
> - Files land in `received\` folder next to the server script
> - Received messages held in a text file on disk so they survive restarts
>
> The GitHub README holds the purpose, theory of web communications, program flowchart explanation, and this statement as an appendix.

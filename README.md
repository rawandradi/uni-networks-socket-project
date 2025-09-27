#  Computer Networks Project – Socket Programming

## 📌 Overview
This project was developed as part of the **Computer Networks (ENCS3320)** course at **Birzeit University**.  
It provides hands-on experience with **network commands, packet analysis, web server development, and socket-based applications**.  

The project consists of **three main tasks**:
1. Network Commands & Wireshark – Exploring connectivity tools and packet inspection.  
2. Simple Web Server – Building an HTTP server using socket programming with HTML/CSS pages.  
3. TCP/UDP Hybrid Game – Implementing a multiplayer guessing game using both TCP and UDP.  

---

## 📂 Project Structure
networks-socket-project/  
├── task1_commands_wireshark/      — Network commands + Wireshark captures  
├── task2_webserver/               — Socket-based web server + HTML/CSS (English & Arabic pages)  
├── task3_hybrid_game/             — TCP/UDP guessing game (server + client programs)  
├── Report.pdf                     — Full project report with details and screenshots  
└── README.md                      — Project documentation  

---

## ⚙️ Task 1 – Network Commands & Wireshark
- Commands explored: ipconfig, tracert, nslookup, ping, telnet.  
- Verified connectivity within local network and external servers (gaia.cs.umass.edu).  
- Used Wireshark to capture DNS queries and responses.  
- Learned how IP configuration, DNS, and routing work in real networks.  

---

## ⚙️ Task 2 – Simple Web Server
- Implemented an HTTP server using socket programming in Python.  
- Served multiple pages:  
  - main_en.html (English)  
  - mySite_STDID_en.html (local page)  
  - main_ar.html (Arabic version)  
- Features:  
  - Display team members and course content.  
  - Support for images, links, and CSS styling.  
  - Redirection (307) if a requested image/video is not found → redirects to Google search.  
  - Handles default routes (`/`, `/index.html`, `/en`) and custom 404 error page.  

How to run:  
- python webserver.py


Then visit in browser:  
http://localhost:8080/en  
http://localhost:8080/ar  

---

## ⚙️ Task 3 – TCP/UDP Hybrid Game
- Multiplayer guessing game using hybrid communication:  
  - TCP → Player registration, game setup, winner announcement.  
  - UDP → Fast guessing and server hints (“Higher”, “Lower”, “Correct”).  
- Server manages state, rounds, and player connections.  
- Clients register via TCP, then play via UDP.  
- Implemented test cases:  
  - Two players guessing → winner announced via TCP.  
  - Out-of-bound guesses → server ignores + warns player.  
  - Player disconnect mid-game → server prompts continuation/exit.  
  - No correct guess within time limit → round ends automatically.  
  - Duplicate usernames → server rejects until unique.  

How to run:  
 - Start the server
     python server.py
 - Start clients (in separate terminals)
     python client.py


Play the guessing game across multiple clients.  

---

## 📊 Results
- Verified all commands and captured results with Wireshark.  
- Web server served English & Arabic pages correctly, handled redirects and 404 pages.  
- Hybrid game successfully synchronized TCP & UDP communications.  
- Issues faced: Synchronization delays in UDP, handling disconnections, and ensuring multi-client stability.  

---

## 👩‍🎓 Author
**Rawand Radi**  
Faculty of Engineering and Technology – Birzeit University  
Course: Computer Networks (ENCS3320)  
Instructor: Dr. Ibrahem Nemir  
Date: May 10, 2025



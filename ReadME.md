
---

# 🤖 OmniDownloader: Advanced Bot & Management Suite

### *High-Performance Media Downloader with Integrated Admin Analytics*

---

## ⚡ The Ecosystem

**OmniDownloader** is more than just a downloader; it's a complete service ecosystem. It allows users to fetch high-quality media from **Instagram** and **YouTube**, while providing administrators with a powerful control panel to monitor user growth, manage premium memberships, and track system analytics.

---

## 🚀 Key Professional Features

| Feature | Description | Implementation |
| --- | --- | --- |
| **Multi-Platform Support** | High-speed downloads from Instagram & YouTube. | `yt-dlp engine` |
| **Quality Selection** | Users can choose their preferred resolution (360p to 1080p). | `Inline Keyboards` |
| **Admin Control Panel** | Real-time statistics, user lists, and premium management. | `admin.py` |
| **Data Persistence** | Automatically logs user activity and data in Excel format. | `Pandas & Openpyxl` |
| **Premium Tiering** | Capability to upgrade users to premium for exclusive access. | `State-based logic` |

---

## 🛠 Technical Stack

* **Framework:** `python-telegram-bot` (Asynchronous version)
* **Media Engine:** `yt-dlp` for bypass and extraction.
* **Data Management:** `Pandas` for real-time Excel CRUD operations.
* **Concurrency:** `Asyncio` for handling multiple simultaneous downloads.

---

## 🕹 Deployment Guide

### 1️⃣ Installation

```bash
# Clone the repository
git clone https://github.com/kianbarkhordarii/OmniDownloader.git

# Install dependencies
pip install -r requirements.txt

```

### 2️⃣ Configuration

* **User Bot:** Insert your token in `users.py` (Line 13).
* **Admin Bot:** Insert admin ID in `admin.py` (Line 170) and token (Line 231).
* **Environment:** Ensure `downloads/` directory exists for temporary file caching.

### 3️⃣ Launching the System

```bash
# Start the User-end Bot
python users.py

# Start the Admin Control Panel
python admin.py

```

---

## 📊 Logic & Data Flow

The system utilizes a **ConversationHandler** to manage user states (Choosing -> Processing -> Downloading). All user interactions are recorded in `users.xlsx`, allowing for deep analytics and user retention tracking.

> **Architecture Note:** The separate `admin.py` and `users.py` architecture ensures that management traffic does not interfere with the high-bandwidth download requests from users.

---

## 👨‍💻 Developed By

**Kian Barkhordari**

---
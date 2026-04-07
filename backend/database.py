import aiosqlite
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "mistahweez.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                sender TEXT,
                user_message TEXT NOT NULL,
                ai_response TEXT NOT NULL,
                media_url TEXT,
                created_at TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS data_uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                analysis TEXT NOT NULL,
                insights TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def save_conversation(channel: str, sender: str, user_message: str, ai_response: str, media_url: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO conversations (channel, sender, user_message, ai_response, media_url, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (channel, sender, user_message, ai_response, media_url, datetime.now().isoformat())
        )
        await db.commit()


async def save_data_upload(filename: str, analysis: str, insights: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO data_uploads (filename, analysis, insights, created_at) VALUES (?, ?, ?, ?)",
            (filename, analysis, insights, datetime.now().isoformat())
        )
        await db.commit()


async def get_recent_conversations(limit: int = 50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def get_recent_uploads(limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, filename, insights, created_at FROM data_uploads ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

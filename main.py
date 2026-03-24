import os
import asyncio
from pyrogram import Client, filters
from pytgcalls import PyTgCalls
from pytgcalls.types import AudioVideoPiped, HighVideoQuality, HighAudioQuality
from flask import Flask
from threading import Thread

# --- SERVIDOR WEB PARA QUE RENDER NO SE APAGUE ---
app = Flask('')
@app.route('/')
def home(): return "Bot Premium Online 🚀"
def run_web(): app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

# --- CONFIGURACIÓN (Usa variables de entorno en Render) ---
API_ID = int(os.environ.get("API_ID", 12345))
API_HASH = os.environ.get("API_HASH", "tu_hash")
SESSION = os.environ.get("SESSION", "tu_session")

client = Client("PremiumBot", API_ID, API_HASH, session_string=SESSION)
call_py = PyTgCalls(client)

# --- SISTEMA DE COLA (QUEUE) ---
queues = {} # {chat_id: [lista_de_reproduccion]}

async def play_next(chat_id):
    if chat_id in queues and len(queues[chat_id]) > 0:
        source = queues[chat_id].pop(0)
        await call_py.join_group_call(
            chat_id, 
            AudioVideoPiped(source, HighAudioQuality(), HighVideoQuality())
        )
    else:
        try: await call_py.leave_group_call(chat_id)
        except: pass

@client.on_message(filters.command(["play", "vplay"]) & filters.group)
async def play_handler(client, message):
    chat_id = message.chat.id
    link = message.text.split(None, 1)[1] if len(message.command) > 1 else None
    
    if not link and (not message.reply_to_message or (not message.reply_to_message.video and not message.reply_to_message.audio)):
        return await message.reply("❌ **Uso:** `/vplay [link]` o responde a un video/audio.")

    msg = await message.reply("⏳ **Procesando...**")
    source = link if link else await message.reply_to_message.download()

    if chat_id not in queues: queues[chat_id] = []

    if call_py.is_call_active(chat_id):
        queues[chat_id].append(source)
        await msg.edit(f"➕ **Añadido a la cola (Posición: {len(queues[chat_id])})**")
    else:
        try:
            await call_py.join_group_call(
                chat_id,
                AudioVideoPiped(source, HighAudioQuality(), HighVideoQuality())
            )
            await msg.edit("▶️ **Reproduciendo ahora mismo...**")
        except Exception as e:
            await msg.edit(f"❌ **Error:** {e}")

@client.on_message(filters.command("skip") & filters.group)
async def skip_handler(client, message):
    await play_next(message.chat.id)
    await message.reply("⏭️ **Saltando a la siguiente...**")

@client.on_message(filters.command("pause") & filters.group)
async def pause_handler(client, message):
    await call_py.pause_stream(message.chat.id)
    await message.reply("⏸️ **Pausado.**")

@client.on_message(filters.command("resume") & filters.group)
async def resume_handler(client, message):
    await call_py.resume_stream(message.chat.id)
    await message.reply("▶️ **Continuando...**")

@client.on_message(filters.command("stop") & filters.group)
async def stop_handler(client, message):
    queues[message.chat.id] = []
    await call_py.leave_group_call(message.chat.id)
    await message.reply("⏹️ **Detenido y cola limpiada.**")

@call_py.on_stream_end()
async def end_handler(_, update):
    await play_next(update.chat_id)

if __name__ == "__main__":
    Thread(target=run_web).start()
    print("Bot Premium Iniciado...")
    call_py.run()

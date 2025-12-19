import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Global dictionary to store user's selected folder
# In a real production app, use a database. For this local tool, memory is fine.
user_folders = {}

BASE_EVIDENCE_DIR = Path("evidence")
BASE_EVIDENCE_DIR.mkdir(exist_ok=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Halo! Saya bot penyimpang eviden.\n\n"
        "Gunakan perintah /folder <nama_folder> untuk menyetel folder tujuan.\n"
        "Kemudian kirimkan foto atau file, dan saya akan menyimpannya di sana."
    )

async def set_folder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Mohon sertakan nama folder. Contoh: /folder lokasi_a")
        return

    folder_name = " ".join(context.args)
    # Sanitize folder name slightly to prevent directory traversal
    safe_folder_name = "".join([c for c in folder_name if c.isalpha() or c.isdigit() or c in " -_"]).strip()
    
    if not safe_folder_name:
        await update.message.reply_text("Nama folder tidak valid.")
        return

    user_id = update.effective_user.id
    user_folders[user_id] = safe_folder_name
    
    # Create the folder immediately
    target_dir = BASE_EVIDENCE_DIR / safe_folder_name
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        await update.message.reply_text(f"Folder aktif disetel ke: '{safe_folder_name}'\nSilakan kirim foto/file.")
    except Exception as e:
        await update.message.reply_text(f"Gagal membuat folder: {e}")

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in user_folders:
        await update.message.reply_text("Anda belum memilih folder. Gunakan /folder <nama> terlebih dahulu.")
        return

    folder_name = user_folders[user_id]
    target_dir = BASE_EVIDENCE_DIR / folder_name
    
    # Get file object
    if update.message.document:
        file_obj = await update.message.document.get_file()
        file_name = update.message.document.file_name
    elif update.message.photo:
        # Photos come in different sizes, take the largest
        file_obj = await update.message.photo[-1].get_file()
        # Create a name for the photo (timestamp or ID)
        file_name = f"photo_{update.message.id}.jpg"
    else:
        return

    save_path = target_dir / file_name
    
    try:
        await file_obj.download_to_drive(save_path)
        await update.message.reply_text(f"Berhasil disimpan di folder '{folder_name}'")
    except Exception as e:
        logging.error(f"Error saving file: {e}")
        await update.message.reply_text("Gagal menyimpan file.")

if __name__ == '__main__':
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token or token == "paste_your_token_here":
        print("ERROR: Token belum di-set di file .env")
        exit(1)

    application = ApplicationBuilder().token(token).build()
    
    start_handler = CommandHandler('start', start)
    folder_handler = CommandHandler('folder', set_folder)
    # Handle docs and photos
    file_handler = MessageHandler(filters.DOCUMENT | filters.PHOTO, handle_document)

    application.add_handler(start_handler)
    application.add_handler(folder_handler)
    application.add_handler(file_handler)

    print("Bot sedang berjalan...")
    application.run_polling()

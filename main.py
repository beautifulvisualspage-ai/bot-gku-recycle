import telebot
import requests
from telebot import types

# 1. MASUKKAN TOKEN BOT TELEGRAM KAMU
TOKEN = '8979172258:AAEAggu4Bq90Mcg1FhxAcrTiRXPlFOpjlUg'
bot = telebot.TeleBot(TOKEN)

# 2. PASTE LINK URL GOOGLE SHEETS KAMU DI SINI
WEBAPP_URL = 'https://script.google.com/macros/s/AKfycbwAdOEFZk0BBqGSGDWOGiEdDAXYRsvKmd1rx-VshdSIaclhGPqv_d0IcmJ5F8xPFFOY/exec'

# 3. GANTI DENGAN ID TELEGRAM KAMU
ADMIN_ID = 123456789

user_sessions = {}

# Fungsi bantuan untuk memotong alur jika user mengetik command lain (Auto-cancel)
def cek_jika_command(message):
    if message.text and message.text.startswith('/'):
        chat_id = message.chat.id
        if chat_id in user_sessions:
            del user_sessions[chat_id]

        # Alihkan langsung ke command yang diketik
        if message.text == '/ranking':
            lihat_ranking(message)
        elif message.text in ['/start', '/help']:
            send_welcome(message)
        elif message.text == '/setor':
            mulai_setor(message)
        elif message.text == '/cekfoto':
            cek_foto_admin(message)
        else:
            bot.reply_to(message, "Perintah tidak dikenali. Ketik /setor atau /ranking.")
        return True
    return False

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "LEADERBOARD RECYCLE GKU 2 ITB JATINANGOR\n\n"
                          "Yuk kumpulkan botol plastikmu di mesin GKU 2, raih poin tertinggi, dan dapatkan Tumbler!\n\n"
                          "Menu Perintah:\n"
                          "/setor - Mulai laporkan setoran botol\n"
                          "/ranking - Lihat papan peringkat")

@bot.message_handler(commands=['setor'])
def mulai_setor(message):
    chat_id = message.chat.id
    user_sessions[chat_id] = {}

    bot.send_message(chat_id, "⏳ Memeriksa status pendaftaran kamu...")

    try:
        response = requests.post(WEBAPP_URL, json={"action": "check_user", "telegramId": str(chat_id)})
        user_status = response.json()

        if user_status.get("registered"):
            user_sessions[chat_id]['nama'] = user_status['nama']
            user_sessions[chat_id]['nim'] = user_status['nim']

            bot.send_message(chat_id, f"Halo {user_status['nama']} ({user_status['nim']}), yuk lanjut setor botol lagi!")
            msg = bot.send_message(chat_id, "Silakan kirim *FOTO* sebagai bukti botol yang dimasukkan ke mesin:\n"
                                            "(Atau ketik perintah lain seperti /ranking untuk membatalkan)")
            bot.register_next_step_handler(msg, proses_foto)
        else:
            msg = bot.send_message(chat_id, "Ini setoran pertamamu. Silakan masukkan Nama Lengkap kamu untuk validasi data:")
            bot.register_next_step_handler(msg, proses_nama)

    except Exception as e:
        bot.send_message(chat_id, "❌ Gagal terhubung ke database untuk verifikasi akun.")

def proses_nama(message):
    if cek_jika_command(message): return

    chat_id = message.chat.id
    if chat_id not in user_sessions: return
    user_sessions[chat_id]['nama'] = message.text

    msg = bot.reply_to(message, f"Halo {message.text}, sekarang masukkan NIM kamu:")
    bot.register_next_step_handler(msg, proses_nim)

def proses_nim(message):
    if cek_jika_command(message): return

    chat_id = message.chat.id
    if chat_id not in user_sessions: return
    user_sessions[chat_id]['nim'] = message.text

    msg = bot.reply_to(message, "Sekarang, silakan kirim *FOTO* sebagai bukti botol yang dimasukkan ke mesin:\n"
                                "(Atau ketik perintah lain jika ingin membatalkan)")
    bot.register_next_step_handler(msg, proses_foto)

def proses_foto(message):
    if cek_jika_command(message): return

    chat_id = message.chat.id
    if chat_id not in user_sessions: return

    if message.content_type == 'photo':
        user_sessions[chat_id]['file_id'] = message.photo[-1].file_id

        msg = bot.reply_to(message, "Foto bukti diterima. Sekarang masukkan **jumlah botol** yang kamu setorkan:")
        bot.register_next_step_handler(msg, proses_jumlah)
    else:
        msg = bot.reply_to(message, "❌ Format salah. Kamu harus mengirimkan FOTO BUKTI.\n\n"
                                    "Silakan kirim ulang foto bukti kamu, atau ketik perintah lain untuk membatalkan:")
        bot.register_next_step_handler(msg, proses_foto)

def proses_jumlah(message):
    if cek_jika_command(message): return

    chat_id = message.chat.id
    if chat_id not in user_sessions: return

    try:
        jumlah = int(message.text)
        sesi = user_sessions[chat_id]

        bot.send_message(chat_id, "⏳ Sedang mengunggah data ke Google Sheets...")

        file_id = sesi['file_id']
        file_info = bot.get_file(file_id)
        file_path = file_info.file_path

        direct_url = f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"

        payload = {
            "action": "save_setor",
            "telegramId": str(chat_id),
            "nama": sesi['nama'],
            "nim": sesi['nim'],
            "jumlahBotol": jumlah,
            "directUrl": direct_url
        }

        response = requests.post(WEBAPP_URL, json=payload)
        if response.status_code == 200:
            poin_baru = jumlah * 10
            bot.reply_to(message, f"🎉 Setoran Berhasil Dicatat di Google Sheets! 🎉\n\n"
                                  f"👤 Nama: {sesi['nama']}\n"
                                  f"🆔 NIM: {sesi['nim']}\n"
                                  f"🍾 Jumlah: {jumlah} Botol\n"
                                  f"💰 Poin Baru: +{poin_baru} Poin\n\n"
                                  f"Terima kasih sudah menjaga kebersihan GKU 2 Jatinangor!\n\n"
                                  f"-------------------------\n"
                                  f"Ingin menyetor lagi? Ketik /setor\n"
                                  f"Lihat rank saat ini? Ketik /ranking")
        else:
            bot.reply_to(message, "❌ Gagal terhubung ke database Google Sheets.")

        del user_sessions[chat_id]

    except ValueError:
        msg = bot.reply_to(message, "❌ Mohon masukkan angka saja untuk jumlah botol. Berapa jumlahnya?")
        bot.register_next_step_handler(msg, proses_jumlah)
    except Exception as e:
        bot.reply_to(message, "❌ Terjadi kendala saat memproses link foto.")
        if chat_id in user_sessions: del user_sessions[chat_id]

@bot.message_handler(commands=['ranking'])
def lihat_ranking(message):
    bot.send_message(message.chat.id, "⏳ Mengambil peringkat terbaru dari Google Sheets...")
    try:
        response = requests.get(WEBAPP_URL)
        rank_data = response.json()

        if not rank_data:
            bot.send_message(message.chat.id, "Belum ada data setoran botol saat ini.\n\n"
                                              "-------------------------\n"
                                              "Ingin menyetor botol? Ketik /setor\n"
                                              "Kembali ke menu? Ketik /start")
            return

        text = "🏆 LEADERBOARD RECYCLE GKU 2 ITB 🏆\n\n"
        for i, user in enumerate(rank_data[:10], 1):
            text += f"{i}. {user['nama']} ({user['nim']}) - {user['poin']} Poin\n"

        text += "\n*Pemenang Tumbler diambil dari peringkat tertinggi di akhir periode!*\n\n"
        text += "-------------------------\n"
        text += "Ingin menyetor lagi? Ketik /setor\n"
        text += "Kembali ke menu utama? Ketik /start"

        bot.send_message(message.chat.id, text, parse_mode="Markdown")
    except Exception as e:
        bot.send_message(message.chat.id, "❌ Gagal memuat ranking dari Google Sheets.")

@bot.message_handler(commands=['cekfoto'])
def cek_foto_admin(message):
    if message.chat.id != ADMIN_ID:
        bot.reply_to(message, "Perintah tidak dikenali.")
        return
    bot.reply_to(message, "Untuk mengecek seluruh foto bukti mahasiswa secara real-time dan permanen, silakan langsung buka dokumen Google Sheets kamu pada kolom 'File ID Foto'!")

@bot.message_handler(func=lambda message: True)
def echo_all(message):
    chat_id = message.chat.id
    if chat_id not in user_sessions or not user_sessions[chat_id]:
        bot.reply_to(message, "Perintah tidak dikenali.\n\n"
                              "Silakan gunakan menu perintah berikut:\n"
                              "Ketik /setor jika ingin mengumpulkan botol\n"
                              "Ketik /ranking jika ingin melihat papan peringkat")

print("Bot Versi Final (Ramah User + Reminder Ranking) Aktif!")
bot.polling()

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)
import sqlite3
import pandas as pd
import pytesseract 
from PIL import Image
import re

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TOKEN = "8846186775:AAGA4O6Sl-ebd2oiMEcbSIsEoMJA86_rI0c"

# ======================
# DATABASE
# ======================

conn = sqlite3.connect("keuangan.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS transaksi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jenis TEXT,
    kategori TEXT,
    jumlah INTEGER,
    keterangan TEXT
)
""")

conn.commit()

# ======================
# COMMAND START
# ======================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Money Tracker Bot Aktif!"
    )

# ======================
# COMMAND MASUK
# ======================

async def masuk(update: Update, context: ContextTypes.DEFAULT_TYPE):

    jumlah = int(context.args[0])

    ket = " ".join(context.args[1:])

    kategori = "Pemasukan"

    cursor.execute(
        "INSERT INTO transaksi (jenis, kategori, jumlah, keterangan) VALUES (?, ?, ?, ?)",
        ("masuk", kategori, jumlah, ket)
    )

    conn.commit()

    await update.message.reply_text(
        f"Pemasukan Rp{jumlah} berhasil dicatat"
    )

# ======================
# AI KATEGORI
# ======================

def kategori_otomatis(teks):

    teks = teks.lower()

    if "makan" in teks or "bakso" in teks or "kopi" in teks:
        return "Makanan"

    elif "bensin" in teks or "pertalite" in teks:
        return "Transport"

    elif "listrik" in teks or "token" in teks:
        return "Tagihan"

    elif "game" in teks or "bioskop" in teks:
        return "Hiburan"

    else:
        return "Lainnya"

# ======================
# COMMAND KELUAR
# ======================

async def keluar(update: Update, context: ContextTypes.DEFAULT_TYPE):

    jumlah = int(context.args[0])

    ket = " ".join(context.args[1:])

    kategori = kategori_otomatis(ket)

    cursor.execute(
        "INSERT INTO transaksi (jenis, kategori, jumlah, keterangan) VALUES (?, ?, ?, ?)",
        ("keluar", kategori, jumlah, ket)
    )

    conn.commit()

    await update.message.reply_text(
        f"Pengeluaran Rp{jumlah} berhasil dicatat\nKategori: {kategori}"
    )

# ======================
# COMMAND SALDO
# ======================

async def saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute(
        "SELECT SUM(jumlah) FROM transaksi WHERE jenis='masuk'"
    )

    total_masuk = cursor.fetchone()[0]

    if total_masuk is None:
        total_masuk = 0

    cursor.execute(
        "SELECT SUM(jumlah) FROM transaksi WHERE jenis='keluar'"
    )

    total_keluar = cursor.fetchone()[0]

    if total_keluar is None:
        total_keluar = 0

    sisa = total_masuk - total_keluar

    await update.message.reply_text(
        f"Saldo sekarang: Rp{sisa}"
    )

# ======================
# COMMAND LAPORAN
# ======================

async def laporan(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute(
        "SELECT jenis, kategori, jumlah, keterangan FROM transaksi"
    )

    data = cursor.fetchall()

    if not data:
        await update.message.reply_text(
            "Belum ada transaksi"
        )
        return

    hasil = "LAPORAN KEUANGAN\n\n"

    total_masuk = 0
    total_keluar = 0

    for row in data:

        jenis = row[0]
        kategori = row[1]
        jumlah = row[2]
        ket = row[3]

        hasil += f"{jenis} | {kategori} | Rp{jumlah} | {ket}\n"

        if jenis == "masuk":
            total_masuk += jumlah

        elif jenis == "keluar":
            total_keluar += jumlah

    saldo_akhir = total_masuk - total_keluar

    hasil += "\n====================\n"
    hasil += f"Total Pemasukan : Rp{total_masuk}\n"
    hasil += f"Total Pengeluaran : Rp{total_keluar}\n"
    hasil += f"Saldo Akhir : Rp{saldo_akhir}"

    await update.message.reply_text(hasil)

# ======================
# COMMAND EXCEL
# ======================

async def excel(update: Update, context: ContextTypes.DEFAULT_TYPE):

    df = pd.read_sql_query(
        "SELECT * FROM transaksi",
        conn
    )

    nama_file = "laporan_keuangan.xlsx"

    df.to_excel(
        nama_file,
        index=False
    )

    await update.message.reply_document(
        document=open(nama_file, "rb")
    )

# ======================
# OCR STRUK
# ======================

async def baca_struk(update: Update, context: ContextTypes.DEFAULT_TYPE):

    photo = update.message.photo[-1]

    file = await context.bot.get_file(photo.file_id)

    await file.download_to_drive("struk.jpg")

    img = Image.open("struk.jpg")

    text = pytesseract.image_to_string(img)

    print(text)

    lines = text.splitlines()

    total = None

    for line in lines:

        line_lower = line.lower()

        if (
            "total" in line_lower
            or "jumlah" in line_lower
            or "grand total" in line_lower
        ):

            angka = re.findall(r'\d+', line)

            if angka:
                total = int("".join(angka))

    if total:

        cursor.execute(
            "INSERT INTO transaksi (jenis, kategori, jumlah, keterangan) VALUES (?, ?, ?, ?)",
            ("keluar", "OCR Struk", total, "Dari foto struk")
        )

        conn.commit()

        await update.message.reply_text(
            f"Total belanja terdeteksi: Rp{total}"
        )

    else:

        await update.message.reply_text(
            "Total tidak ditemukan"
        )

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("laporan", laporan))
app.add_handler(CommandHandler("excel", excel))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("masuk", masuk))
app.add_handler(CommandHandler("keluar", keluar))
app.add_handler(CommandHandler("saldo", saldo))
app.add_handler(
    MessageHandler(filters.PHOTO, baca_struk)
)

print("Bot berjalan...")

app.run_polling()
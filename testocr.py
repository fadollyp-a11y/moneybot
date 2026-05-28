import os
import pytesseract
from PIL import Image

print("Mulai program")

path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

print("Cek file exe:", os.path.exists(path))

pytesseract.pytesseract.tesseract_cmd = path

print("Buka gambar...")

img = Image.open("struk.jpg")

print("OCR proses...")

text = pytesseract.image_to_string(img)

print("=== HASIL ===")
print(text)
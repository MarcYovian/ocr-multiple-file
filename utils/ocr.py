from PIL import Image
import pytesseract


def ocr_core(image_data, lang='ind', psm=3, oem=3, whitelist=''):
    """
    Melakukan OCR pada data gambar yang sudah diproses menggunakan Tesseract.
    """
    if image_data is None:
        return "Error: Tidak ada data gambar untuk di-OCR."
    print("Memulai proses OCR dengan Tesseract...")
    try:
        # Pastikan gambar adalah Grayscale atau BGR untuk PIL, bukan biner dengan nilai selain 0 dan 255
        # Pytesseract bisa menangani gambar numpy secara langsung (biasanya Grayscale atau BGR)
        # Jika image_data sudah biner (0 dan 255), PIL.Image.fromarray bisa langsung
        pil_image = Image.fromarray(image_data) # Ini bisa jika formatnya tepat

        custom_config = f'--oem {oem} --psm {psm}'
        if whitelist:
            custom_config += f' -c tessedit_char_whitelist="{whitelist}"'

        text = pytesseract.image_to_string(pil_image, lang=lang, config=custom_config)
        print(f"Pytesseract config: {custom_config}")
        print("Proses OCR selesai.")
        return text
    except pytesseract.TesseractNotFoundError:
        print("Error: Tesseract tidak ditemukan. Pastikan sudah terinstal dan ada di PATH.")
        return "[Error OCR: Tesseract tidak ditemukan]"
    except Exception as e:
        # Dapatkan nama fungsi yang memanggil untuk debug
        # current_function_name = inspect.stack()[0][3]
        # calling_function_name = inspect.stack()[1][3]
        # print(f"Error saat melakukan OCR dipanggil dari
        # {calling_function_name} (fungsi saat ini: {current_function_name}): {e}")
        return f"[Error OCR: {e}]"
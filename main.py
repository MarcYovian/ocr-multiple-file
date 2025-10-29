import json
import logging
import os
import random
import shutil

import pytesseract

from core.config import settings
from services.ocr_service import OCRService

# Konfigurasi logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

ocr_service: OCRService = None

def init_ocr_service(ocr_svc_instance: ocr_service):
    """Fungsi helper untuk menginisialisasi service saat aplikasi dimulai."""
    global ocr_service
    ocr_service = ocr_svc_instance

def find_tesseract_path() -> str | None:
    """Fungsi helper untuk menemukan Tesseract di sistem."""
    found_path = shutil.which("tesseract")
    if found_path: return found_path
    default_path = "/usr/bin/tesseract" if os.name != "nt" else r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    return default_path if os.path.exists(default_path) else None


def split_data_for_testing(source_root, test_root, test_split_ratio=0.2):
    """
    Memindahkan sebagian file dari direktori sumber ke direktori pengujian.

    Args:
        source_root (str): Direktori root sumber (cth: 'new-data').
        test_root (str): Direktori root tujuan untuk data uji (cth: 'test-data').
        test_split_ratio (float): Persentase data yang akan dipindahkan untuk pengujian.
    """
    logging.info(f"Memulai proses pemisahan data. Rasio test: {test_split_ratio * 100}%.")

    # Buat direktori root untuk data uji jika belum ada
    if not os.path.exists(test_root):
        os.makedirs(test_root)
        logging.info(f"Direktori '{test_root}' telah dibuat.")

    # Iterasi melalui setiap sub-direktori di folder sumber
    for dir_name in os.listdir(source_root):
        source_dir_path = os.path.join(source_root, dir_name)

        if os.path.isdir(source_dir_path):
            files = [f for f in os.listdir(source_dir_path) if os.path.isfile(os.path.join(source_dir_path, f))]

            # Lewati jika tidak ada file di direktori
            if not files:
                logging.warning(f"Tidak ada file di '{source_dir_path}', dilewati.")
                continue

            # Acak urutan file untuk memastikan pemilihan yang non-bias
            random.shuffle(files)

            # Hitung jumlah file yang akan dipindahkan
            num_test_files = int(len(files) * test_split_ratio)

            if num_test_files == 0 and len(files) > 0:
                num_test_files = 1  # Pindahkan setidaknya satu file jika memungkinkan

            # Ambil daftar file yang akan dipindahkan
            files_to_move = files[:num_test_files]

            # Buat sub-direktori yang sesuai di folder pengujian
            test_dir_path = os.path.join(test_root, dir_name)
            if not os.path.exists(test_dir_path):
                os.makedirs(test_dir_path)

            # Pindahkan file
            for file_name in files_to_move:
                source_file_path = os.path.join(source_dir_path, file_name)
                dest_file_path = os.path.join(test_dir_path, file_name)
                try:
                    shutil.move(source_file_path, dest_file_path)
                    logging.info(f"Memindahkan '{file_name}' ke '{test_dir_path}'")
                except Exception as e:
                    logging.error(f"Gagal memindahkan {file_name}: {e}")

    logging.info("Proses pemisahan data selesai.")


def process_directory(root_dir):
    """Proses semua file dalam direktori dan subdirektori"""
    tesseract_path = find_tesseract_path()

    ocr_service_instance = OCRService(
        tesseract_cmd=tesseract_path,
        poppler_path=settings.POPPLER_PATH
    )

    init_ocr_service(ocr_service_instance)

    if ocr_service is None:
        logging.error("OCRService belum diinisialisasi.")
        exit(1)

    result = []

    for dir_name in os.listdir(root_dir):
        dir_path = os.path.join(root_dir, dir_name)

        if os.path.isdir(dir_path):
            if 'peminjaman' in dir_name.lower():
                doc_type = 'peminjaman'
            elif 'undangan' in dir_name.lower():
                doc_type = 'undangan'
            elif 'izin' in dir_name.lower():
                doc_type = 'perizinan'
            else:
                doc_type = dir_name

            for file_name in os.listdir(dir_path):
                file_path = os.path.join(dir_path, file_name)
                if os.path.isfile(file_path):
                    text = ocr_service.extract_text_from_file(file_path)
                    if text.get('text_for_ner') is not None:
                        result.append({
                            'type': doc_type,
                            'text': text.get('text_for_ner'),
                            'file_name': file_name
                        })

    return result


def set_data_label_studio(filename, output):
    # Daftar untuk menampung data yang sudah diformat
    data_label_studio = []

    # Membuka dan membaca file JSON asli
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data_asli = json.load(f)

        # Melakukan iterasi pada setiap dokumen di data asli
        for item in data_asli:
            if 'text' in item:
                # Membuat format baru yang sesuai untuk Label Studio
                item_baru = {
                    "data": {
                        "text": item['text']
                    }
                }
                data_label_studio.append(item_baru)

        # Menulis data yang sudah diformat ke file JSON baru
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(data_label_studio, f, ensure_ascii=False, indent=2)

        print(f"Konversi berhasil! File baru '{output}' telah dibuat dengan {len(data_label_studio)} dokumen.")
    except FileNotFoundError:
        print(
            f"Error: File '{filename}' tidak ditemukan. Pastikan file berada di folder yang sama dengan skrip.")
    except json.JSONDecodeError:
        print(f"Error: File '{filename}' bukan file JSON yang valid.")

def main():
    # Definisikan nama direktori
    source_directory = "new-data"
    # test_directory = "test-data"

    # 1. Pisahkan data: pindahkan 20% data dari 'new-data' ke 'test-data'
    # Anda bisa mengubah rasio di sini (misal: 0.3 untuk 30%)
    # split_data_for_testing(source_directory, test_directory, test_split_ratio=0.15)

    # 2. Proses OCR pada sisa data di 'new-data'
    # Fungsi process_directory sekarang akan berjalan pada data yang sudah dikurangi
    # extracted_data = process_directory(source_directory)

    # Simpan hasil OCR ke file JSON
    output_filename = "ocr-01072025.json"
    # with open(output_filename, "w", encoding="utf-8") as f:
    #     json.dump(extracted_data, f, ensure_ascii=False, indent=2)

    # print(f"Proses selesai. Hasil OCR disimpan dalam {output_filename}. Total dokumen diproses: {len(extracted_data)}")

    set_data_label_studio(filename=output_filename, output='data_untuk_label_studio.json')


if __name__ == '__main__':
    main()

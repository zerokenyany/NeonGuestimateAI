import os
import cv2
import numpy as np
import sqlite3
from datetime import datetime
from flask import Flask, request, render_template, jsonify, send_from_directory, send_file
from ultralytics import YOLO
import io

# --- Импорты для PDF ---
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader

# --- Импорт для Excel ---
import openpyxl
from openpyxl.drawing.image import Image as XLImage
from io import BytesIO

app = Flask(__name__)

# ---------- 1. Инициализация SQLite ----------
def init_db():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    # Создаём таблицу с полем original_filename (убраны комментарии внутри SQL)
    c.execute('''CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    filename TEXT,
                    original_filename TEXT,
                    person_count INTEGER
                )''')
    # Если колонка original_filename отсутствует, добавляем (для обратной совместимости)
    try:
        c.execute("ALTER TABLE requests ADD COLUMN original_filename TEXT")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()

init_db()

# ---------- 2. Загрузка модели ----------
model = YOLO('yolov8n.pt')

# Папка для сохранения результатов
STATIC_FOLDER = 'static'
os.makedirs(STATIC_FOLDER, exist_ok=True)

# ---------- 3. Главная страница ----------
@app.route('/')
def index():
    return render_template('index.html')

# ---------- 4. Обработка изображения ----------
@app.route('/process', methods=['POST'])
def process_image():
    if 'image' not in request.files:
        return jsonify({'error': 'Файл не загружен'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'Пустое имя файла'}), 400

    # Чтение изображения
    file_bytes = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    if img is None:
        return jsonify({'error': 'Не удалось прочитать изображение'}), 400

    # Детекция
    results = model(img)
    boxes = results[0].boxes
    person_boxes = [box for box in boxes if int(box.cls[0].item()) == 0]
    person_count = len(person_boxes)

    # Рисуем рамки только для людей
    output_img = img.copy()
    for box in person_boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        conf = box.conf[0].item()
        cv2.rectangle(output_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(output_img, f'person {conf:.2f}', (x1, y1-5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Сохраняем оригинал
    original_filename = f'original_{timestamp}.jpg'
    original_path = os.path.join(STATIC_FOLDER, original_filename)
    cv2.imwrite(original_path, img)

    # Сохраняем результат
    result_filename = f'result_{timestamp}.jpg'
    result_path = os.path.join(STATIC_FOLDER, result_filename)
    cv2.imwrite(result_path, output_img)

    # ---------- Сохраняем запись в БД ----------
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("INSERT INTO requests (timestamp, filename, original_filename, person_count) VALUES (?, ?, ?, ?)",
              (datetime.now().isoformat(), result_filename, original_filename, person_count))
    conn.commit()
    conn.close()

    return jsonify({
        'count': person_count,
        'image_url': f'/static/{result_filename}'
    })

# ---------- 5. Отдача статики ----------
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(STATIC_FOLDER, filename)

# ---------- 6. Генерация PDF-отчёта с изображениями ----------
@app.route('/report')
def generate_report():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("SELECT id, timestamp, original_filename, filename, person_count FROM requests ORDER BY timestamp DESC")
    rows = c.fetchall()
    conn.close()

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 20 * mm

    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    pdfmetrics.registerFont(TTFont('DejaVu', font_path))
    pdf.setFont('DejaVu', 16)

    pdf.drawString(20 * mm, y, "Отчёт по подсчёту гостей в кафе")
    y -= 10 * mm

    pdf.setFont('DejaVu', 12)
    pdf.drawString(20 * mm, y, f"Дата генерации: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    y -= 10 * mm

    if not rows:
        pdf.drawString(20 * mm, y, "Нет записей в истории.")
    else:
        for row in rows:
            if y < 70 * mm:
                pdf.showPage()
                y = height - 20 * mm
                pdf.setFont('DejaVu', 10)

            pdf.setFont('DejaVu', 10)
            pdf.drawString(20 * mm, y, f"Запись #{row[0]} | Время: {row[1][:19]} | Гостей: {row[4]}")
            y -= 6 * mm

            orig_path = os.path.join(STATIC_FOLDER, row[2]) if row[2] else None
            res_path = os.path.join(STATIC_FOLDER, row[3]) if row[3] else None

            if orig_path and res_path and os.path.exists(orig_path) and os.path.exists(res_path):
                try:
                    img_orig = ImageReader(orig_path)
                    img_res = ImageReader(res_path)
                    img_width = 80 * mm
                    img_height = 60 * mm

                    pdf.drawImage(img_orig, 20 * mm, y - img_height,
                                  width=img_width, height=img_height,
                                  preserveAspectRatio=True, anchor='c')
                    pdf.drawImage(img_res, 20 * mm + img_width + 10 * mm, y - img_height,
                                  width=img_width, height=img_height,
                                  preserveAspectRatio=True, anchor='c')

                    pdf.setFont('DejaVu', 8)
                    pdf.drawString(20 * mm + 10 * mm, y - img_height - 5 * mm, "Оригинал")
                    pdf.drawString(20 * mm + img_width + 10 * mm + 10 * mm, y - img_height - 5 * mm, "Обработанное")

                    y -= (img_height + 10 * mm)
                except Exception as e:
                    pdf.drawString(20 * mm, y - 10 * mm, f"Ошибка загрузки изображений для записи #{row[0]}")
                    y -= 15 * mm
            else:
                pdf.drawString(20 * mm, y - 10 * mm, f"Изображения отсутствуют для записи #{row[0]}")
                y -= 15 * mm

            y -= 5 * mm

    pdf.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name='report.pdf', mimetype='application/pdf')

# ---------- 7. Экспорт в Excel с изображениями ----------
@app.route('/export_excel')
def export_excel():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    c.execute("SELECT id, timestamp, original_filename, filename, person_count FROM requests ORDER BY timestamp DESC")
    rows = c.fetchall()
    conn.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Статистика"

    headers = ["№", "Время", "Кол-во гостей", "Оригинал", "Результат"]
    for col, header in enumerate(headers, start=1):
        ws.cell(row=1, column=col, value=header)

    for row_idx, row in enumerate(rows, start=2):
        ws.cell(row=row_idx, column=1, value=row[0])
        ws.cell(row=row_idx, column=2, value=row[1][:19])
        ws.cell(row=row_idx, column=3, value=row[4])
        ws.cell(row=row_idx, column=4, value=row[2] if row[2] else "")
        ws.cell(row=row_idx, column=5, value=row[3] if row[3] else "")

    for col in ws.columns:
        max_length = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[col_letter].width = min(max_length + 2, 30)

    ws_img = wb.create_sheet("Изображения")
    row_img = 1
    for idx, row in enumerate(rows):
        ws_img.cell(row=row_img, column=1, value=f"Запись #{row[0]} | Время: {row[1][:19]} | Гостей: {row[4]}")
        row_img += 1

        orig_path = os.path.join(STATIC_FOLDER, row[2]) if row[2] else None
        res_path = os.path.join(STATIC_FOLDER, row[3]) if row[3] else None

        if orig_path and res_path and os.path.exists(orig_path) and os.path.exists(res_path):
            try:
                img_orig = XLImage(orig_path)
                img_res = XLImage(res_path)
                img_orig.width = 200
                img_orig.height = 150
                img_res.width = 200
                img_res.height = 150

                ws_img.add_image(img_orig, f'A{row_img}')
                ws_img.add_image(img_res, f'D{row_img}')
            except Exception as e:
                ws_img.cell(row=row_img, column=1, value=f"Ошибка вставки изображений для записи #{row[0]}")
            row_img += 20
        else:
            ws_img.cell(row=row_img, column=1, value=f"Изображения отсутствуют для записи #{row[0]}")
            row_img += 2

    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    return send_file(excel_file, as_attachment=True, download_name='history.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

# ---------- 8. Запуск сервера ----------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

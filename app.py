import os
import cv2
import json
import numpy as np
import sqlite3
from datetime import datetime
from flask import Flask, request, render_template, jsonify, send_file
from flask_cors import CORS
from model_loader import load_model
from utils import generate_pdf_report

app = Flask(__name__)
CORS(app)
os.makedirs('static', exist_ok=True)

model = load_model()

conn = sqlite3.connect('history.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                filename TEXT,
                result_count INTEGER,
                result_json TEXT
            )''')
conn.commit()
conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_image():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'Файл не загружен'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'Файл не выбран'}), 400

        filename = file.filename

        img_bytes = file.read()
        if not img_bytes:
            return jsonify({'error': 'Ничего не найдено'}), 400

        np_arr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if img is None:
            return jsonify({'error': 'Изображение не подходит'}), 400

        results = model(img, conf=0.25) #можно менять 
        persons = []
        boxes = results[0].boxes
        img_h, img_w = img.shape[:2]
        min_area = (img_w * img_h) * 0.0002 #можно менять

        for box in boxes:
            if int(box.cls[0]) == 0:
                xyxy = box.xyxy[0].tolist()
                x1, y1, x2, y2 = map(int, xyxy)
                area = (x2 - x1) * (y2 - y1)
                if area < min_area:
                    continue
                conf = float(box.conf[0])
                persons.append({
                    'bbox': xyxy,
                    'confidence': conf
                })

        count = len(persons)

        output_img = img.copy()
        for p in persons:
            x1, y1, x2, y2 = map(int, p['bbox'])
            conf = p['confidence']
            cv2.rectangle(output_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = f"person {conf:.2f}"
            cv2.putText(output_img, label, (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        out_path = 'static/result.jpg'
        cv2.imwrite(out_path, output_img)

        conn = sqlite3.connect('history.db')
        c = conn.cursor()
        c.execute(
            "INSERT INTO requests (timestamp, filename, result_count, result_json) VALUES (?, ?, ?, ?)",
            (datetime.now().isoformat(), filename, count, json.dumps(persons))
        )
        conn.commit()
        conn.close()

        return jsonify({'count': count, 'image_url': '/static/result.jpg'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/history')
def show_history():
    try:
        conn = sqlite3.connect('history.db')
        c = conn.cursor()
        rows = c.execute(
            "SELECT id, timestamp, filename, result_count FROM requests ORDER BY id DESC LIMIT 50"
        ).fetchall()
        conn.close()
        return render_template('history.html', rows=rows)
    except Exception as e:
        return f"Ошибка: {e}"

@app.route('/report')
def download_report():
    try:
        pdf_path = generate_pdf_report()
        return send_file(pdf_path, as_attachment=True, download_name='report.pdf')
    except Exception as e:
        return f"Ошибка создания отчёта: {e}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
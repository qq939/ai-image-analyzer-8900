#!/usr/bin/env python3
"""
AI Image Analyzer 8900 - 基于 Ollama Vision Model 的图像分析服务
通过配置文件动态调整模型和提示词
特性：AI 回复中将井号(#)和星号(*)替换为换行符，速率限制
"""
import os
import time
import json
import base64
import requests
from flask import Flask, jsonify, request, render_template, send_from_directory
from threading import Thread

app = Flask(__name__, static_folder='static')

UPLOAD_FOLDER = '/app/data/uploads'
OUTPUT_FOLDER = '/app/data/outputs'
CONFIG_FOLDER = '/app/config'
LOG_FOLDER = '/app/logs'
OLLAMA_URL = 'http://192.168.0.209:11434'

def get_model_name():
    model_file = os.path.join(CONFIG_FOLDER, 'model.txt')
    if os.path.exists(model_file):
        with open(model_file, 'r', encoding='utf-8') as f:
            model = f.read().strip()
            if model:
                return model
    return 'qwen3-vl:8b'

MODEL_NAME = get_model_name()

current_prompt_FILE = os.path.join(CONFIG_FOLDER, 'prompt.txt')
if os.path.exists(current_prompt_FILE):
    with open(current_prompt_FILE, 'r', encoding='utf-8') as f:
        current_prompt = f.read().strip()
else:
    current_prompt = "读取屏幕文字，分析当前趋势给出恰当建议（用中文）。"

IMAGE_COUNT = 0
HISTORY_STACK = []

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(CONFIG_FOLDER, exist_ok=True)
os.makedirs(LOG_FOLDER, exist_ok=True)

CURRENT_IMAGE = {
    'filename': None,
    'filepath': None,
    'description': None,
    'model': None,
    'time': None,
    'start_time': None,
    'end_time': None
}

REPLACE_SYMBOLS = True
AI_RATE_LIMIT = 120
LAST_AI_CALL_TIME = 0


def format_description(text, replace_symbols=True):
    if not text:
        return text

    if not replace_symbols:
        lines = []
        for line in text.split('\n'):
            stripped = line.strip()
            if stripped:
                lines.append(stripped)

        result = []
        prev_empty = False
        for line in lines:
            if line == '':
                if not prev_empty:
                    result.append('')
                    prev_empty = True
            else:
                result.append(line)
                prev_empty = False

        return '\n'.join(result)

    text = text.replace('###', '\n')
    text = text.replace('##', '\n')
    text = text.replace('#', '\n')
    text = text.replace('*', '\n')
    text = text.replace('+', chr(10))

    lines = []
    for line in text.split('\n'):
        stripped = line.strip()
        if stripped:
            lines.append(stripped)

    result = []
    prev_empty = False
    for line in lines:
        if line == '':
            if not prev_empty:
                result.append('')
                prev_empty = True
        else:
            result.append(line)
            prev_empty = False

    return '\n'.join(result)


def save_history_to_file(filename, description, model, elapsed, timestamp=None):
    try:
        log_file = os.path.join(LOG_FOLDER, 'history.json')
        history_list = []

        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                history_list = json.load(f)

        record_time = timestamp if timestamp else int(time.time())

        history_list.insert(0, {
            'filename': filename,
            'description': description,
            'model': model,
            'elapsed': elapsed,
            'time': record_time
        })

        history_list = history_list[:25]

        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(history_list, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"保存历史记录失败: {e}")


def get_prompt():
    prompt_file = os.path.join(CONFIG_FOLDER, 'prompt.txt')
    if os.path.exists(prompt_file):
        with open(prompt_file, 'r', encoding='utf-8') as f:
            return f.read().strip()
    return "读取屏幕文字，分析当前趋势给出恰当建议（用中文）。"


def analyze_image(image_path, replace_symbols=None):
    global IMAGE_COUNT

    IMAGE_COUNT += 1

    if replace_symbols is None:
        replace_symbols = REPLACE_SYMBOLS

    current_prompt = get_prompt()
    current_model = get_model_name()

    start_time = time.time()

    try:
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        from PIL import Image
        img = Image.open(image_path)
        img = img.convert('RGB')

        compressed_path = image_path.replace('.png', '_compressed.jpg').replace('.jpg', '_compressed.jpg')
        img.save(compressed_path, 'JPEG', quality=85)

        with open(compressed_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        os.remove(compressed_path)

        payload = {
            "model": current_model,
            "prompt": current_prompt,
            "images": [image_data],
            "stream": False
        }

        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=120
        )

        if response.status_code == 200:
            result = response.json()
            description = result.get('response', '')
        else:
            description = f"Ollama Error: {response.status_code}"

        elapsed = round(time.time() - start_time, 1)
        CURRENT_IMAGE['end_time'] = time.time()
        timestamp = int(time.time())

        description = format_description(description, replace_symbols)

        return {
            'description': description,
            'model': current_model,
            'elapsed': elapsed,
            'timestamp': timestamp
        }

    except Exception as e:
        CURRENT_IMAGE['end_time'] = time.time()
        err_msg = f"分析失败: {str(e)}"
        err_msg = format_description(err_msg, replace_symbols)
        timestamp = int(time.time())
        return {'description': err_msg, 'model': current_model, 'elapsed': 0, 'timestamp': timestamp}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/current')
def get_current():
    elapsed = 0
    if CURRENT_IMAGE.get('end_time') and CURRENT_IMAGE.get('start_time'):
        elapsed = round(CURRENT_IMAGE['end_time'] - CURRENT_IMAGE['start_time'], 1)
    elif CURRENT_IMAGE.get('start_time'):
        elapsed = round(time.time() - CURRENT_IMAGE['start_time'], 1)

    return jsonify({
        'filename': CURRENT_IMAGE['filename'],
        'description': CURRENT_IMAGE['description'],
        'model': CURRENT_IMAGE.get('model', ''),
        'elapsed': elapsed,
        'timestamp': CURRENT_IMAGE.get('time'),
        'history': HISTORY_STACK
    })


@app.route('/api/image', methods=['POST'])
def upload_image():
    global CURRENT_IMAGE, LAST_AI_CALL_TIME

    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'Empty filename'}), 400

    replace_symbols = request.form.get('replace_symbols', 'true').lower() == 'true'

    timestamp = int(time.time())
    ext = os.path.splitext(file.filename)[1] or '.jpg'
    filename = f"{timestamp}{ext}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    CURRENT_IMAGE['filename'] = filename
    CURRENT_IMAGE['filepath'] = filepath
    CURRENT_IMAGE['time'] = timestamp
    CURRENT_IMAGE['description'] = ''
    CURRENT_IMAGE['model'] = None
    CURRENT_IMAGE['start_time'] = time.time()
    CURRENT_IMAGE['end_time'] = None

    current_time = time.time()
    time_since_last_ai = current_time - LAST_AI_CALL_TIME
    should_call_ai = time_since_last_ai >= AI_RATE_LIMIT

    print(f"[RateLimit] 距上次AI调用: {time_since_last_ai:.1f}秒, 调用AI: {should_call_ai}")

    if should_call_ai:
        LAST_AI_CALL_TIME = current_time

        def analyze_async():
            result = analyze_image(filepath, replace_symbols)
            CURRENT_IMAGE['description'] = result.get('description', '')
            CURRENT_IMAGE['model'] = result.get('model', '')
            CURRENT_IMAGE['end_time'] = time.time()

            HISTORY_STACK.insert(0, {
                'filename': filename,
                'description': CURRENT_IMAGE['description'],
                'model': CURRENT_IMAGE['model'],
                'elapsed': result.get('elapsed', 0),
                'time': timestamp,
                'timestamp': timestamp
            })
            if len(HISTORY_STACK) > 25:
                HISTORY_STACK.pop()

            save_history_to_file(
                filename,
                CURRENT_IMAGE['description'],
                CURRENT_IMAGE['model'],
                result.get('elapsed', 0),
                timestamp
            )

        thread = Thread(target=analyze_async)
        thread.start()

        return_json = {
            'success': True,
            'filename': filename,
            'description': '',
            'model': None,
            'elapsed': 0,
            'timestamp': timestamp,
            'history': HISTORY_STACK,
            'ai_called': True,
            'cooldown': False,
            'cooldown_remaining': 0
        }
    else:
        CURRENT_IMAGE['description'] = '⏳ 等待冷却中...'
        CURRENT_IMAGE['model'] = None
        CURRENT_IMAGE['end_time'] = None

        return_json = {
            'success': True,
            'filename': filename,
            'description': '⏳ 等待冷却中...',
            'model': None,
            'elapsed': 0,
            'timestamp': timestamp,
            'history': HISTORY_STACK,
            'ai_called': False,
            'cooldown': True,
            'cooldown_remaining': round(AI_RATE_LIMIT - time_since_last_ai, 1)
        }

    return jsonify(return_json)


@app.route('/api/settings', methods=['POST'])
def update_settings():
    global REPLACE_SYMBOLS

    data = request.get_json() or {}
    if 'replace_symbols' in data:
        REPLACE_SYMBOLS = bool(data['replace_symbols'])

    return jsonify({'success': True, 'replace_symbols': REPLACE_SYMBOLS})


@app.route('/api/settings')
def get_settings():
    return jsonify({'replace_symbols': REPLACE_SYMBOLS})


@app.route('/api/rate_limit', methods=['POST'])
def set_rate_limit():
    global AI_RATE_LIMIT
    data = request.get_json()
    if data and 'rate_limit' in data:
        AI_RATE_LIMIT = int(data['rate_limit'])
    return jsonify({'success': True, 'rate_limit': AI_RATE_LIMIT})


@app.route('/api/rate_limit')
def get_rate_limit():
    return jsonify({'rate_limit': AI_RATE_LIMIT})


@app.route('/api/model')
def get_model():
    current_model = get_model_name()
    return jsonify({'model': current_model})


@app.route('/api/model', methods=['POST'])
def set_model():
    data = request.get_json()
    if data and 'model' in data:
        model = data['model']
        valid_models = ['qwen3-vl:30b', 'qwen3-vl:8b']
        if model not in valid_models:
            return jsonify({'success': False, 'error': f'无效的模型: {model}'}), 400

        model_file = os.path.join(CONFIG_FOLDER, 'model.txt')
        with open(model_file, 'w', encoding='utf-8') as f:
            f.write(model)

    return jsonify({'success': True, 'model': get_model_name()})


@app.route('/data/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8900, debug=False)
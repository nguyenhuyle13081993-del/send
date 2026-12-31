import os, random, string, time, threading
from flask import Flask, request, jsonify, send_file, render_template_string

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
items_db = {}

def cleanup_loop():
    while True:
        now = time.time()
        for code in list(items_db.keys()):
            if now - items_db[code]['time'] > 600:
                if items_db[code]['type'] == 'file':
                    path = items_db[code]['path']
                    if os.path.exists(path):
                        os.remove(path)
                del items_db[code]
        time.sleep(15)

threading.Thread(target=cleanup_loop, daemon=True).start()

HTML = '''
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Send Flash - Nguyễn Huy Lê</title>
<style>
  * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  body { background: #f1f5f9; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 16px; }
  .card { background: #fff; width: 100%; max-width: 430px; border-radius: 22px; padding: 24px; box-shadow: 0 12px 32px rgba(0,0,0,0.08); text-align: center; overflow: hidden; }
  
  /* Logo Gà Trống */
  .rooster-wrap { margin-bottom: 10px; }
  .rooster-svg { width: 82px; height: 82px; filter: drop-shadow(0 4px 6px rgba(234, 88, 12, 0.25)); }

  /* Chữ chạy nhiều màu */
  .marquee-wrap { background: #0f172a; padding: 10px 0; border-radius: 12px; margin-bottom: 18px; overflow: hidden; white-space: nowrap; box-shadow: inset 0 2px 6px rgba(0,0,0,0.3); }
  .marquee-text {
    display: inline-block; padding-left: 100%; font-weight: 800; font-size: 16px; letter-spacing: 0.5px;
    background: linear-gradient(90deg, #ff3b30, #ff9500, #ffcc00, #34c759, #00c7be, #007aff, #af52de, #ff2d55);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: marquee 11s linear infinite, rainbow 3s linear infinite;
  }
  @keyframes marquee { 0% { transform: translate(0, 0); } 100% { transform: translate(-100%, 0); } }
  @keyframes rainbow { 0% { background-position: 0% center; } 100% { background-position: 200% center; } }

  /* Tabs chuyển chế độ */
  .tabs { display: flex; background: #e2e8f0; border-radius: 12px; padding: 4px; margin-bottom: 16px; }
  .tab { flex: 1; padding: 9px; border-radius: 9px; font-size: 14px; font-weight: 600; color: #475569; cursor: pointer; transition: 0.2s; }
  .tab.active { background: #fff; color: #2563eb; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }

  /* Ô chọn file */
  .upload-box { border: 2px dashed #94a3b8; border-radius: 16px; height: 155px; display: flex; flex-direction: column; justify-content: center; align-items: center; cursor: pointer; transition: 0.2s; background: #f8fafc; }
  .upload-box:hover { border-color: #2563eb; background: #eff6ff; }
  .plus { font-size: 52px; color: #2563eb; line-height: 1; font-weight: 300; }
  .upload-text { margin-top: 8px; font-size: 14px; color: #64748b; padding: 0 12px; }

  /* Thanh tiến trình % */
  .progress-wrap { display: none; margin-top: 14px; }
  .progress-bar-bg { width: 100%; height: 12px; background: #e2e8f0; border-radius: 99px; overflow: hidden; }
  .progress-bar-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #2563eb, #06b6d4); transition: width 0.15s; }
  .progress-label { font-size: 13px; font-weight: 700; color: #1d4ed8; margin-top: 6px; }

  /* Khung nhập văn bản */
  .text-send-box { display: none; }
  textarea { width: 100%; height: 115px; padding: 12px; border: 2px solid #cbd5e1; border-radius: 12px; font-size: 14px; resize: none; outline: none; }
  textarea:focus { border-color: #2563eb; }
  .btn-send-text { width: 100%; margin-top: 10px; padding: 12px; background: #2563eb; color: #fff; border: none; border-radius: 12px; font-size: 15px; font-weight: 600; cursor: pointer; }

  /* Hiển thị mã code */
  .code-display { margin-top: 16px; padding: 14px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 14px; display: none; }
  .code-num { font-size: 38px; font-weight: 800; letter-spacing: 8px; color: #1d4ed8; margin: 4px 0; }

  .divider { margin: 22px 0; border-top: 1px solid #e2e8f0; position: relative; }
  .divider span { background: #fff; padding: 0 12px; color: #94a3b8; font-size: 12px; font-weight: 700; position: relative; top: -9px; }

  /* Ô nhập code nhận */
  .input-group { display: flex; gap: 8px; }
  input[type="text"] { flex: 1; padding: 13px; font-size: 20px; text-align: center; letter-spacing: 6px; font-weight: 700; border: 2px solid #cbd5e1; border-radius: 12px; outline: none; }
  input[type="text"]:focus { border-color: #2563eb; }
  .btn-find { padding: 0 22px; background: #2563eb; color: #fff; border: none; border-radius: 12px; font-size: 15px; font-weight: 600; cursor: pointer; }
  .btn-find:hover { background: #1d4ed8; }

  /* Kết quả nhận */
  .result-box { margin-top: 16px; padding: 14px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 14px; display: none; text-align: left; }
  .file-name { font-size: 14px; font-weight: 600; color: #166534; word-break: break-all; margin-bottom: 10px; text-align: center; }
  .received-text { background: #fff; border: 1px solid #86efac; padding: 10px; border-radius: 10px; font-size: 14px; color: #1e293b; white-space: pre-wrap; word-break: break-word; max-height: 150px; overflow-y: auto; margin-bottom: 10px; }
  .btn-action { display: block; width: 100%; padding: 12px; background: #16a34a; color: #fff; text-align: center; text-decoration: none; border: none; border-radius: 10px; font-weight: 600; font-size: 15px; cursor: pointer; }
  .note { font-size: 12px; color: #64748b; margin-top: 8px; text-align: center; }
</style>
</head>
<body>
<div class="card">
  <!-- Hình con gà trống rực rỡ -->
  <div class="rooster-wrap">
    <svg class="rooster-svg" viewBox="0 0 120 120" xmlns="http://w3.org">
      <!-- Đuôi gà nhiều màu -->
      <path d="M40 75 C15 65, 10 35, 30 25 C22 42, 28 58, 45 68 Z" fill="#16a34a"/>
      <path d="M38 78 C10 75, 5 50, 20 38 C16 54, 24 66, 42 72 Z" fill="#0284c7"/>
      <path d="M42 82 C15 88, 12 68, 24 55 C22 68, 30 76, 46 78 Z" fill="#7c3aed"/>
      <!-- Chân gà -->
      <path d="M58 92 L55 110 M55 110 L48 113 M55 110 L62 113" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
      <path d="M70 92 L72 110 M72 110 L66 113 M72 110 L79 113" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
      <!-- Thân & cổ gà -->
      <path d="M40 72 C40 52, 62 48, 72 34 C78 24, 90 25, 92 36 C94 48, 86 60, 84 74 C82 90, 62 96, 48 90 C40 86, 38 80, 40 72 Z" fill="#ea580c"/>
      <!-- Lông cổ vàng rực -->
      <path d="M72 34 C78 24, 90 25, 92 36 C93 44, 88 52, 82 56 L76 50 L72 56 L68 48 Z" fill="#facc15"/>
      <!-- Cánh gà -->
      <path d="M50 66 C60 58, 76 62, 74 76 C72 86, 54 86, 48 76 Z" fill="#dc2626"/>
      <!-- Mào gà đỏ chót -->
      <path d="M74 26 C72 16, 78 14, 81 20 C83 12, 90 13, 89 21 C94 16, 98 21, 92 27 Z" fill="#ef4444"/>
      <!-- Tích gà dưới mỏ -->
      <path d="M90 38 C94 42, 92 49, 87 47 C85 45, 86 40, 90 38 Z" fill="#ef4444"/>
      <!-- Mỏ gà -->
      <polygon points="92,31 105,34 92,38" fill="#f59e0b"/>
      <!-- Mắt gà -->
      <circle cx="85" cy="31" r="2.5" fill="#0f172a"/>
      <circle cx="85.8" cy="30.2" r="0.8" fill="#fff"/>
    </svg>
  </div>

  <!-- Dòng chữ chạy nhiều màu -->
  <div class="marquee-wrap">
    <div class="marquee-text">✨ Nguyễn Huy Lê xin chào các bạn! ✨</div>
  </div>

  <!-- Tab chọn gửi File hoặc gửi Văn bản -->
  <div class="tabs">
    <div class="tab active" id="tabFile" onclick="switchTab('file')">📁 Gửi File</div>
    <div class="tab" id="tabText" onclick="switchTab('text')">📝 Gửi Văn Bản</div>
  </div>

  <!-- Khu vực Gửi File -->
  <div id="fileSection">
    <div class="upload-box" onclick="document.getElementById('fileInput').click()">
      <div class="plus">+</div>
      <div class="upload-text" id="uploadStatus">Bấm vào ô vuông để chọn file</div>
      <input type="file" id="fileInput" style="display:none" onchange="uploadFile()">
    </div>
    <div class="progress-wrap" id="progressWrap">
      <div class="progress-bar-bg"><div class="progress-bar-fill" id="progressFill"></div></div>
      <div class="progress-label" id="progressLabel">Đang tải lên: 0%</div>
    </div>
  </div>

  <!-- Khu vực Gửi Văn Bản -->
  <div class="text-send-box" id="textSection">
    <textarea id="textInput" placeholder="Dán tin nhắn, link, mật khẩu hoặc đoạn lệnh cần gửi vào đây..."></textarea>
    <button class="btn-send-text" onclick="uploadText()">Tạo mã 4 số gửi tin nhắn</button>
  </div>

  <!-- Hiển thị mã 4 số -->
  <div class="code-display" id="codeDisplay">
    <div style="font-size:13px; color:#475569;">Mã nhận của bạn:</div>
    <div class="code-num" id="generatedCode">----</div>
    <div class="note">Tự động xóa sau khi nhận hoặc sau 10 phút</div>
  </div>

  <div class="divider"><span>NHẬP CODE ĐỂ NHẬN</span></div>

  <!-- Nhập code 4 số -->
  <div class="input-group">
    <input type="text" id="codeInput" maxlength="4" inputmode="numeric" placeholder="Nhập code">
    <button class="btn-find" onclick="checkCode()">Tìm</button>
  </div>

  <!-- Kết quả tải file hoặc copy chữ -->
  <div class="result-box" id="resultBox">
    <div class="file-name" id="foundFileName"></div>
    <div class="received-text" id="receivedText" style="display:none;"></div>
    <a href="#" id="downloadLink" class="btn-action" onclick="afterDownload()">Tải file xuống</a>
    <button id="copyTextBtn" class="btn-action" style="display:none;" onclick="copyReceivedText()">📋 Sao chép văn bản</button>
    <div class="note">Dữ liệu sẽ tự hủy ngay sau khi bạn nhận</div>
  </div>
</div>

<script>
function switchTab(mode) {
  document.getElementById('tabFile').classList.toggle('active', mode === 'file');
  document.getElementById('tabText').classList.toggle('active', mode === 'text');
  document.getElementById('fileSection').style.display = mode === 'file' ? 'block' : 'none';
  document.getElementById('textSection').style.display = mode === 'text' ? 'block' : 'none';
  document.getElementById('codeDisplay').style.display = 'none';
}

function uploadFile() {
  const input = document.getElementById('fileInput');
  if (!input.files.length) return;
  const file = input.files[0];
  const status = document.getElementById('uploadStatus');
  const progWrap = document.getElementById('progressWrap');
  const progFill = document.getElementById('progressFill');
  const progLabel = document.getElementById('progressLabel');

  status.innerText = 'Đang tải: ' + file.name;
  progWrap.style.display = 'block';
  progFill.style.width = '0%';
  progLabel.innerText = 'Đang tải lên: 0%';

  const formData = new FormData();
  formData.append('file', file);

  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/upload_file', true);

  xhr.upload.onprogress = function(e) {
    if (e.lengthComputable) {
      const percent = Math.round((e.loaded / e.total) * 100);
      progFill.style.width = percent + '%';
      progLabel.innerText = 'Đang tải lên: ' + percent + '%';
    }
  };

  xhr.onload = function() {
    if (xhr.status === 200) {
      const data = JSON.parse(xhr.responseText);
      document.getElementById('generatedCode').innerText = data.code;
      document.getElementById('codeDisplay').style.display = 'block';
      status.innerText = 'Đã tải xong! Bấm + để gửi file khác';
      progLabel.innerText = 'Hoàn tất 100%! ✅';
    } else {
      status.innerText = 'Lỗi tải lên, vui lòng thử lại!';
    }
  };

  xhr.onerror = function() {
    status.innerText = 'Lỗi kết nối mạng, thử lại!';
  };

  xhr.send(formData);
}

async function uploadText() {
  const text = document.getElementById('textInput').value.trim();
  if (!text) { alert('Bạn chưa nhập nội dung văn bản!'); return; }
  const res = await fetch('/upload_text', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: text })
  });
  const data = await res.json();
  if (data.code) {
    document.getElementById('generatedCode').innerText = data.code;
    document.getElementById('codeDisplay').style.display = 'block';
    document.getElementById('textInput').value = '';
  }
}

async function checkCode() {
  const code = document.getElementById('codeInput').value.trim();
  if (code.length !== 4) { alert('Vui lòng nhập đủ 4 số!'); return; }
  const res = await fetch('/check/' + code);
  const data = await res.json();
  const resBox = document.getElementById('resultBox');
  const dlLink = document.getElementById('downloadLink');
  const recText = document.getElementById('receivedText');
  const copyBtn = document.getElementById('copyTextBtn');
  const fName = document.getElementById('foundFileName');

  if (data.exists) {
    resBox.style.display = 'block';
    if (data.type === 'file') {
      fName.style.display = 'block';
      fName.innerText = '📄 ' + data.filename;
      dlLink.style.display = 'block';
      dlLink.href = '/download/' + code;
      recText.style.display = 'none';
      copyBtn.style.display = 'none';
    } else {
      fName.style.display = 'none';
      dlLink.style.display = 'none';
      recText.style.display = 'block';
      recText.innerText = data.text;
      copyBtn.style.display = 'block';
    }
  } else {
    resBox.style.display = 'none';
    alert('Mã không tồn tại hoặc dữ liệu đã hết hạn!');
  }
}

function afterDownload() {
  setTimeout(() => {
    document.getElementById('resultBox').style.display = 'none';
    document.getElementById('codeInput').value = '';
  }, 1500);
}

function copyReceivedText() {
  const text = document.getElementById('receivedText').innerText;
  navigator.clipboard.writeText(text);
  alert('Đã sao chép văn bản vào bộ nhớ tạm!');
  document.getElementById('resultBox').style.display = 'none';
  document.getElementById('codeInput').value = '';
}
</script>
</body>
</html>
'''

def gen_code():
    while True:
        code = ''.join(random.choices(string.digits, k=4))
        if code not in items_db:
            return code

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/upload_file', methods=['POST'])
def upload_file():
    f = request.files['file']
    code = gen_code()
    save_path = os.path.join(UPLOAD_FOLDER, f"{code}_{f.filename}")
    f.save(save_path)
    items_db[code] = {'type': 'file', 'path': save_path, 'filename': f.filename, 'time': time.time()}
    return jsonify({'code': code})

@app.route('/upload_text', methods=['POST'])
def upload_text():
    text = request.json.get('text', '')
    code = gen_code()
    items_db[code] = {'type': 'text', 'text': text, 'time': time.time()}
    return jsonify({'code': code})

@app.route('/check/<code>')
def check(code):
    if code not in items_db:
        return jsonify({'exists': False})
    item = items_db[code]
    if item['type'] == 'file':
        if os.path.exists(item['path']):
            return jsonify({'exists': True, 'type': 'file', 'filename': item['filename']})
        return jsonify({'exists': False})
    else:
        text = item['text']
        del items_db[code] # Tự xóa văn bản ngay sau khi người nhận mở xem
        return jsonify({'exists': True, 'type': 'text', 'text': text})

@app.route('/download/<code>')
def download(code):
    if code in items_db and items_db[code]['type'] == 'file' and os.path.exists(items_db[code]['path']):
        info = items_db.pop(code)
        path, filename = info['path'], info['filename']
        def remove_file():
            time.sleep(5)
            if os.path.exists(path):
                os.remove(path)
        threading.Thread(target=remove_file, daemon=True).start()
        return send_file(path, as_attachment=True, download_name=filename)
    return "File đã bị xóa hoặc hết hạn!", 404

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

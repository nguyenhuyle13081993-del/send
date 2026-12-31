import os, random, string, time, threading
from flask import Flask, request, jsonify, send_file, render_template_string

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
files_db = {}

def cleanup_loop():
    while True:
        now = time.time()
        for code in list(files_db.keys()):
            if now - files_db[code]['time'] > 600:
                path = files_db[code]['path']
                if os.path.exists(path):
                    os.remove(path)
                del files_db[code]
        time.sleep(15)

threading.Thread(target=cleanup_loop, daemon=True).start()

HTML = '''
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chuyển File Nhanh - Nguyễn Huy Lê</title>
<style>
  * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  body { background: #f3f5f8; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 16px; }
  .card { background: #fff; width: 100%; max-width: 410px; border-radius: 20px; padding: 24px; box-shadow: 0 10px 30px rgba(0,0,0,0.06); text-align: center; overflow: hidden; }
  .marquee-wrap { background: #eff6ff; color: #1d4ed8; padding: 8px 0; border-radius: 10px; margin-bottom: 18px; overflow: hidden; white-space: nowrap; font-weight: 600; font-size: 15px; }
  .marquee-text { display: inline-block; padding-left: 100%; animation: marquee 10s linear infinite; }
  @keyframes marquee { 0% { transform: translate(0, 0); } 100% { transform: translate(-100%, 0); } }
  .upload-box { border: 2px dashed #94a3b8; border-radius: 16px; height: 170px; display: flex; flex-direction: column; justify-content: center; align-items: center; cursor: pointer; transition: 0.2s; background: #f8fafc; }
  .upload-box:hover { border-color: #2563eb; background: #eff6ff; }
  .plus { font-size: 56px; color: #2563eb; line-height: 1; font-weight: 300; }
  .upload-text { margin-top: 8px; font-size: 14px; color: #64748b; }
  .code-display { margin-top: 16px; padding: 14px; background: #eff6ff; border-radius: 12px; display: none; }
  .code-num { font-size: 36px; font-weight: 800; letter-spacing: 8px; color: #1d4ed8; margin: 4px 0; }
  .divider { margin: 24px 0; border-top: 1px solid #e2e8f0; position: relative; }
  .divider span { background: #fff; padding: 0 12px; color: #94a3b8; font-size: 13px; position: relative; top: -10px; }
  .input-group { display: flex; gap: 8px; }
  input[type="text"] { flex: 1; padding: 14px; font-size: 20px; text-align: center; letter-spacing: 6px; font-weight: 700; border: 2px solid #cbd5e1; border-radius: 12px; outline: none; }
  input[type="text"]:focus { border-color: #2563eb; }
  button { padding: 0 20px; background: #2563eb; color: #fff; border: none; border-radius: 12px; font-size: 15px; font-weight: 600; cursor: pointer; }
  button:hover { background: #1d4ed8; }
  .result-box { margin-top: 16px; padding: 14px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 12px; display: none; }
  .file-name { font-size: 14px; font-weight: 600; color: #166534; word-break: break-all; margin-bottom: 10px; }
  .btn-download { display: inline-block; width: 100%; padding: 12px; background: #16a34a; color: #fff; text-decoration: none; border-radius: 10px; font-weight: 600; font-size: 15px; }
  .note { font-size: 12px; color: #64748b; margin-top: 8px; }
</style>
</head>
<body>
<div class="card">
  <div class="marquee-wrap">
    <div class="marquee-text">👋 Nguyễn Huy Lê xin chào các bạn!</div>
  </div>
  <div class="upload-box" onclick="document.getElementById('fileInput').click()">
    <div class="plus">+</div>
    <div class="upload-text" id="uploadStatus">Bấm vào ô vuông để chọn file</div>
    <input type="file" id="fileInput" style="display:none" onchange="uploadFile()">
  </div>
  <div class="code-display" id="codeDisplay">
    <div style="font-size:13px; color:#475569;">Mã nhận file của bạn:</div>
    <div class="code-num" id="generatedCode">----</div>
    <div class="note">Tự xóa sau khi tải hoặc sau 10 phút</div>
  </div>
  <div class="divider"><span>NHẬP CODE NHẬN FILE</span></div>
  <div class="input-group">
    <input type="text" id="codeInput" maxlength="4" inputmode="numeric" placeholder="Nhập code">
    <button onclick="checkCode()">Tìm</button>
  </div>
  <div class="result-box" id="resultBox">
    <div class="file-name" id="foundFileName"></div>
    <a href="#" id="downloadLink" class="btn-download" onclick="afterDownload()">Tải file xuống</a>
    <div class="note">File sẽ tự động xóa ngay sau khi tải</div>
  </div>
</div>
<script>
async function uploadFile() {
  const input = document.getElementById('fileInput');
  if (!input.files.length) return;
  const status = document.getElementById('uploadStatus');
  status.innerText = 'Đang tải file lên...';
  const formData = new FormData();
  formData.append('file', input.files[0]);
  try {
    const res = await fetch('/upload', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.code) {
      document.getElementById('generatedCode').innerText = data.code;
      document.getElementById('codeDisplay').style.display = 'block';
      status.innerText = 'Đã sẵn sàng gửi! Bấm + để gửi file khác';
    }
  } catch (e) { status.innerText = 'Lỗi tải lên, thử lại!'; }
}
async function checkCode() {
  const code = document.getElementById('codeInput').value.trim();
  if (code.length !== 4) { alert('Vui lòng nhập đủ 4 số!'); return; }
  const res = await fetch('/check/' + code);
  const data = await res.json();
  if (data.exists) {
    document.getElementById('foundFileName').innerText = '📄 ' + data.filename;
    document.getElementById('downloadLink').href = '/download/' + code;
    document.getElementById('resultBox').style.display = 'block';
  } else {
    document.getElementById('resultBox').style.display = 'none';
    alert('Mã không tồn tại hoặc file đã hết hạn!');
  }
}
function afterDownload() {
  setTimeout(() => {
    document.getElementById('resultBox').style.display = 'none';
    document.getElementById('codeInput').value = '';
  }, 1500);
}
</script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/upload', methods=['POST'])
def upload():
    f = request.files['file']
    while True:
        code = ''.join(random.choices(string.digits, k=4))
        if code not in files_db: break
    save_path = os.path.join(UPLOAD_FOLDER, f"{code}_{f.filename}")
    f.save(save_path)
    files_db[code] = {'path': save_path, 'filename': f.filename, 'time': time.time()}
    return jsonify({'code': code})

@app.route('/check/<code>')
def check(code):
    if code in files_db and os.path.exists(files_db[code]['path']):
        return jsonify({'exists': True, 'filename': files_db[code]['filename']})
    return jsonify({'exists': False})

@app.route('/download/<code>')
def download(code):
    if code in files_db and os.path.exists(files_db[code]['path']):
        info = files_db.pop(code)
        path, filename = info['path'], info['filename']
        def remove_file():
            time.sleep(5)
            if os.path.exists(path): os.remove(path)
        threading.Thread(target=remove_file, daemon=True).start()
        return send_file(path, as_attachment=True, download_name=filename)
    return "File đã bị xóa hoặc hết hạn!", 404

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

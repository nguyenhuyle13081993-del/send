import os, random, string, time, threading
from flask import Flask, request, jsonify, send_file, render_template_string

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
rooms_db = {}

def cleanup_loop():
    while True:
        now = time.time()
        for code in list(rooms_db.keys()):
            if now - rooms_db[code]['last_active'] > 600:
                for msg in rooms_db[code]['messages']:
                    if msg['type'] == 'file' and os.path.exists(msg['path']):
                        os.remove(msg['path'])
                del rooms_db[code]
        time.sleep(15)

threading.Thread(target=cleanup_loop, daemon=True).start()

HTML = '''
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Send Flash - Nguyễn Huy Lê</title>
<style>
  * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  body { background: #f1f5f9; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 12px; }
  .card { background: #fff; width: 100%; max-width: 420px; border-radius: 22px; padding: 20px 18px; box-shadow: 0 12px 32px rgba(0,0,0,0.08); text-align: center; overflow: hidden; }
  
  /* Huy hiệu Gà Trống Oai Vệ */
  .rooster-wrap { margin-bottom: 12px; display: flex; justify-content: center; }
  .rooster-badge {
    width: 100px; height: 100px; border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #fef3c7, #f59e0b);
    border: 3px solid #d97706;
    box-shadow: 0 6px 16px rgba(217, 119, 6, 0.35);
    display: flex; justify-content: center; align-items: center;
    overflow: hidden;
  }

  /* Chữ chạy nhiều màu */
  .marquee-wrap { background: #0f172a; padding: 9px 0; border-radius: 12px; margin-bottom: 18px; overflow: hidden; white-space: nowrap; box-shadow: inset 0 2px 6px rgba(0,0,0,0.3); }
  .marquee-text {
    display: inline-block; padding-left: 100%; font-weight: 800; font-size: 15px; letter-spacing: 0.5px;
    background: linear-gradient(90deg, #ff3b30, #ff9500, #ffcc00, #34c759, #00c7be, #007aff, #af52de, #ff2d55);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: marquee 11s linear infinite, rainbow 3s linear infinite;
  }
  @keyframes marquee { 0% { transform: translate(0, 0); } 100% { transform: translate(-100%, 0); } }
  @keyframes rainbow { 0% { background-position: 0% center; } 100% { background-position: 200% center; } }

  /* Màn hình chính */
  .upload-box { border: 2px dashed #94a3b8; border-radius: 16px; height: 140px; display: flex; flex-direction: column; justify-content: center; align-items: center; cursor: pointer; transition: 0.2s; background: #f8fafc; }
  .upload-box:hover { border-color: #2563eb; background: #eff6ff; }
  .plus { font-size: 48px; color: #2563eb; line-height: 1; font-weight: 300; }
  .upload-text { margin-top: 6px; font-size: 13px; color: #64748b; padding: 0 10px; }

  .btn-create-room { width: 100%; margin-top: 12px; padding: 12px 10px; background: #0f172a; color: #fff; border: none; border-radius: 12px; font-size: 14px; font-weight: 600; cursor: pointer; }
  .btn-create-room:hover { background: #1e293b; }

  .divider { margin: 20px 0; border-top: 1px solid #e2e8f0; position: relative; }
  .divider span { background: #fff; padding: 0 10px; color: #94a3b8; font-size: 11px; font-weight: 700; position: relative; top: -8px; }

  /* Ô nhập code 4 số + Nút Kết nối (Hiển thị đầy đủ 100% trên điện thoại) */
  .code-group { display: flex; gap: 8px; width: 100%; align-items: stretch; }
  .code-input {
    flex: 1; min-width: 0; width: 100%;
    height: 48px; padding: 0 8px;
    font-size: 20px; text-align: center; letter-spacing: 5px; font-weight: 700;
    border: 2px solid #cbd5e1; border-radius: 12px; outline: none;
  }
  .code-input::placeholder { letter-spacing: 0px; font-size: 14px; font-weight: 500; color: #94a3b8; }
  .code-input:focus { border-color: #2563eb; }
  .btn-join {
    height: 48px; padding: 0 16px;
    background: #2563eb; color: #fff; border: none; border-radius: 12px;
    font-size: 15px; font-weight: 600; cursor: pointer;
    white-space: nowrap; flex-shrink: 0;
  }
  .btn-join:hover { background: #1d4ed8; }

  /* Giao diện Phòng Chat */
  .room-screen { display: none; text-align: left; }
  .room-header { display: flex; justify-content: space-between; align-items: center; background: #eff6ff; padding: 10px 14px; border-radius: 12px; margin-bottom: 12px; border: 1px solid #bfdbfe; }
  .room-code-badge { font-size: 20px; font-weight: 800; color: #1d4ed8; letter-spacing: 4px; }
  .btn-leave { background: #ef4444; color: #fff; border: none; padding: 7px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer; white-space: nowrap; }

  .chat-box { height: 240px; overflow-y: auto; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 12px; display: flex; flex-direction: column; gap: 10px; margin-bottom: 10px; }
  .msg { max-width: 82%; padding: 9px 13px; border-radius: 14px; font-size: 14px; line-height: 1.4; word-break: break-word; }
  .msg.mine { align-self: flex-end; background: #2563eb; color: #fff; border-bottom-right-radius: 4px; }
  .msg.theirs { align-self: flex-start; background: #e2e8f0; color: #1e293b; border-bottom-left-radius: 4px; }
  .file-card { background: rgba(255,255,255,0.18); padding: 8px; border-radius: 8px; margin-top: 4px; }
  .msg.theirs .file-card { background: #fff; border: 1px solid #cbd5e1; }
  .dl-btn { display: inline-block; margin-top: 6px; padding: 6px 12px; background: #16a34a; color: #fff; text-decoration: none; border-radius: 6px; font-size: 12px; font-weight: 600; }

  .progress-bar-bg { width: 100%; height: 6px; background: #e2e8f0; border-radius: 99px; overflow: hidden; margin-bottom: 8px; display: none; }
  .progress-bar-fill { height: 100%; width: 0%; background: #2563eb; transition: width 0.15s; }

  .chat-controls { display: flex; gap: 6px; align-items: center; width: 100%; }
  .btn-attach { width: 42px; height: 42px; border-radius: 12px; border: 1px solid #cbd5e1; background: #f8fafc; font-size: 19px; cursor: pointer; display: flex; justify-content: center; align-items: center; flex-shrink: 0; padding: 0; }
  .chat-input { flex: 1; min-width: 0; height: 42px; padding: 0 12px; border: 1px solid #cbd5e1; border-radius: 12px; font-size: 14px; letter-spacing: normal; text-align: left; font-weight: 400; outline: none; }
  .chat-input:focus { border-color: #2563eb; }
  .btn-send { padding: 0 14px; height: 42px; background: #2563eb; color: #fff; border: none; border-radius: 12px; font-size: 14px; font-weight: 600; cursor: pointer; white-space: nowrap; flex-shrink: 0; }
  .note { font-size: 11px; color: #64748b; text-align: center; margin-top: 8px; }
</style>
</head>
<body>
<div class="card">
  <div style="text-align: center; margin-bottom: 10px;">
  <svg width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin: 0 auto 6px; display: block;">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
    <polyline points="17 8 12 3 7 8"></polyline>
    <line x1="12" y1="3" x2="12" y2="15"></line>
  </svg>
  <div style="font-size: 16px; font-weight: bold; color: #1e293b;">Gửi tất cả file</div>
</div>

  <div class="rooster-wrap">
    <div class="rooster-badge">
      <svg width="84" height="84" viewBox="0 0 128 128" xmlns="http://w3.org">
        <path d="M46 76 C18 68, 12 32, 34 18 C25 36, 30 55, 49 68 Z" fill="#065f46"/>
        <path d="M43 80 C12 78, 6 46, 24 30 C19 48, 27 64, 46 73 Z" fill="#047857"/>
        <path d="M47 84 C18 90, 14 66, 28 50 C25 65, 34 76, 51 80 Z" fill="#1d4ed8"/>
        <path d="M62 94 L59 114 M59 114 L51 118 M59 114 L67 118" stroke="#b45309" stroke-width="4" stroke-linecap="round"/>
        <path d="M75 94 L78 114 M78 114 L71 118 M78 114 L86 118" stroke="#b45309" stroke-width="4" stroke-linecap="round"/>
        <path d="M44 74 C44 50, 66 44, 76 26 C83 15, 96 17, 98 29 C100 43, 94 58, 91 74 C88 92, 66 99, 51 92 C43 88, 42 82, 44 74 Z" fill="#c2410c"/>
        <path d="M76 26 C83 15, 96 17, 98 29 C99 39, 93 49, 86 54 L80 47 L75 54 L71 45 Z" fill="#facc15"/>
        <path d="M53 66 C65 56, 83 61, 80 77 C78 88, 58 88, 51 77 Z" fill="#991b1b"/>
        <path d="M77 18 C75 7, 81 5, 85 12 C87 3, 94 4, 93 13 C98 7, 103 13, 97 20 Z" fill="#dc2626"/>
        <path d="M96 32 C101 37, 98 45, 92 43 C90 40, 91 34, 96 32 Z" fill="#dc2626"/>
        <polygon points="98,24 113,27 98,32" fill="#f59e0b"/>
        <circle cx="90" cy="24" r="3" fill="#0f172a"/>
        <circle cx="91" cy="23" r="1" fill="#ffffff"/>
      </svg>
    </div>
  </div>

  <!-- Dòng chữ chạy nhiều màu -->
  <div class="marquee-wrap">
    <div class="marquee-text">✨ Nguyễn Huy Lê xin chào các bạn! ✨</div>
  </div>

  <!-- MÀN HÌNH 1: CHỌN FILE HOẶC NHẬP MÃ -->
  <div id="homeScreen">
    <div class="upload-box" onclick="document.getElementById('firstFileInput').click()">
      <div class="plus">+</div>
      <div class="upload-text">Bấm vào ô vuông để chọn file & tạo mã 4 số</div>
      <input type="file" id="firstFileInput" style="display:none" onchange="createRoomWithFile()">
    </div>

    <button class="btn-create-room" onclick="createEmptyRoom()">💬 Hoặc tạo mã 4 số để nhắn tin ngay</button>

    <div class="divider"><span>ĐÃ CÓ MÃ 4 SỐ? NHẬP ĐỂ KẾT NỐI</span></div>

    <div class="code-group">
      <input type="text" class="code-input" id="codeInput" maxlength="4" inputmode="numeric" placeholder="Nhập 4 số">
      <button class="btn-join" onclick="joinRoom()">Kết nối</button>
    </div>
  </div>

  <!-- MÀN HÌNH 2: PHÒNG CHAT & GỬI FILE TRỰC TIẾP -->
  <div class="room-screen" id="roomScreen">
    <div class="room-header">
      <div>
        <div style="font-size:11px; color:#475569;">MÃ KẾT NỐI PHÒNG:</div>
        <div class="room-code-badge" id="activeRoomCode">----</div>
      </div>
      <button class="btn-leave" onclick="destroyRoom()">Thoát & Xóa</button>
    </div>

    <div class="chat-box" id="chatBox"></div>

    <div class="progress-bar-bg" id="progBg"><div class="progress-bar-fill" id="progFill"></div></div>

    <div class="chat-controls">
      <button class="btn-attach" title="Gửi thêm file" onclick="document.getElementById('chatFileInput').click()">📎</button>
      <input type="file" id="chatFileInput" style="display:none" onchange="sendFileInRoom()">
      <input type="text" class="chat-input" id="msgInput" placeholder="Nhập tin nhắn..." onkeypress="if(event.key==='Enter') sendTextInRoom()">
      <button class="btn-send" onclick="sendTextInRoom()">Gửi</button>
    </div>
    <div class="note">Tin nhắn & file tự động xóa vĩnh viễn sau 10 phút</div>
  </div>
</div>

<script>
let currentCode = null;
let mySenderId = Math.random().toString(36).substring(2, 9);
let pollTimer = null;
let renderedCount = 0;

async function createEmptyRoom() {
  const res = await fetch('/create_room', { method: 'POST' });
  const data = await res.json();
  enterRoom(data.code);
}

async function createRoomWithFile() {
  const input = document.getElementById('firstFileInput');
  if (!input.files.length) return;
  const res = await fetch('/create_room', { method: 'POST' });
  const data = await res.json();
  enterRoom(data.code);
  uploadFileToRoom(input.files[0]);
}

async function joinRoom() {
  const code = document.getElementById('codeInput').value.trim();
  if (code.length !== 4) { alert('Vui lòng nhập đủ 4 số!'); return; }
  const res = await fetch('/room_status/' + code);
  const data = await res.json();
  if (data.exists) {
    enterRoom(code);
  } else {
    alert('Mã 4 số không tồn tại hoặc phòng đã tự hủy!');
  }
}

function enterRoom(code) {
  currentCode = code;
  renderedCount = 0;
  document.getElementById('homeScreen').style.display = 'none';
  document.getElementById('roomScreen').style.display = 'block';
  document.getElementById('activeRoomCode').innerText = code;
  document.getElementById('chatBox').innerHTML = '';
  fetchMessages();
  pollTimer = setInterval(fetchMessages, 2000);
}

async function fetchMessages() {
  if (!currentCode) return;
  try {
    const res = await fetch('/room_status/' + currentCode);
    const data = await res.json();
    if (!data.exists) {
      clearInterval(pollTimer);
      alert('Phòng đã hết hạn hoặc bị đóng!');
      location.reload();
      return;
    }
    const msgs = data.messages;
    if (msgs.length > renderedCount) {
      const box = document.getElementById('chatBox');
      for (let i = renderedCount; i < msgs.length; i++) {
        const m = msgs[i];
        const div = document.createElement('div');
        div.className = 'msg ' + (m.sender === mySenderId ? 'mine' : 'theirs');
        if (m.type === 'text') {
          div.innerText = m.text;
        } else {
          div.innerHTML = `<div>📄 <b>${m.filename}</b></div>
            <div class="file-card"><a class="dl-btn" href="/download/${currentCode}/${m.id}">⬇️ Tải file về</a></div>`;
        }
        box.appendChild(div);
      }
      renderedCount = msgs.length;
      box.scrollTop = box.scrollHeight;
    }
  } catch (e) {}
}

async function sendTextInRoom() {
  const input = document.getElementById('msgInput');
  const text = input.value.trim();
  if (!text || !currentCode) return;
  input.value = '';
  await fetch('/send_text/' + currentCode, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: text, sender: mySenderId })
  });
  fetchMessages();
}

function sendFileInRoom() {
  const input = document.getElementById('chatFileInput');
  if (!input.files.length) return;
  uploadFileToRoom(input.files[0]);
  input.value = '';
}

function uploadFileToRoom(file) {
  const progBg = document.getElementById('progBg');
  const progFill = document.getElementById('progFill');
  progBg.style.display = 'block';
  progFill.style.width = '0%';

  const formData = new FormData();
  formData.append('file', file);
  formData.append('sender', mySenderId);

  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/send_file/' + currentCode, true);
  xhr.upload.onprogress = (e) => {
    if (e.lengthComputable) progFill.style.width = Math.round((e.loaded / e.total) * 100) + '%';
  };
  xhr.onload = () => {
    progBg.style.display = 'none';
    fetchMessages();
  };
  xhr.send(formData);
}

async function destroyRoom() {
  if (currentCode) {
    await fetch('/close_room/' + currentCode, { method: 'POST' });
  }
  clearInterval(pollTimer);
  location.reload();
}
</script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/create_room', methods=['POST'])
def create_room():
    while True:
        code = ''.join(random.choices(string.digits, k=4))
        if code not in rooms_db:
            break
    rooms_db[code] = {'last_active': time.time(), 'messages': []}
    return jsonify({'code': code})

@app.route('/room_status/<code>')
def room_status(code):
    if code not in rooms_db:
        return jsonify({'exists': False})
    safe_msgs = []
    for m in rooms_db[code]['messages']:
        if m['type'] == 'text':
            safe_msgs.append({'id': m['id'], 'type': 'text', 'text': m['text'], 'sender': m['sender']})
        else:
            safe_msgs.append({'id': m['id'], 'type': 'file', 'filename': m['filename'], 'sender': m['sender']})
    return jsonify({'exists': True, 'messages': safe_msgs})

@app.route('/send_text/<code>', methods=['POST'])
def send_text(code):
    if code not in rooms_db: return jsonify({'ok': False}), 404
    data = request.json
    rooms_db[code]['last_active'] = time.time()
    rooms_db[code]['messages'].append({
        'id': str(len(rooms_db[code]['messages'])),
        'type': 'text',
        'text': data.get('text', ''),
        'sender': data.get('sender', '')
    })
    return jsonify({'ok': True})

@app.route('/send_file/<code>', methods=['POST'])
def send_file_route(code):
    if code not in rooms_db: return jsonify({'ok': False}), 404
    f = request.files['file']
    sender = request.form.get('sender', '')
    msg_id = str(len(rooms_db[code]['messages']))
    save_path = os.path.join(UPLOAD_FOLDER, f"{code}_{msg_id}_{f.filename}")
    f.save(save_path)
    rooms_db[code]['last_active'] = time.time()
    rooms_db[code]['messages'].append({
        'id': msg_id,
        'type': 'file',
        'filename': f.filename,
        'path': save_path,
        'sender': sender
    })
    return jsonify({'ok': True})

@app.route('/download/<code>/<msg_id>')
def download(code, msg_id):
    if code in rooms_db:
        for m in rooms_db[code]['messages']:
            if m['id'] == msg_id and m['type'] == 'file' and os.path.exists(m['path']):
                rooms_db[code]['last_active'] = time.time()
                return send_file(m['path'], as_attachment=True, download_name=filename)
    return "File không tồn tại hoặc đã bị xóa!", 404

@app.route('/close_room/<code>', methods=['POST'])
def close_room(code):
    if code in rooms_db:
        for m in rooms_db[code]['messages']:
            if m['type'] == 'file' and os.path.exists(m['path']):
                os.remove(m['path'])
        del rooms_db[code]
    return jsonify({'ok': True})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

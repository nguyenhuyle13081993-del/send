import os
import random
from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'nguyen-huy-le-group-2027'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', max_http_buffer_size=50 * 1024 * 1024)

MAX_USERS = 10
rooms = {}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chuyển Dữ Liệu & Chat Nhóm (Tối đa 10 người) - Nguyễn Huy Lê</title>
    <!-- Tải Socket.IO từ CDN chính và tự động dự phòng CDN phụ nếu bị chặn -->
    <script src="https://socket.io"
            onerror="this.onerror=null;this.src='https://cloudflare.com';"></script>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #eef2f6; margin: 0; padding: 16px; display: flex; justify-content: center; }
        .container { background: white; width: 100%; max-width: 520px; border-radius: 14px; box-shadow: 0 6px 20px rgba(0,0,0,0.08); padding: 20px; }
        
        /* Banner hình 2 folder chuyển dữ liệu + chữ nhấp nháy */
        .header-banner { text-align: center; margin-bottom: 12px; background: #f8fafc; padding: 12px; border-radius: 10px; border: 1px solid #e2e8f0; }
        .folder-svg { width: 100%; max-width: 340px; height: auto; display: block; margin: 0 auto 8px auto; }
        
        @keyframes packetMove {
            0% { transform: translateX(0px); opacity: 0; }
            20% { opacity: 1; }
            80% { opacity: 1; }
            100% { transform: translateX(95px); opacity: 0; }
        }
        .anim-packet { animation: packetMove 1.6s infinite linear; }

        .rainbow-text {
            font-size: 18px;
            font-weight: 800;
            margin: 6px 0 0 0;
            animation: rainbowBlink 1.2s infinite alternate;
        }
        @keyframes rainbowBlink {
            0%   { color: #ff0000; text-shadow: 0 0 6px rgba(255,0,0,0.35); transform: scale(1); }
            20%  { color: #ff7b00; text-shadow: 0 0 6px rgba(255,123,0,0.35); }
            40%  { color: #16a34a; text-shadow: 0 0 6px rgba(22,163,74,0.35); transform: scale(1.03); }
            60%  { color: #2563eb; text-shadow: 0 0 6px rgba(37,99,235,0.35); }
            80%  { color: #9333ea; text-shadow: 0 0 6px rgba(147,51,234,0.35); }
            100% { color: #e11d48; text-shadow: 0 0 8px rgba(225,29,72,0.45); transform: scale(1); }
        }

        h2 { text-align: center; color: #1e293b; margin: 8px 0 8px 0; font-size: 20px; }
        .server-status { text-align: center; font-size: 13px; margin-bottom: 12px; font-weight: 700; }
        
        /* Khung dấu + chọn file */
        .plus-upload-box {
            display: block;
            border: 2px dashed #3b82f6;
            background: #eff6ff;
            border-radius: 12px;
            padding: 20px 15px;
            text-align: center;
            cursor: pointer;
            transition: 0.2s;
            margin-bottom: 14px;
        }
        .plus-upload-box:hover {
            background: #dbeafe;
            border-color: #1d4ed8;
        }
        .plus-circle {
            width: 54px;
            height: 54px;
            background: #2563eb;
            color: white;
            border-radius: 50%;
            font-size: 34px;
            line-height: 50px;
            font-weight: bold;
            margin: 0 auto 8px auto;
            box-shadow: 0 4px 10px rgba(37,99,235,0.3);
        }
        .selected-files-list {
            font-size: 13px;
            color: #1e40af;
            font-weight: 600;
            margin-top: 6px;
        }

        .box { border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px; margin-bottom: 14px; text-align: center; background: #fff; }
        input[type="text"], input[type="tel"] { padding: 10px; font-size: 18px; border: 1px solid #94a3b8; border-radius: 8px; width: 55%; text-align: center; letter-spacing: 5px; font-weight: bold; }
        button { padding: 10px 16px; font-size: 14px; border: none; border-radius: 8px; background: #2563eb; color: white; cursor: pointer; font-weight: 600; transition: 0.2s; }
        button:hover { background: #1d4ed8; }
        button:disabled { background: #94a3b8; cursor: not-allowed; }
        .btn-chat-code { background: #059669; width: 100%; font-size: 15px; padding: 11px; }
        .btn-chat-code:hover { background: #047857; }
        
        #workspace { display: none; }
        .room-banner-box {
            background: #fef2f2;
            border: 1.5px solid #fecaca;
            border-radius: 10px;
            padding: 10px 14px;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .big-4digit {
            font-size: 32px;
            font-weight: 900;
            color: #dc2626;
            letter-spacing: 6px;
        }
        .conn-badge { font-size: 12px; padding: 5px 10px; border-radius: 20px; font-weight: bold; background: #dcfce7; color: #15803d; }
        
        #chat-box { height: 220px; overflow-y: auto; border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px; margin-bottom: 10px; background: #f8fafc; text-align: left; }
        .msg-row { margin: 8px 0; display: flex; flex-direction: column; }
        .msg-sender { font-size: 11px; color: #64748b; margin-bottom: 2px; font-weight: 600; }
        .msg-row.me { align-items: flex-end; }
        .msg-row.peer { align-items: flex-start; }
        .msg { padding: 8px 12px; border-radius: 14px; max-width: 82%; word-wrap: break-word; font-size: 14px; line-height: 1.4; }
        .msg.me { background: #2563eb; color: white; border-bottom-right-radius: 4px; }
        .msg.peer { background: #e2e8f0; color: #0f172a; border-bottom-left-radius: 4px; }
        .msg.sys { background: transparent; color: #64748b; font-style: italic; text-align: center; max-width: 100%; font-size: 12px; align-self: center; }
        
        .chat-input { display: flex; gap: 8px; }
        .chat-input input { flex: 1; text-align: left; letter-spacing: normal; font-weight: normal; font-size: 14px; }
        
        /* Khu vực gửi file & thanh % Upload / Download */
        .file-area { margin-top: 14px; padding-top: 14px; border-top: 1px dashed #cbd5e1; }
        .btn-add-more { display: block; text-align: center; padding: 10px; border-radius: 8px; background: #eff6ff; color: #1d4ed8; border: 1px solid #93c5fd; font-weight: 700; cursor: pointer; font-size: 14px; }
        .btn-add-more:hover { background: #dbeafe; }
        
        .progress-wrapper { margin-top: 12px; display: none; background: #f1f5f9; padding: 10px; border-radius: 8px; border: 1px solid #e2e8f0; }
        .progress-header { display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; margin-bottom: 5px; }
        .percent-badge { font-size: 14px; padding: 2px 8px; border-radius: 6px; }
        .upload-color { color: #2563eb; background: #dbeafe; }
        .download-color { color: #16a34a; background: #dcfce7; }
        
        .bar-bg { width: 100%; height: 12px; background: #cbd5e1; border-radius: 6px; overflow: hidden; }
        .bar-fill { height: 100%; width: 0%; transition: width 0.1s linear; }
        .fill-up { background: linear-gradient(90deg, #3b82f6, #1d4ed8); }
        .fill-down { background: linear-gradient(90deg, #22c55e, #15803d); }
        .file-detail { font-size: 12px; color: #475569; margin-top: 5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    </style>
</head>
<body>
<div class="container">
    <!-- Hình minh họa 2 Folder chuyển dữ liệu cho nhau -->
    <div class="header-banner">
        <svg class="folder-svg" viewBox="0 0 360 110" xmlns="http://w3.org">
            <rect x="5" y="5" width="350" height="100" rx="12" fill="#eff6ff" stroke="#bfdbfe" stroke-width="1.5"/>
            <g transform="translate(30, 22)">
                <path d="M0,10 Q0,4 6,4 L28,4 L35,12 L74,12 Q80,12 80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#f59e0b"/>
                <path d="M0,18 L80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#fbbf24"/>
                <rect x="14" y="26" width="52" height="6" rx="3" fill="#fef3c7"/>
                <rect x="14" y="37" width="36" height="6" rx="3" fill="#fef3c7"/>
                <text x="40" y="78" font-size="11" font-weight="bold" fill="#1e293b" text-anchor="middle">Máy Gửi</text>
            </g>
            <line x1="125" y1="54" x2="235" y2="54" stroke="#93c5fd" stroke-width="3" stroke-dasharray="6,4"/>
            <g class="anim-packet">
                <rect x="125" y="42" width="22" height="24" rx="4" fill="#2563eb"/>
                <path d="M131,49 L141,49 M131,54 L141,54 M131,59 L137,59" stroke="white" stroke-width="2" stroke-linecap="round"/>
            </g>
            <text x="180" y="30" font-size="10" font-weight="bold" fill="#2563eb" text-anchor="middle">NHÓM TỐI ĐA 10 MÁY</text>
            <g transform="translate(250, 22)">
                <path d="M0,10 Q0,4 6,4 L28,4 L35,12 L74,12 Q80,12 80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#0284c7"/>
                <path d="M0,18 L80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#38bdf8"/>
                <path d="M32,38 L38,45 L50,32" fill="none" stroke="white" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
                <text x="40" y="78" font-size="11" font-weight="bold" fill="#1e293b" text-anchor="middle">Các Máy Nhận</text>
            </g>
        </svg>

        <!-- Dòng chữ nhấp nháy nhiều màu -->
        <div class="rainbow-text">Nguyễn Huy Lê xin chào các bạn ('.')(~.~)</div>
    </div>

    <h2>⚡ Truyền Dữ Liệu & Chat Nhóm (Tối đa 10 người)</h2>
    <div id="server-status" class="server-status" style="color: #d97706;">⏳ Đang kết nối máy chủ...</div>

    <!-- Màn hình chính -->
    <div id="setup-screen">
        <!-- Khung dấu + chọn file -->
        <label class="plus-upload-box" for="initial-file-input">
            <div class="plus-circle">+</div>
            <div style="font-size: 16px; font-weight: 700; color: #1e3a8a;">Bấm vào dấu + để chọn file gửi đi</div>
            <div style="font-size: 12px; color: #475569; margin-top: 4px;">Chọn xong sẽ tự động sinh mã 4 chữ số cho bên kia tải</div>
            <div id="queued-files-info" class="selected-files-list"></div>
            <input type="file" id="initial-file-input" multiple style="display: none;" onchange="handleInitialFiles(this.files)">
        </label>

        <!-- Ô ngay dưới: Tạo mã để nhắn tin -->
        <div class="box">
            <button class="btn-chat-code" onclick="createChatOnlyRoom()">💬 Tạo Mã 4 Số Nhắn Tin Trực Tiếp</button>
        </div>

        <!-- Ô nhập mã 4 số để nhận file / vào chat -->
        <div class="box">
            <p style="margin-top:0; font-size:14px; color:#475569; font-weight: 600;">Nhập Mã 4 Chữ Số Để Nhận File hoặc Vào Chat</p>
            <input type="tel" id="room-input" maxlength="4" placeholder="••••">
            <button onclick="joinRoom()">Vào Phòng</button>
        </div>
    </div>

    <!-- Màn hình phòng làm việc (Hiện ngay mã 4 chữ số to rõ) -->
    <div id="workspace">
        <div class="room-banner-box">
            <div>
                <div style="font-size: 12px; color: #991b1b; font-weight: 600;">MÃ 4 SỐ CỦA PHÒNG:</div>
                <div id="active-room" class="big-4digit"></div>
            </div>
            <div style="text-align: right;">
                <span id="conn-mode" class="conn-badge">● Nhóm: 1/10 người</span>
                <div style="font-size: 11px; color: #64748b; margin-top: 5px;">Đưa mã 4 số này cho người nhận</div>
            </div>
        </div>

        <div id="chat-box"></div>

        <div class="chat-input">
            <input type="text" id="msg-input" placeholder="Nhập tin nhắn gửi cả nhóm..." onkeypress="if(event.key==='Enter') sendMessage()">
            <button onclick="sendMessage()">Gửi</button>
        </div>

        <!-- Khu vực gửi thêm file & hiển thị % Upload / Download -->
        <div class="file-area">
            <label class="btn-add-more" for="more-file-input" id="btn-send-more">➕ Bấm để chọn & gửi thêm file cho cả nhóm</label>
            <input type="file" id="more-file-input" multiple style="display: none;" onchange="enqueueAndSendFiles(this.files)">

            <!-- Thanh % ĐẨY LÊN (UPLOAD) -->
            <div id="upload-box" class="progress-wrapper">
                <div class="progress-header">
                    <span style="color:#1e40af;">⬆️ Đang đẩy lên (Upload)</span>
                    <span id="upload-percent" class="percent-badge upload-color">0%</span>
                </div>
                <div class="bar-bg"><div id="upload-bar" class="bar-fill fill-up"></div></div>
                <div id="upload-info" class="file-detail"></div>
            </div>

            <!-- Thanh % TẢI XUỐNG (DOWNLOAD) -->
            <div id="download-box" class="progress-wrapper">
                <div class="progress-header">
                    <span style="color:#166534;">⬇️ Đang tải xuống (Download)</span>
                    <span id="download-percent" class="percent-badge download-color">0%</span>
                </div>
                <div class="bar-bg"><div id="download-bar" class="bar-fill fill-down"></div></div>
                <div id="download-info" class="file-detail"></div>
            </div>
        </div>
    </div>
</div>

<script>
    let socket = null;
    let roomCode = '';
    let myName = '';
    let memberCount = 1;
    let pendingFiles = [];
    let isSending = false;

    function initSocket() {
        if (typeof io === 'undefined') {
            setTimeout(initSocket, 300);
            return;
        }
        socket = io({
            transports: ['polling', 'websocket']
        });

        socket.on('connect', () => {
            const st = document.getElementById('server-status');
            st.innerText = '🟢 Máy chủ đã sẵn sàng';
            st.style.color = '#16a34a';
        });

        socket.on('disconnect', () => {
            const st = document.getElementById('server-status');
            st.innerText = '🔴 Mất kết nối máy chủ, đang nối lại...';
            st.style.color = '#dc2626';
        });

        socket.on('room_joined_success', (data) => {
            roomCode = data.room;
            myName = data.your_name;
            memberCount = data.count;

            document.getElementById('setup-screen').style.display = 'none';
            document.getElementById('workspace').style.display = 'block';
            document.getElementById('active-room').innerText = roomCode;
            updateMemberBadge(memberCount);

            appendSysMsg(`Đã tạo/vào phòng mã ${roomCode} (${myName}).`);
            if (pendingFiles.length > 0) {
                const names = pendingFiles.map(f => f.name).join(', ');
                appendSysMsg(`📦 Đã sẵn sàng ${pendingFiles.length} file (${names}). Bên kia chỉ cần nhập mã ${roomCode} là file tự động tải về!`);
            }
        });

        socket.on('error_msg', (data) => alert(data.msg));

        socket.on('room_update', (data) => {
            memberCount = data.count;
            updateMemberBadge(memberCount);
            if (data.notice) {
                appendSysMsg(data.notice);
            }
            if (memberCount >= 2 && pendingFiles.length > 0 && !isSending) {
                processFileQueue();
            }
        });

        socket.on('group_message', (data) => {
            appendChat(data.text, 'peer', data.sender);
        });

        socket.on('group_file_meta', (meta) => {
            incomingFileInfo = meta;
            receivedBuffers = [];
            receivedSize = 0;

            document.getElementById('download-box').style.display = 'block';
            document.getElementById('download-percent').innerText = '0%';
            document.getElementById('download-bar').style.width = '0%';
            document.getElementById('download-info').innerText = `Từ ${meta.sender}: ${meta.name} (${formatBytes(meta.size)})`;
        });

        socket.on('group_file_chunk', (data) => {
            if (!incomingFileInfo) return;
            const chunk = data instanceof ArrayBuffer ? data : new Uint8Array(data).buffer;
            receivedBuffers.push(chunk);
            receivedSize += chunk.byteLength;

            const percent = Math.min(100, Math.round((receivedSize / incomingFileInfo.size) * 100));
            document.getElementById('download-percent').innerText = `${percent}%`;
            document.getElementById('download-bar').style.width = `${percent}%`;

            if (receivedSize >= incomingFileInfo.size) {
                const blob = new Blob(receivedBuffers);
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = incomingFileInfo.name;
                document.body.appendChild(a);
                a.click();
                a.remove();

                appendSysMsg(`⬇️ Đã tải xuống xong file "${incomingFileInfo.name}" từ ${incomingFileInfo.sender}`);
                document.getElementById('download-info').innerText = `Hoàn tất 100%: ${incomingFileInfo.name}`;
                receivedBuffers = [];
                incomingFileInfo = null;
            }
        });
    }

    initSocket();

    function handleInitialFiles(fileList) {
        if (!fileList || fileList.length === 0) return;
        if (!socket || !socket.connected) {
            alert('Máy chủ đang khởi động, vui lòng đợi dòng trạng thái chuyển sang 🟢 Máy chủ đã sẵn sàng rồi thử lại!');
            return;
        }
        pendingFiles = Array.from(fileList);
        document.getElementById('queued-files-info').innerText = `Đang tạo mã 4 số cho ${pendingFiles.length} file...`;
        socket.emit('create_room');
    }

    function createChatOnlyRoom() {
        if (!socket || !socket.connected) {
            alert('Máy chủ đang khởi động, vui lòng đợi dòng trạng thái chuyển sang 🟢 Máy chủ đã sẵn sàng rồi thử lại!');
            return;
        }
        pendingFiles = [];
        socket.emit('create_room');
    }

    function joinRoom() {
        if (!socket || !socket.connected) {
            alert('Máy chủ đang khởi động, vui lòng đợi 🟢 Máy chủ đã sẵn sàng!');
            return;
        }
        const code = document.getElementById('room-input').value.trim();
        if (code.length !== 4) return alert('Vui lòng nhập đủ 4 chữ số!');
        socket.emit('join_room', { room: code });
    }

    function updateMemberBadge(count) {
        document.getElementById('conn-mode').innerText = `● Nhóm: ${count}/10 người`;
    }

    let incomingFileInfo = null;
    let receivedBuffers = [];
    let receivedSize = 0;

    function sendMessage() {
        const input = document.getElementById('msg-input');
        const text = input.value.trim();
        if (!text || !socket) return;
        socket.emit('group_message', { room: roomCode, text: text });
        appendChat(text, 'me', myName);
        input.value = '';
    }

    function appendChat(text, type, senderName) {
        const box = document.getElementById('chat-box');
        const row = document.createElement('div');
        row.className = `msg-row ${type}`;

        const label = document.createElement('div');
        label.className = 'msg-sender';
        label.innerText = type === 'me' ? `${senderName} (Bạn)` : senderName;

        const bubble = document.createElement('div');
        bubble.className = `msg ${type}`;
        bubble.innerText = text;

        row.appendChild(label);
        row.appendChild(bubble);
        box.appendChild(row);
        box.scrollTop = box.scrollHeight;
    }

    function appendSysMsg(text) {
        const box = document.getElementById('chat-box');
        const div = document.createElement('div');
        div.className = 'msg sys';
        div.innerText = text;
        box.appendChild(div);
        box.scrollTop = box.scrollHeight;
    }

    function formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    function enqueueAndSendFiles(fileList) {
        if (!fileList || fileList.length === 0) return;
        pendingFiles.push(...Array.from(fileList));
        document.getElementById('more-file-input').value = '';
        if (memberCount < 2) {
            appendSysMsg(`Đã chọn ${pendingFiles.length} file. Đang chờ người kia nhập mã ${roomCode} để bắt đầu đẩy file lên...`);
        } else {
            processFileQueue();
        }
    }

    function processFileQueue() {
        if (isSending || pendingFiles.length === 0) return;
        const nextFile = pendingFiles.shift();
        sendSingleFile(nextFile);
    }

    function sendSingleFile(file) {
        isSending = true;

        document.getElementById('upload-box').style.display = 'block';
        document.getElementById('upload-percent').innerText = '0%';
        document.getElementById('upload-bar').style.width = '0%';
        document.getElementById('upload-info').innerText = `Đang đẩy lên: ${file.name} (${formatBytes(file.size)})`;

        socket.emit('group_file_meta', {
            room: roomCode,
            name: file.name,
            size: file.size
        });

        const chunkSize = 32768; // 32KB mỗi gói
        let offset = 0;
        const reader = new FileReader();

        reader.onload = (e) => {
            socket.emit('group_file_chunk', {
                room: roomCode,
                chunk: e.target.result
            });
            offset += e.target.result.byteLength;

            const percent = Math.min(100, Math.round((offset / file.size) * 100));
            document.getElementById('upload-percent').innerText = `${percent}%`;
            document.getElementById('upload-bar').style.width = `${percent}%`;

            if (offset < file.size) {
                setTimeout(() => readSlice(offset), 15);
            } else {
                isSending = false;
                appendSysMsg(`⬆️ Đã đẩy lên xong "${file.name}" cho cả nhóm!`);
                document.getElementById('upload-info').innerText = `Hoàn tất 100%: ${file.name}`;
                setTimeout(processFileQueue, 300);
            }
        };

        const readSlice = (o) => {
            const slice = file.slice(offset, o + chunkSize);
            reader.readAsArrayBuffer(slice);
        };
        readSlice(0);
    }
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@socketio.on('create_room')
def handle_create():
    code = str(random.randint(1000, 9999))
    while code in rooms:
        code = str(random.randint(1000, 9999))
    member_name = "Thành viên 1"
    rooms[code] = {
        'members': {request.sid: member_name},
        'counter': 1
    }
    join_room(code)
    emit('room_joined_success', {
        'room': code,
        'your_name': member_name,
        'count': 1
    })

@socketio.on('join_room')
def handle_join(data):
    code = data.get('room')
    if code not in rooms:
        emit('error_msg', {'msg': 'Mã 4 số không tồn tại hoặc đã kết thúc!'})
        return
    if len(rooms[code]['members']) >= MAX_USERS:
        emit('error_msg', {'msg': f'Phòng đã đầy ({MAX_USERS}/{MAX_USERS} người)!'})
        return

    rooms[code]['counter'] += 1
    member_name = f"Thành viên {rooms[code]['counter']}"
    rooms[code]['members'][request.sid] = member_name
    join_room(code)

    count = len(rooms[code]['members'])
    emit('room_joined_success', {
        'room': code,
        'your_name': member_name,
        'count': count
    })
    emit('room_update', {
        'count': count,
        'notice': f'➕ {member_name} đã tham gia phòng.'
    }, to=code, include_self=False)

@socketio.on('group_message')
def handle_group_msg(data):
    code = data.get('room')
    if code in rooms and request.sid in rooms[code]['members']:
        sender = rooms[code]['members'][request.sid]
        emit('group_message', {
            'sender': sender,
            'text': data.get('text')
        }, to=code, include_self=False)

@socketio.on('group_file_meta')
def handle_file_meta(data):
    code = data.get('room')
    if code in rooms and request.sid in rooms[code]['members']:
        sender = rooms[code]['members'][request.sid]
        emit('group_file_meta', {
            'sender': sender,
            'name': data.get('name'),
            'size': data.get('size')
        }, to=code, include_self=False)

@socketio.on('group_file_chunk')
def handle_file_chunk(data):
    code = data.get('room')
    if code in rooms:
        emit('group_file_chunk', data.get('chunk'), to=code, include_self=False)

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    empty_rooms = []
    for code, info in rooms.items():
        if sid in info['members']:
            left_name = info['members'].pop(sid)
            count = len(info['members'])
            if count == 0:
                empty_rooms.append(code)
            else:
                emit('room_update', {
                    'count': count,
                    'notice': f'➖ {left_name} đã rời khỏi phòng.'
                }, to=code)
    for code in empty_rooms:
        del rooms[code]

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port)

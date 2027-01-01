import os
import random
from flask import Flask, render_template_string
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'nguyen-huy-le-p2p-2027'
# Tăng max_http_buffer_size lên 50MB để dự phòng trường hợp cần relay qua server
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', max_http_buffer_size=50 * 1024 * 1024)

rooms = {}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chuyển Dữ Liệu & Chat - Nguyễn Huy Lê</title>
    <script src="https://socket.io"></script>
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
            font-size: 19px;
            font-weight: 800;
            margin: 4px 0 0 0;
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

        h2 { text-align: center; color: #1e293b; margin: 8px 0 14px 0; font-size: 20px; }
        .box { border: 1px solid #cbd5e1; border-radius: 10px; padding: 15px; margin-bottom: 14px; text-align: center; background: #fff; }
        input[type="text"] { padding: 10px; font-size: 16px; border: 1px solid #94a3b8; border-radius: 8px; width: 58%; text-align: center; letter-spacing: 3px; font-weight: bold; }
        button { padding: 10px 16px; font-size: 14px; border: none; border-radius: 8px; background: #2563eb; color: white; cursor: pointer; font-weight: 600; transition: 0.2s; }
        button:hover { background: #1d4ed8; }
        button:disabled { background: #94a3b8; cursor: not-allowed; }
        .code-display { font-size: 32px; font-weight: 800; color: #dc2626; letter-spacing: 6px; margin: 10px 0; }
        
        #workspace { display: none; }
        .conn-badge { font-size: 12px; padding: 4px 10px; border-radius: 20px; font-weight: bold; background: #dcfce7; color: #15803d; }
        #chat-box { height: 220px; overflow-y: auto; border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px; margin-bottom: 10px; background: #f8fafc; text-align: left; }
        .msg { margin: 6px 0; padding: 8px 12px; border-radius: 14px; max-width: 80%; word-wrap: break-word; font-size: 14px; line-height: 1.4; }
        .msg.me { background: #2563eb; color: white; margin-left: auto; border-bottom-right-radius: 4px; }
        .msg.peer { background: #e2e8f0; color: #0f172a; margin-right: auto; border-bottom-left-radius: 4px; }
        .msg.sys { background: transparent; color: #64748b; font-style: italic; text-align: center; max-width: 100%; font-size: 12px; }
        
        .chat-input { display: flex; gap: 8px; }
        .chat-input input { flex: 1; text-align: left; letter-spacing: normal; font-weight: normal; }
        
        /* Khu vực gửi file và hiển thị % Upload / Download */
        .file-area { margin-top: 14px; padding-top: 14px; border-top: 1px dashed #cbd5e1; }
        .file-controls { display: flex; gap: 8px; align-items: center; }
        .file-controls input[type="file"] { flex: 1; font-size: 13px; }
        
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
            <!-- Nền nhẹ -->
            <rect x="5" y="5" width="350" height="100" rx="12" fill="#eff6ff" stroke="#bfdbfe" stroke-width="1.5"/>
            
            <!-- Folder Trái (Máy Gửi) -->
            <g transform="translate(30, 22)">
                <path d="M0,10 Q0,4 6,4 L28,4 L35,12 L74,12 Q80,12 80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#f59e0b"/>
                <path d="M0,18 L80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#fbbf24"/>
                <rect x="14" y="26" width="52" height="6" rx="3" fill="#fef3c7"/>
                <rect x="14" y="37" width="36" height="6" rx="3" fill="#fef3c7"/>
                <text x="40" y="78" font-size="11" font-weight="bold" fill="#1e293b" text-anchor="middle">Thiết bị A</text>
            </g>

            <!-- Luồng truyền dữ liệu ở giữa -->
            <line x1="125" y1="54" x2="235" y2="54" stroke="#93c5fd" stroke-width="3" stroke-dasharray="6,4"/>
            <!-- Gói tin chạy động -->
            <g class="anim-packet">
                <rect x="125" y="42" width="22" height="24" rx="4" fill="#2563eb"/>
                <path d="M131,49 L141,49 M131,54 L141,54 M131,59 L137,59" stroke="white" stroke-width="2" stroke-linecap="round"/>
            </g>
            <text x="180" y="30" font-size="10" font-weight="bold" fill="#2563eb" text-anchor="middle">INTERNET / 4G / WIFI</text>

            <!-- Folder Phải (Máy Nhận) -->
            <g transform="translate(250, 22)">
                <path d="M0,10 Q0,4 6,4 L28,4 L35,12 L74,12 Q80,12 80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#0284c7"/>
                <path d="M0,18 L80,18 L80,58 Q80,64 74,64 L6,64 Q0,64 0,58 Z" fill="#38bdf8"/>
                <path d="M32,38 L38,45 L50,32" fill="none" stroke="white" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
                <text x="40" y="78" font-size="11" font-weight="bold" fill="#1e293b" text-anchor="middle">Thiết bị B</text>
            </g>
        </svg>

        <!-- Dòng chữ nhấp nháy nhiều màu -->
        <div class="rainbow-text">✨ NGuyễn Huy Lê xin chào các bạn ✨</div>
    </div>

    <h2>⚡ Truyền Dữ Liệu & Chat Đa Mạng</h2>

    <!-- Màn hình kết nối -->
    <div id="setup-screen">
        <div class="box">
            <p style="margin-top:0; font-size:14px; color:#475569;">Bước 1: Tạo mã kết nối trên thiết bị thứ nhất</p>
            <button onclick="createRoom()">Tạo Mã 6 Số</button>
            <div id="created-code" class="code-display"></div>
            <p id="status-text" style="color: #2563eb; font-size: 13px; margin-bottom:0;"></p>
        </div>

        <div class="box">
            <p style="margin-top:0; font-size:14px; color:#475569;">Bước 2: Nhập mã trên thiết bị thứ hai (Khác mạng Wi-Fi/4G đều được)</p>
            <input type="text" id="room-input" maxlength="6" placeholder="Nhập 6 số">
            <button onclick="joinRoom()">Kết Nối</button>
        </div>
    </div>

    <!-- Màn hình làm việc sau khi kết nối -->
    <div id="workspace">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <span id="conn-mode" class="conn-badge">● Đang thiết lập đường truyền...</span>
            <span style="font-size: 13px; color: #475569;">Mã phòng: <b id="active-room" style="color:#dc2626;"></b></span>
        </div>

        <div id="chat-box"></div>

        <div class="chat-input">
            <input type="text" id="msg-input" placeholder="Nhập tin nhắn trao đổi..." onkeypress="if(event.key==='Enter') sendMessage()">
            <button onclick="sendMessage()">Gửi</button>
        </div>

        <!-- Khu vực chọn file & hiển thị % Upload / Download -->
        <div class="file-area">
            <div class="file-controls">
                <input type="file" id="file-input">
                <button onclick="sendFile()" id="send-file-btn">Gửi File</button>
            </div>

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
    const socket = io();
    let roomCode = '';
    let peerConnection;
    let dataChannel;
    let isInitiator = false;
    let useRelayFallback = false;

    // Cấu hình STUN + TURN đa mạng (Xuyên Wi-Fi, 4G/5G, NAT nghiêm ngặt)
    const rtcConfig = {
        iceServers: [
            { urls: 'stun:google.com' },
            { urls: 'stun:google.com' },
            { urls: 'stun:google.com' },
            { urls: 'stun:twilio.com' },
            {
                urls: 'turn:openrelay.metered.ca:80',
                username: 'openrelayproject',
                credential: 'openrelayproject'
            },
            {
                urls: 'turn:openrelay.metered.ca:443',
                username: 'openrelayproject',
                credential: 'openrelayproject'
            },
            {
                urls: 'turn:openrelay.metered.ca:443?transport=tcp',
                username: 'openrelayproject',
                credential: 'openrelayproject'
            }
        ],
        iceCandidatePoolSize: 10
    };

    function createRoom() {
        socket.emit('create_room');
    }

    socket.on('room_created', (data) => {
        roomCode = data.room;
        isInitiator = true;
        document.getElementById('created-code').innerText = roomCode;
        document.getElementById('status-text').innerText = 'Đang chờ thiết bị kia nhập mã (hỗ trợ mọi mạng)...';
    });

    function joinRoom() {
        const code = document.getElementById('room-input').value.trim();
        if (code.length !== 6) return alert('Vui lòng nhập đủ 6 chữ số!');
        roomCode = code;
        isInitiator = false;
        socket.emit('join_room', { room: roomCode });
    }

    socket.on('error_msg', (data) => alert(data.msg));

    function openWorkspaceUI(modeText) {
        document.getElementById('setup-screen').style.display = 'none';
        document.getElementById('workspace').style.display = 'block';
        document.getElementById('active-room').innerText = roomCode;
        document.getElementById('conn-mode').innerText = modeText;
    }

    socket.on('peer_joined', async () => {
        if (isInitiator) {
            openWorkspaceUI('● Đang bắt tay xuyên mạng...');
            initWebRTC();
            const offer = await peerConnection.createOffer();
            await peerConnection.setLocalDescription(offer);
            socket.emit('signal', { room: roomCode, signal: { sdp: offer } });
            startFallbackTimer();
        }
    });

    socket.on('joined_success', () => {
        openWorkspaceUI('● Đang bắt tay xuyên mạng...');
        initWebRTC();
        startFallbackTimer();
    });

    // Nếu sau 6 giây mạng chặn P2P quá chặt, tự động bật chế độ truyền qua Server Relay
    function startFallbackTimer() {
        setTimeout(() => {
            if (!dataChannel || dataChannel.readyState !== 'open') {
                useRelayFallback = true;
                document.getElementById('conn-mode').innerText = '● Đã kết nối (Chế độ Xuyên Tường Lửa)';
                appendChat('Đã kích hoạt đường truyền dự phòng xuyên tường lửa!', 'sys');
            }
        }, 6000);
    }

    socket.on('signal', async (data) => {
        const sig = data.signal;
        if (sig.sdp) {
            await peerConnection.setRemoteDescription(new RTCSessionDescription(sig.sdp));
            if (sig.sdp.type === 'offer') {
                const answer = await peerConnection.createAnswer();
                await peerConnection.setLocalDescription(answer);
                socket.emit('signal', { room: roomCode, signal: { sdp: answer } });
            }
        } else if (sig.candidate) {
            try {
                await peerConnection.addIceCandidate(new RTCIceCandidate(sig.candidate));
            } catch (e) {}
        }
    });

    function initWebRTC() {
        peerConnection = new RTCPeerConnection(rtcConfig);

        peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                socket.emit('signal', { room: roomCode, signal: { candidate: event.candidate } });
            }
        };

        if (isInitiator) {
            dataChannel = peerConnection.createDataChannel('transfer', { ordered: true });
            setupDataChannel();
        } else {
            peerConnection.ondatachannel = (event) => {
                dataChannel = event.channel;
                setupDataChannel();
            };
        }
    }

    function setupDataChannel() {
        dataChannel.binaryType = 'arraybuffer';

        dataChannel.onopen = () => {
            useRelayFallback = false;
            document.getElementById('conn-mode').innerText = '● Đã kết nối trực tiếp P2P (Tốc độ cao)';
            appendChat('Hai thiết bị đã thông mạng trực tiếp!', 'sys');
        };

        dataChannel.onmessage = (event) => {
            handleIncomingData(event.data);
        };
    }

    // Lắng nghe dữ liệu nếu chạy qua chế độ Relay dự phòng
    socket.on('relay_data', (payload) => {
        if (useRelayFallback) {
            handleIncomingData(payload);
        }
    });

    function transmitData(data) {
        if (dataChannel && dataChannel.readyState === 'open' && !useRelayFallback) {
            dataChannel.send(data);
        } else {
            socket.emit('relay_data', { room: roomCode, payload: data });
        }
    }

    // Biến xử lý nhận file (Download)
    let incomingFileInfo = null;
    let receivedBuffers = [];
    let receivedSize = 0;

    function handleIncomingData(data) {
        if (typeof data === 'string') {
            const msg = JSON.parse(data);
            if (msg.type === 'chat') {
                appendChat(msg.text, 'peer');
            } else if (msg.type === 'file-meta') {
                incomingFileInfo = msg;
                receivedBuffers = [];
                receivedSize = 0;

                // Hiện thanh % Download
                document.getElementById('download-box').style.display = 'block';
                document.getElementById('download-percent').innerText = '0%';
                document.getElementById('download-bar').style.width = '0%';
                document.getElementById('download-info').innerText = `File: ${msg.name} (${formatBytes(msg.size)})`;
            }
        } else {
            // Nhận từng gói dữ liệu (ArrayBuffer hoặc Uint8Array)
            const chunk = data instanceof ArrayBuffer ? data : new Uint8Array(data).buffer;
            receivedBuffers.push(chunk);
            receivedSize += chunk.byteLength;

            // Tính và cập nhật % Download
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

                appendChat(`⬇️ Đã tải xuống xong: ${incomingFileInfo.name}`, 'sys');
                document.getElementById('download-info').innerText = `Hoàn tất 100%: ${incomingFileInfo.name}`;
                receivedBuffers = [];
            }
        }
    }

    function sendMessage() {
        const input = document.getElementById('msg-input');
        const text = input.value.trim();
        if (!text) return;
        transmitData(JSON.stringify({ type: 'chat', text: text }));
        appendChat(text, 'me');
        input.value = '';
    }

    function appendChat(text, sender) {
        const box = document.getElementById('chat-box');
        const div = document.createElement('div');
        div.className = `msg ${sender}`;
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

    function sendFile() {
        const fileInput = document.getElementById('file-input');
        const file = fileInput.files[0];
        if (!file) return alert('Hãy chọn một file để gửi!');

        const btn = document.getElementById('send-file-btn');
        btn.disabled = true;

        // Hiện thanh % Upload
        document.getElementById('upload-box').style.display = 'block';
        document.getElementById('upload-percent').innerText = '0%';
        document.getElementById('upload-bar').style.width = '0%';
        document.getElementById('upload-info').innerText = `File: ${file.name} (${formatBytes(file.size)})`;

        // Gửi thông tin mô tả file trước
        transmitData(JSON.stringify({
            type: 'file-meta',
            name: file.name,
            size: file.size
        }));

        const chunkSize = useRelayFallback ? 32768 : 16384; // 16KB P2P hoặc 32KB Relay
        let offset = 0;
        const reader = new FileReader();

        reader.onload = (e) => {
            transmitData(e.target.result);
            offset += e.target.result.byteLength;

            // Tính và cập nhật % Upload
            const percent = Math.min(100, Math.round((offset / file.size) * 100));
            document.getElementById('upload-percent').innerText = `${percent}%`;
            document.getElementById('upload-bar').style.width = `${percent}%`;

            if (offset < file.size) {
                if (!useRelayFallback && dataChannel && dataChannel.bufferedAmount > 65536) {
                    setTimeout(() => readSlice(offset), 40);
                } else if (useRelayFallback) {
                    setTimeout(() => readSlice(offset), 15);
                } else {
                    readSlice(offset);
                }
            } else {
                btn.disabled = false;
                appendChat(`⬆️ Đã đẩy lên xong: ${file.name}`, 'sys');
                document.getElementById('upload-info').innerText = `Hoàn tất 100%: ${file.name}`;
                fileInput.value = '';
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
    code = str(random.randint(100000, 999999))
    while code in rooms:
        code = str(random.randint(100000, 999999))
    rooms[code] = 1
    join_room(code)
    emit('room_created', {'room': code})

@socketio.on('join_room')
def handle_join(data):
    code = data.get('room')
    if code not in rooms:
        emit('error_msg', {'msg': 'Mã phòng không tồn tại hoặc đã hết hạn!'})
        return
    if rooms[code] >= 2:
        emit('error_msg', {'msg': 'Phòng đã đủ 2 người!'})
        return
    rooms[code] += 1
    join_room(code)
    emit('joined_success')
    emit('peer_joined', to=code, include_self=False)

@socketio.on('signal')
def handle_signal(data):
    code = data.get('room')
    emit('signal', {'signal': data.get('signal')}, to=code, include_self=False)

@socketio.on('relay_data')
def handle_relay(data):
    code = data.get('room')
    emit('relay_data', data.get('payload'), to=code, include_self=False)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port)

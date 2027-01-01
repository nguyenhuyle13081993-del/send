import os
import random
import time
import uuid
from flask import Flask, render_template_string, request, jsonify, make_response

app = Flask(__name__)
app.config['SECRET_KEY'] = 'nguyen-huy-le-group-2027'

MAX_USERS = 10
TTL_SECONDS = 15 * 60  # Tự động xóa tin nhắn & file sau 15 phút (900 giây)
rooms = {}

def cleanup_rooms():
    now = time.time()
    empty_codes = []
    for code, r in list(rooms.items()):
        # 1. Xóa thành viên không hoạt động quá 30 giây
        expired_users = [uid for uid, info in r['members'].items() if now - info['last_seen'] > 30]
        for uid in expired_users:
            left_name = r['members'].pop(uid)['name']
            r['event_seq'] += 1
            r['events'].append({
                'id': r['event_seq'],
                'ts': now,
                'type': 'sys',
                'text': f'➖ {left_name} đã rời khỏi phòng.'
            })

        # 2. Tự động xóa tin nhắn & thông báo quá 15 phút trên server
        r['events'] = [ev for ev in r['events'] if now - ev.get('ts', now) <= TTL_SECONDS]

        # 3. Tự động xóa các file quá 15 phút để giải phóng RAM
        expired_files = [fid for fid, finfo in r['files'].items() if now - finfo.get('ts', now) > TTL_SECONDS]
        for fid in expired_files:
            r['files'].pop(fid, None)

        if len(r['members']) == 0:
            empty_codes.append(code)

    for code in empty_codes:
        rooms.pop(code, None)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="Pragma" content="no-cache">
    <meta http-equiv="Expires" content="0">
    <title>Chuyển Dữ Liệu & Chat Nhóm (Tối đa 10 người) - Nguyễn Huy Lê</title>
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

        h2 { text-align: center; color: #1e293b; margin: 8px 0 12px 0; font-size: 20px; }
        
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
        .ttl-note { font-size: 11px; color: #b45309; background: #fef3c7; padding: 4px 8px; border-radius: 6px; text-align: center; margin-bottom: 8px; font-weight: 600; }
        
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
        .bar-fill { height: 100%; width: 0%; transition: width 0.15s linear; }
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
            <button class="btn-chat-code" id="btn-create-chat" onclick="createChatOnlyRoom()">💬 Tạo Mã 4 Số Nhắn Tin Trực Tiếp</button>
        </div>

        <!-- Ô nhập mã 4 số để nhận file / vào chat -->
        <div class="box">
            <p style="margin-top:0; font-size:14px; color:#475569; font-weight: 600;">Nhập Mã 4 Chữ Số Để Nhận File hoặc Vào Chat</p>
            <input type="tel" id="room-input" maxlength="4" placeholder="••••">
            <button id="btn-join" onclick="joinRoom()">Vào Phòng</button>
        </div>
    </div>

    <!-- Màn hình phòng làm việc -->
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

        <div class="ttl-note">⏳ Bảo mật: Tin nhắn & dữ liệu sẽ tự động xóa sau 15 phút</div>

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
    let roomCode = '';
    let userId = '';
    let myName = '';
    let memberCount = 1;
    let lastEventId = 0;
    let pendingFiles = [];
    let isUploading = false;
    let downloadedFileIds = new Set();
    let pollTimer = null;
    let cleanupTimer = null;
    const MSG_TTL_MS = 15 * 60 * 1000; // 15 phút = 900.000 ms

    // 1. Khi bấm dấu + chọn file ở màn hình đầu
    async function handleInitialFiles(fileList) {
        if (!fileList || fileList.length === 0) return;
        pendingFiles = Array.from(fileList);
        document.getElementById('queued-files-info').innerText = `⏳ Đang tạo mã 4 số cho ${pendingFiles.length} file...`;
        await createRoomRequest();
    }

    // 2. Khi bấm nút Tạo Mã 4 Số Nhắn Tin
    async function createChatOnlyRoom() {
        pendingFiles = [];
        const btn = document.getElementById('btn-create-chat');
        btn.disabled = true;
        btn.innerText = '⏳ Đang tạo mã 4 số...';
        await createRoomRequest();
        btn.disabled = false;
        btn.innerText = '💬 Tạo Mã 4 Số Nhắn Tin Trực Tiếp';
    }

    async function createRoomRequest() {
        try {
            const res = await fetch('/api/create', { method: 'POST' });
            if (!res.ok) throw new Error('HTTP ' + res.status);
            const data = await res.json();
            if (data.error) {
                alert(data.error);
                return;
            }
            enterWorkspace(data);
        } catch (err) {
            document.getElementById('queued-files-info').innerText = '';
            alert('Không kết nối được máy chủ (' + err.message + '). Vui lòng kiểm tra lại mạng hoặc chờ Render khởi động!');
        }
    }

    // 3. Khi nhập mã 4 số để vào phòng
    async function joinRoom() {
        const code = document.getElementById('room-input').value.trim();
        if (code.length !== 4) return alert('Vui lòng nhập đủ 4 chữ số!');
        const btn = document.getElementById('btn-join');
        btn.disabled = true;
        try {
            const res = await fetch('/api/join', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ room: code })
            });
            const data = await res.json();
            btn.disabled = false;
            if (data.error) {
                alert(data.error);
                return;
            }
            enterWorkspace(data);
        } catch (err) {
            btn.disabled = false;
            alert('Lỗi kết nối tới máy chủ: ' + err.message);
        }
    }

    function enterWorkspace(data) {
        roomCode = data.room;
        userId = data.user_id;
        myName = data.your_name;
        memberCount = data.count;
        lastEventId = data.last_event_id || 0;

        document.getElementById('setup-screen').style.display = 'none';
        document.getElementById('workspace').style.display = 'block';
        document.getElementById('active-room').innerText = roomCode;
        updateMemberBadge(memberCount);

        appendSysMsg(`Bạn đã vào phòng mã ${roomCode} (${myName}). Đưa mã 4 số này cho tối đa 10 người cùng vào!`);

        startPolling();
        startAutoDeleteOldMessages();

        if (pendingFiles.length > 0) {
            processUploadQueue();
        }
    }

    function updateMemberBadge(count) {
        document.getElementById('conn-mode').innerText = `● Nhóm: ${count}/10 người`;
    }

    // Tự động dọn sạch các tin nhắn hiển thị trên màn hình đã quá 15 phút
    function startAutoDeleteOldMessages() {
        if (cleanupTimer) clearInterval(cleanupTimer);
        cleanupTimer = setInterval(() => {
            const now = Date.now();
            const box = document.getElementById('chat-box');
            const items = box.querySelectorAll('[data-created]');
            items.forEach(el => {
                const created = parseInt(el.getAttribute('data-created'), 10);
                if (now - created >= MSG_TTL_MS) {
                    el.remove();
                }
            });
        }, 5000);
    }

    function startPolling() {
        if (pollTimer) clearInterval(pollTimer);
        pollTimer = setInterval(async () => {
            if (!roomCode || !userId) return;
            try {
                const res = await fetch(`/api/poll?room=${roomCode}&user_id=${userId}&since=${lastEventId}&_t=${Date.now()}`);
                const data = await res.json();
                if (data.error) return;

                if (data.count !== undefined) {
                    updateMemberBadge(data.count);
                }

                if (data.events && data.events.length > 0) {
                    for (const ev of data.events) {
                        lastEventId = Math.max(lastEventId, ev.id);
                        if (ev.type === 'sys') {
                            appendSysMsg(ev.text);
                        } else if (ev.type === 'chat' && ev.sender_id !== userId) {
                            appendChat(ev.text, 'peer', ev.sender_name);
                        } else if (ev.type === 'file_ready' && ev.sender_id !== userId) {
                            if (!downloadedFileIds.has(ev.file_id)) {
                                downloadedFileIds.add(ev.file_id);
                                downloadFileFromServer(ev);
                            }
                        }
                    }
                }
            } catch (e) {}
        }, 1000);
    }

    async function sendMessage() {
        const input = document.getElementById('msg-input');
        const text = input.value.trim();
        if (!text || !roomCode) return;
        input.value = '';
        appendChat(text, 'me', myName);

        await fetch('/api/message', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ room: roomCode, user_id: userId, text: text })
        });
    }

    function appendChat(text, type, senderName) {
        const box = document.getElementById('chat-box');
        const row = document.createElement('div');
        row.className = `msg-row ${type}`;
        row.setAttribute('data-created', Date.now().toString());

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
        div.setAttribute('data-created', Date.now().toString());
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
        processUploadQueue();
    }

    function processUploadQueue() {
        if (isUploading || pendingFiles.length === 0) return;
        const nextFile = pendingFiles.shift();
        uploadSingleFile(nextFile);
    }

    async function uploadSingleFile(file) {
        isUploading = true;
        document.getElementById('upload-box').style.display = 'block';
        document.getElementById('upload-percent').innerText = '0%';
        document.getElementById('upload-bar').style.width = '0%';
        document.getElementById('upload-info').innerText = `Đang đẩy lên: ${file.name} (${formatBytes(file.size)})`;

        const chunkSize = 256 * 1024;
        const totalChunks = Math.max(1, Math.ceil(file.size / chunkSize));

        try {
            const initRes = await fetch('/api/file/init', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    room: roomCode,
                    user_id: userId,
                    name: file.name,
                    size: file.size,
                    total_chunks: totalChunks
                })
            });
            const initData = await initRes.json();
            if (initData.error) {
                alert(initData.error);
                isUploading = false;
                return;
            }
            const fileId = initData.file_id;

            for (let i = 0; i < totalChunks; i++) {
                const start = i * chunkSize;
                const end = Math.min(file.size, start + chunkSize);
                const slice = file.slice(start, end);
                const b64 = await blobToBase64(slice);

                await fetch('/api/file/chunk', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        room: roomCode,
                        file_id: fileId,
                        index: i,
                        data: b64
                    })
                });

                const percent = Math.min(100, Math.round(((i + 1) / totalChunks) * 100));
                document.getElementById('upload-percent').innerText = `${percent}%`;
                document.getElementById('upload-bar').style.width = `${percent}%`;
            }

            await fetch('/api/file/complete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    room: roomCode,
                    user_id: userId,
                    file_id: fileId
                })
            });

            appendSysMsg(`⬆️ Đã đẩy lên xong "${file.name}" (100%). Ai nhập mã ${roomCode} trong 15 phút tới đều tải được!`);
            document.getElementById('upload-info').innerText = `Hoàn tất 100%: ${file.name}`;
        } catch (err) {
            alert('Lỗi khi đẩy file lên: ' + file.name);
        }

        isUploading = false;
        setTimeout(processUploadQueue, 200);
    }

    async function downloadFileFromServer(meta) {
        document.getElementById('download-box').style.display = 'block';
        document.getElementById('download-percent').innerText = '0%';
        document.getElementById('download-bar').style.width = '0%';
        document.getElementById('download-info').innerText = `Từ ${meta.sender_name}: ${meta.name} (${formatBytes(meta.size)})`;

        const totalChunks = meta.total_chunks;
        const parts = [];

        try {
            for (let i = 0; i < totalChunks; i++) {
                const res = await fetch(`/api/file/chunk?room=${roomCode}&file_id=${meta.file_id}&index=${i}`);
                const data = await res.json();
                if (data.error) throw new Error(data.error);

                parts.push(base64ToUint8Array(data.data));

                const percent = Math.min(100, Math.round(((i + 1) / totalChunks) * 100));
                document.getElementById('download-percent').innerText = `${percent}%`;
                document.getElementById('download-bar').style.width = `${percent}%`;
            }

            const blob = new Blob(parts);
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = meta.name;
            document.body.appendChild(a);
            a.click();
            a.remove();

            appendSysMsg(`⬇️ Đã tải xuống xong "${meta.name}" từ ${meta.sender_name}`);
            document.getElementById('download-info').innerText = `Hoàn tất 100%: ${meta.name}`;
        } catch (err) {
            appendSysMsg(`❌ Lỗi tải file "${meta.name}"`);
        }
    }

    function blobToBase64(blob) {
        return new Promise((resolve) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.readAsDataURL(blob);
        });
    }

    function base64ToUint8Array(base64) {
        const binaryString = atob(base64);
        const len = binaryString.length;
        const bytes = new Uint8Array(len);
        for (let i = 0; i < len; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }
        return bytes;
    }
</script>
</body>
</html>
"""

@app.route('/')
def index():
    resp = make_response(render_template_string(HTML_TEMPLATE))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    resp.headers['Pragma'] = 'no-cache'
    resp.headers['Expires'] = '0'
    return resp

@app.route('/api/create', methods=['POST'])
def api_create():
    cleanup_rooms()
    code = str(random.randint(1000, 9999))
    while code in rooms:
        code = str(random.randint(1000, 9999))

    user_id = str(uuid.uuid4())
    member_name = "Thành viên 1"
    rooms[code] = {
        'members': {user_id: {'name': member_name, 'last_seen': time.time()}},
        'counter': 1,
        'events': [],
        'event_seq': 0,
        'files': {}
    }
    return jsonify({
        'room': code,
        'user_id': user_id,
        'your_name': member_name,
        'count': 1,
        'last_event_id': 0
    })

@app.route('/api/join', methods=['POST'])
def api_join():
    cleanup_rooms()
    body = request.get_json(silent=True) or {}
    code = str(body.get('room', '')).strip()
    if code not in rooms:
        return jsonify({'error': 'Mã 4 số không tồn tại hoặc đã hết hạn 15 phút!'}), 404

    r = rooms[code]
    if len(r['members']) >= MAX_USERS:
        return jsonify({'error': f'Phòng đã đầy ({MAX_USERS}/{MAX_USERS} người)!'}), 400

    now = time.time()
    r['counter'] += 1
    user_id = str(uuid.uuid4())
    member_name = f"Thành viên {r['counter']}"
    r['members'][user_id] = {'name': member_name, 'last_seen': now}

    r['event_seq'] += 1
    r['events'].append({
        'id': r['event_seq'],
        'ts': now,
        'type': 'sys',
        'text': f'➕ {member_name} đã tham gia phòng.'
    })

    # Lấy các file còn hạn trong 15 phút để người vào sau tải luôn
    existing_files = [
        ev for ev in r['events']
        if ev.get('type') == 'file_ready' and (now - ev.get('ts', now) <= TTL_SECONDS)
    ]
    start_since = existing_files[0]['id'] - 1 if existing_files else r['event_seq']

    return jsonify({
        'room': code,
        'user_id': user_id,
        'your_name': member_name,
        'count': len(r['members']),
        'last_event_id': start_since
    })

@app.route('/api/poll', methods=['GET'])
def api_poll():
    code = request.args.get('room', '')
    user_id = request.args.get('user_id', '')
    since = int(request.args.get('since', 0))

    if code not in rooms:
        return jsonify({'error': 'Phòng không tồn tại'}), 404

    r = rooms[code]
    now = time.time()
    if user_id in r['members']:
        r['members'][user_id]['last_seen'] = now

    cleanup_rooms()
    if code not in rooms:
        return jsonify({'error': 'Phòng đã đóng'}), 404

    new_events = [
        ev for ev in r['events']
        if ev['id'] > since and (now - ev.get('ts', now) <= TTL_SECONDS)
    ]
    return jsonify({
        'count': len(r['members']),
        'events': new_events
    })

@app.route('/api/message', methods=['POST'])
def api_message():
    body = request.get_json(silent=True) or {}
    code = body.get('room', '')
    user_id = body.get('user_id', '')
    text = str(body.get('text', '')).strip()

    if code in rooms and user_id in rooms[code]['members'] and text:
        r = rooms[code]
        now = time.time()
        r['members'][user_id]['last_seen'] = now
        sender_name = r['members'][user_id]['name']
        r['event_seq'] += 1
        r['events'].append({
            'id': r['event_seq'],
            'ts': now,
            'type': 'chat',
            'sender_id': user_id,
            'sender_name': sender_name,
            'text': text
        })
        return jsonify({'ok': True})
    return jsonify({'error': 'Không gửi được tin nhắn'}), 400

@app.route('/api/file/init', methods=['POST'])
def api_file_init():
    body = request.get_json(silent=True) or {}
    code = body.get('room', '')
    user_id = body.get('user_id', '')
    if code not in rooms or user_id not in rooms[code]['members']:
        return jsonify({'error': 'Phòng không hợp lệ'}), 400

    r = rooms[code]
    file_id = str(uuid.uuid4())
    r['files'][file_id] = {
        'ts': time.time(),
        'name': body.get('name', 'file'),
        'size': int(body.get('size', 0)),
        'sender_id': user_id,
        'sender_name': r['members'][user_id]['name'],
        'total_chunks': int(body.get('total_chunks', 1)),
        'chunks': {}
    }
    return jsonify({'file_id': file_id})

@app.route('/api/file/chunk', methods=['POST'])
def api_file_chunk_post():
    body = request.get_json(silent=True) or {}
    code = body.get('room', '')
    file_id = body.get('file_id', '')
    idx = int(body.get('index', 0))
    data = body.get('data', '')

    if code in rooms and file_id in rooms[code]['files']:
        rooms[code]['files'][file_id]['chunks'][idx] = data
        return jsonify({'ok': True})
    return jsonify({'error': 'Lỗi lưu mảnh file'}), 400

@app.route('/api/file/complete', methods=['POST'])
def api_file_complete():
    body = request.get_json(silent=True) or {}
    code = body.get('room', '')
    user_id = body.get('user_id', '')
    file_id = body.get('file_id', '')

    if code in rooms and file_id in rooms[code]['files']:
        r = rooms[code]
        f = r['files'][file_id]
        now = time.time()
        r['event_seq'] += 1
        r['events'].append({
            'id': r['event_seq'],
            'ts': now,
            'type': 'file_ready',
            'file_id': file_id,
            'sender_id': user_id,
            'sender_name': f['sender_name'],
            'name': f['name'],
            'size': f['size'],
            'total_chunks': f['total_chunks']
        })
        return jsonify({'ok': True})
    return jsonify({'error': 'Không tìm thấy file'}), 400

@app.route('/api/file/chunk', methods=['GET'])
def api_file_chunk_get():
    code = request.args.get('room', '')
    file_id = request.args.get('file_id', '')
    idx = int(request.args.get('index', 0))

    if code in rooms and file_id in rooms[code]['files']:
        chunks = rooms[code]['files'][file_id]['chunks']
        if idx in chunks:
            return jsonify({'data': chunks[idx]})
    return jsonify({'error': 'File đã hết hạn 15 phút hoặc không tồn tại'}), 404

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)

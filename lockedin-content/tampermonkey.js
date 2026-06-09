// ==UserScript==
// @name         Locked In — Pinterest to VPS
// @namespace    http://tampermonkey.net/
// @version      7.0
// @description  Click LI button on any Pinterest pin — sends photo directly to VPS inbox
// @match        https://www.pinterest.com/*
// @grant        GM_xmlhttpRequest
// @connect      YOUR_VPS_IP
// @connect      pinimg.com
// @connect      i.pinimg.com
// ==/UserScript==

(function () {
    'use strict';

    var VPS_URL = 'http://YOUR_VPS_IP:5555/upload';

    function isPinPage() {
        return /\/pin\/\d+/.test(window.location.href);
    }

    function getImageUrl() {
        if (!isPinPage()) return null;
        var imgs = Array.from(document.querySelectorAll('img[src*="pinimg.com"]'));
        imgs = imgs.filter(function(img) { return img.naturalWidth > 100 && img.naturalHeight > 100; });
        if (!imgs.length) return null;
        imgs.sort(function(a, b) { return (b.naturalWidth * b.naturalHeight) - (a.naturalWidth * a.naturalHeight); });
        return imgs[0].src
            .replace('/236x/', '/736x/')
            .replace('/474x/', '/736x/')
            .replace('/564x/', '/736x/');
    }

    function showToast(msg, color) {
        color = color || '#111';
        var t = document.getElementById('li-toast');
        if (t) t.remove();
        t = document.createElement('div');
        t.id = 'li-toast';
        t.textContent = msg;
        t.style.cssText = 'position:fixed;bottom:80px;right:28px;background:' + color + ';color:#fff;padding:10px 16px;border-radius:8px;font-size:13px;z-index:99999;box-shadow:0 4px 12px rgba(0,0,0,0.3);';
        document.body.appendChild(t);
        setTimeout(function() { if (t.parentNode) t.remove(); }, 3000);
    }

    function arrayBufferToBase64(buffer) {
        var bytes = new Uint8Array(buffer);
        var binary = '';
        var chunk = 8192;
        for (var i = 0; i < bytes.length; i += chunk) {
            binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
        }
        return btoa(binary);
    }

    function tryDownload(url, callback) {
        GM_xmlhttpRequest({
            method: 'GET',
            url: url,
            responseType: 'arraybuffer',
            headers: {
                'Referer': 'https://www.pinterest.com/',
                'User-Agent': navigator.userAgent,
            },
            onload: function(res) {
                if (res.status === 200 && res.response && res.response.byteLength > 5000) {
                    callback(null, res.response);
                } else {
                    callback('bad response: ' + res.status + ' size: ' + (res.response ? res.response.byteLength : 0));
                }
            },
            onerror: function(e) { callback('network error'); }
        });
    }

    function sendToVPS() {
        if (!isPinPage()) { showToast('Open a pin first', '#c0392b'); return; }
        var imgUrl = getImageUrl();
        if (!imgUrl) { showToast('No image found — wait for pin to load', '#c0392b'); return; }

        showToast('Downloading...', '#555');

        tryDownload(imgUrl, function(err, buffer) {
            if (err) {
                // Retry with 474x
                var fallback = imgUrl.replace('/736x/', '/474x/');
                tryDownload(fallback, function(err2, buf2) {
                    if (err2) { showToast('Skip this pin — not downloadable', '#c0392b'); return; }
                    upload(buf2, fallback);
                });
                return;
            }
            upload(buffer, imgUrl);
        });
    }

    function upload(buffer, imgUrl) {
        showToast('Sending to VPS...', '#555');
        var ext = imgUrl.split('?')[0].split('.').pop().toLowerCase();
        if (!['jpg','jpeg','png','webp'].includes(ext)) ext = 'jpg';
        var filename = 'LI_' + Date.now() + '.' + ext;
        var b64 = arrayBufferToBase64(buffer);

        GM_xmlhttpRequest({
            method: 'POST',
            url: VPS_URL,
            headers: { 'Content-Type': 'application/json' },
            data: JSON.stringify({ filename: filename, data: b64 }),
            onload: function(res) {
                try {
                    var data = JSON.parse(res.responseText);
                    if (data.ok) {
                        showToast('✅ Saved to ' + data.account, '#27ae60');
                    } else {
                        showToast('VPS error: ' + data.error, '#c0392b');
                    }
                } catch(e) {
                    showToast('✅ Sent to VPS', '#27ae60');
                }
            },
            onerror: function() { showToast('Cannot reach VPS', '#c0392b'); }
        });
    }

    var btn = document.createElement('button');
    btn.textContent = '⬇ LI';
    btn.style.cssText = 'position:fixed;bottom:28px;right:28px;background:#000;color:#fff;border:none;padding:10px 16px;border-radius:8px;font-size:13px;font-weight:bold;cursor:pointer;z-index:99999;box-shadow:0 4px 12px rgba(0,0,0,0.4);';
    btn.onclick = sendToVPS;
    document.body.appendChild(btn);
})();

async function loadImage() {
    try {
        const resp = await fetch('/api/current');
        const data = await resp.json();

        if (data.filename) {
            const canvas = document.getElementById('canvas');
            canvas.innerHTML = '<img src="/data/uploads/' + data.filename + '">';

            const descDiv = document.getElementById('description');
            const currentMeta = document.getElementById('currentMeta');
            const currentText = document.getElementById('currentText');

            // 当前结果
            let metaText = '';
            if (data.model) {
                metaText += '[' + data.model + ']';
            }
            if (data.elapsed > 0) {
                metaText += '[' + data.elapsed + 's]';
            }
            currentMeta.textContent = metaText;

            if (data.description) {
                currentText.textContent = data.description;
                descDiv.classList.remove('loading');
            } else {
                currentText.textContent = '正在分析图片...';
                descDiv.classList.add('loading');
            }

            // 显示历史记录
            const historyDiv = document.getElementById('history');
            const historyList = document.getElementById('historyList');
            if (data.history && data.history.length > 0) {
                historyDiv.style.display = 'block';
                historyList.innerHTML = data.history.map((item, idx) => {
                    const desc = item.description ? item.description : '';
                    // 格式化时间戳为 HH:MM:SS
                    const timeStr = item.time ? new Date(item.time * 1000).toLocaleTimeString('zh-CN', { hour12: false }) : '';
                    return '<div class="history-item"><div class="history-model">[' + timeStr + '] [' + item.model + '] [' + item.elapsed + 's]</div><div class="history-desc">' + desc + '</div></div>';
                }).join('');
            }
        }
    } catch(e) {
        console.error(e);
    }
}

// 每3秒刷新一次
loadImage();
setInterval(loadImage, 3000);

// Configuración de Marked
marked.setOptions({
    highlight: function(code, lang) {
        const language = hljs.getLanguage(lang) ? lang : 'plaintext';
        return hljs.highlight(code, { language }).value;
    },
    langPrefix: 'hljs language-'
});

const socket = io();
let currentSessionId = null;
const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const statusText = document.getElementById('status-text');
const imageInput = document.getElementById('imageInput');
const imagePreviewContainer = document.getElementById('image-preview-container');
const imagePreviews = document.getElementById('image-previews');
const fileInput = document.getElementById('fileInput');
const fileInputLabel = document.getElementById('file-input-label');
const filePreviewContainer = document.getElementById('file-preview-container');
const fileNameDisplay = document.getElementById('file-name-display');
const activeCommandIndicator = document.getElementById('active-command-indicator');
const activeCommandName = document.getElementById('active-command-name');

let currentBotMsgDiv = null;
let rawMarkdown = "";
let selectedImagesBase64 = [];

// Estado de comandos
let activeCommand = null;
let archivoBase64 = null;
let archivoNombre = null;

// --- Toolbar de comandos ---
const commandLabels = {
    'extraer': 'Extraer datos',
    'transcribir': 'Transcribir',
    'placas': 'Detectar placas',
    'analizar': 'Analizar datos'
};

function setCommand(cmd) {
    // Toggle: si se clickea el mismo comando, desactivar
    if (activeCommand === cmd) {
        cmd = null;
    }
    activeCommand = cmd;

    // Actualizar UI de botones
    document.querySelectorAll('.cmd-btn').forEach(btn => {
        btn.classList.remove('bg-blue-100', 'border-blue-500', 'text-blue-700', 'ring-2', 'ring-blue-300');
        btn.classList.add('bg-gray-50', 'border-gray-300');
    });

    if (cmd) {
        const activeBtn = document.getElementById('cmd-' + cmd);
        if (activeBtn) {
            activeBtn.classList.remove('bg-gray-50', 'border-gray-300');
            activeBtn.classList.add('bg-blue-100', 'border-blue-500', 'text-blue-700', 'ring-2', 'ring-blue-300');
        }
        activeCommandIndicator.classList.remove('hidden');
        activeCommandName.textContent = commandLabels[cmd] || cmd;
    } else {
        activeCommandIndicator.classList.add('hidden');
    }

    // Mostrar/ocultar input de archivo para /analizar
    if (cmd === 'analizar') {
        fileInputLabel.classList.remove('hidden');
        userInput.placeholder = 'Describe el análisis (ej: "gráfica de barras de ventas")...';
    } else {
        fileInputLabel.classList.add('hidden');
        clearFile();
        userInput.placeholder = 'Escribe tu mensaje...';
    }
}

// --- Manejo de archivo CSV/Excel ---
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (event) => {
        const dataUrl = event.target.result;
        archivoBase64 = dataUrl.split(',')[1];
        archivoNombre = file.name;
        fileNameDisplay.textContent = file.name;
        filePreviewContainer.style.display = 'flex';
    };
    reader.readAsDataURL(file);
});

function clearFile() {
    archivoBase64 = null;
    archivoNombre = null;
    fileInput.value = '';
    fileNameDisplay.textContent = '';
    filePreviewContainer.style.display = 'none';
}

// Manejo de carga de imágenes (múltiples)
imageInput.addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    selectedImagesBase64 = [];
    imagePreviews.innerHTML = '';

    let loaded = 0;
    files.forEach(file => {
        const reader = new FileReader();
        reader.onload = (event) => {
            const dataUrl = event.target.result;
            const base64 = dataUrl.split(',')[1];
            selectedImagesBase64.push(base64);

            const img = document.createElement('img');
            img.src = dataUrl;
            img.className = 'h-20 w-20 object-cover rounded-lg border';
            imagePreviews.appendChild(img);

            loaded++;
            if (loaded === files.length) {
                imagePreviewContainer.style.display = 'flex';
            }
        };
        reader.readAsDataURL(file);
    });
});

function clearImages() {
    selectedImagesBase64 = [];
    imageInput.value = '';
    imagePreviews.innerHTML = '';
    imagePreviewContainer.style.display = 'none';
}

// --- Socket events ---
socket.on('session_assigned', (data) => {
    currentSessionId = data.session_id;
    statusText.innerText = "Sesión Activa: " + currentSessionId.substring(0,8);
    statusText.classList.add('text-green-600');
});

socket.on('imagen_progreso', (data) => {
    statusText.innerText = `Procesando imagen ${data.actual} de ${data.total}...`;
});

socket.on('respuesta_chunk', (data) => {
    if (!currentBotMsgDiv) {
        currentBotMsgDiv = document.createElement('div');
        currentBotMsgDiv.className = "mensaje-bot p-4 rounded-2xl max-w-[85%] shadow-sm prose prose-sm";
        chatBox.appendChild(currentBotMsgDiv);
        rawMarkdown = "";
    }
    rawMarkdown += data.chunk;
    currentBotMsgDiv.innerHTML = marked.parse(rawMarkdown);
    currentBotMsgDiv.querySelectorAll('pre code').forEach((block) => {
        hljs.highlightElement(block);
    });
    chatBox.scrollTop = chatBox.scrollHeight;
});

socket.on('respuesta_finalizada', (data) => {
    statusText.innerText = "Conectado";
    userInput.disabled = false;
    sendBtn.disabled = false;
    currentBotMsgDiv = null;

    // Si el servidor generó un Excel, añadir botón de descarga
    if (data.excel_url) {
        const lastBotMsg = chatBox.querySelector('.mensaje-bot:last-of-type') || chatBox.lastElementChild;
        const downloadLink = document.createElement('a');
        downloadLink.href = data.excel_url;
        downloadLink.className = "mt-3 inline-flex items-center px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 transition-colors";
        downloadLink.innerHTML = `
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path></svg>
            Descargar Excel
        `;
        downloadLink.setAttribute('download', 'datos_extraidos.xlsx');
        lastBotMsg.appendChild(downloadLink);
    }

    chatBox.scrollTop = chatBox.scrollHeight;
});

// --- Renderizar widgets ---
socket.on('renderizar_widget', (data) => {
    switch(data.type) {
        case 'chart':              renderChartWidget(data); break;
        case 'transcripcion':      renderTranscriptionWidget(data); break;
        case 'placas':             renderPlateWidget(data); break;
        case 'resumen_datos':      renderDataSummaryWidget(data); break;
        case 'sugerencia_columnas': renderColumnSuggestionsWidget(data); break;
    }
});

// --- Colores para gráficas ---
const chartColors = [
    'rgba(59, 130, 246, 0.7)',
    'rgba(16, 185, 129, 0.7)',
    'rgba(245, 158, 11, 0.7)',
    'rgba(239, 68, 68, 0.7)',
    'rgba(139, 92, 246, 0.7)',
    'rgba(236, 72, 153, 0.7)',
    'rgba(20, 184, 166, 0.7)',
    'rgba(251, 146, 60, 0.7)',
];
const chartBorderColors = [
    'rgba(59, 130, 246, 1)',
    'rgba(16, 185, 129, 1)',
    'rgba(245, 158, 11, 1)',
    'rgba(239, 68, 68, 1)',
    'rgba(139, 92, 246, 1)',
    'rgba(236, 72, 153, 1)',
    'rgba(20, 184, 166, 1)',
    'rgba(251, 146, 60, 1)',
];

function renderChartWidget(config) {
    const container = document.createElement('div');
    container.className = "self-start bg-white rounded-2xl shadow-md p-4 w-full border border-gray-200 my-2";

    const title = document.createElement('h3');
    title.className = "text-sm font-bold text-gray-700 mb-2";
    title.textContent = config.title || 'Gráfica';
    container.appendChild(title);

    const canvasWrapper = document.createElement('div');
    canvasWrapper.style.position = 'relative';
    canvasWrapper.style.height = '300px';
    canvasWrapper.style.width = '100%';
    container.appendChild(canvasWrapper);

    const canvas = document.createElement('canvas');
    const canvasId = 'chart-' + Date.now();
    canvas.id = canvasId;
    canvasWrapper.appendChild(canvas);

    chatBox.appendChild(container);
    chatBox.scrollTop = chatBox.scrollHeight;

    // Asignar colores a datasets
    const datasets = config.datasets.map((ds, i) => {
        const color = chartColors[i % chartColors.length];
        const borderColor = chartBorderColors[i % chartBorderColors.length];
        return {
            ...ds,
            backgroundColor: config.chart_type === 'pie' ? config.labels.map((_, j) => chartColors[j % chartColors.length]) : color,
            borderColor: config.chart_type === 'pie' ? config.labels.map((_, j) => chartBorderColors[j % chartBorderColors.length]) : borderColor,
            borderWidth: 1,
            fill: config.chart_type === 'line' ? false : undefined
        };
    });

    // Ajustar altura según cantidad de etiquetas
    const labelCount = config.labels.length;
    if (labelCount > 10) {
        canvasWrapper.style.height = '400px';
    }

    new Chart(canvas, {
        type: config.chart_type,
        data: {
            labels: config.labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: config.datasets.length > 1 || config.chart_type === 'pie' },
                tooltip: {
                    callbacks: {
                        title: function(items) {
                            return items[0]?.label || '';
                        }
                    }
                }
            },
            scales: config.chart_type === 'pie' ? {} : {
                x: {
                    ticks: {
                        autoSkip: false,
                        maxRotation: 45,
                        minRotation: 0,
                        font: { size: 11 }
                    }
                },
                y: { beginAtZero: true }
            }
        }
    });
}

function renderTranscriptionWidget(data) {
    const container = document.createElement('div');
    container.className = "self-start bg-gray-50 border border-gray-300 rounded-2xl p-4 max-w-[90%] my-2 shadow-sm";

    const header = document.createElement('div');
    header.className = "flex items-center justify-between mb-2";

    const label = document.createElement('span');
    label.className = "text-xs font-bold text-gray-500 uppercase tracking-wide";
    label.textContent = "Transcripción";
    header.appendChild(label);

    const copyBtn = document.createElement('button');
    copyBtn.className = "px-3 py-1 bg-blue-600 text-white text-xs rounded-lg hover:bg-blue-700 transition-colors";
    copyBtn.textContent = "Copiar";
    copyBtn.addEventListener('click', () => {
        navigator.clipboard.writeText(data.texto).then(() => {
            copyBtn.textContent = "Copiado!";
            setTimeout(() => { copyBtn.textContent = "Copiar"; }, 2000);
        });
    });
    header.appendChild(copyBtn);
    container.appendChild(header);

    const pre = document.createElement('pre');
    pre.className = "text-sm text-gray-800 whitespace-pre-wrap font-mono bg-white p-3 rounded-lg border max-h-80 overflow-y-auto";
    pre.textContent = data.texto;
    container.appendChild(pre);

    chatBox.appendChild(container);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function renderPlateWidget(data) {
    const container = document.createElement('div');
    container.className = "self-start max-w-[90%] my-2";

    const label = document.createElement('div');
    label.className = "text-xs font-bold text-gray-500 uppercase tracking-wide mb-2";
    label.textContent = "Placas detectadas";
    container.appendChild(label);

    const grid = document.createElement('div');
    grid.className = "flex flex-wrap gap-2";

    data.placas.forEach(placa => {
        const card = document.createElement('div');
        card.className = "bg-yellow-100 border-2 border-yellow-400 rounded-xl px-4 py-2 flex items-center space-x-2 shadow-sm";

        const icon = document.createElement('span');
        icon.textContent = "\uD83D\uDE97";
        icon.className = "text-lg";
        card.appendChild(icon);

        const text = document.createElement('span');
        text.className = "font-bold text-lg text-gray-800 tracking-wider";
        text.textContent = placa;
        card.appendChild(text);

        grid.appendChild(card);
    });

    container.appendChild(grid);
    chatBox.appendChild(container);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function renderDataSummaryWidget(data) {
    const container = document.createElement('div');
    container.className = "self-start bg-blue-50 border border-blue-200 rounded-2xl p-4 max-w-[90%] my-2 shadow-sm";

    const header = document.createElement('div');
    header.className = "flex items-center space-x-2 mb-3";
    header.innerHTML = `<span class="text-lg">&#128193;</span><span class="font-bold text-sm text-blue-800">${data.nombre_archivo}</span>`;
    container.appendChild(header);

    for (const [hoja, info] of Object.entries(data.hojas)) {
        const sheetDiv = document.createElement('div');
        sheetDiv.className = "mb-2 bg-white rounded-lg p-3 border border-blue-100";

        const sheetTitle = document.createElement('div');
        sheetTitle.className = "font-medium text-sm text-gray-700 mb-2";
        sheetTitle.textContent = `Hoja: ${hoja} (${info.row_count} filas)`;
        sheetDiv.appendChild(sheetTitle);

        const colsDiv = document.createElement('div');
        colsDiv.className = "flex flex-wrap gap-1";
        info.columns.forEach(col => {
            const dtype = info.dtypes?.[col] || '';
            const isNumeric = dtype.includes('int') || dtype.includes('float');
            const chip = document.createElement('span');
            chip.className = `text-xs px-2 py-0.5 rounded-full cursor-pointer hover:opacity-80 ${isNumeric ? 'bg-green-100 text-green-700 border border-green-300' : 'bg-gray-100 text-gray-600 border border-gray-300'}`;
            chip.textContent = col;
            chip.title = dtype;
            chip.addEventListener('click', () => {
                userInput.value += (userInput.value ? ' ' : '') + col;
                userInput.focus();
            });
            colsDiv.appendChild(chip);
        });
        sheetDiv.appendChild(colsDiv);
        container.appendChild(sheetDiv);
    }

    const legend = document.createElement('div');
    legend.className = "text-xs text-gray-400 mt-2";
    legend.innerHTML = '<span class="inline-block w-2 h-2 rounded-full bg-green-200 mr-1"></span>Numérica <span class="inline-block w-2 h-2 rounded-full bg-gray-200 mr-1 ml-2"></span>Texto &mdash; Click en columna para insertarla';
    container.appendChild(legend);

    chatBox.appendChild(container);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function renderColumnSuggestionsWidget(data) {
    const container = document.createElement('div');
    container.className = "self-start bg-amber-50 border border-amber-300 rounded-2xl p-4 max-w-[90%] my-2 shadow-sm";

    const header = document.createElement('div');
    header.className = "font-bold text-sm text-amber-800 mb-2";
    header.textContent = "Columnas no encontradas";
    container.appendChild(header);

    if (data.no_encontradas && data.no_encontradas.length) {
        const missing = document.createElement('div');
        missing.className = "mb-3";
        data.no_encontradas.forEach(col => {
            const tag = document.createElement('span');
            tag.className = "text-xs px-2 py-0.5 rounded-full bg-red-100 text-red-700 border border-red-300 mr-1";
            tag.textContent = col;
            missing.appendChild(tag);
        });
        container.appendChild(missing);
    }

    const label = document.createElement('div');
    label.className = "text-xs font-medium text-gray-600 mb-1";
    label.textContent = "Columnas disponibles (click para insertar):";
    container.appendChild(label);

    const colsDiv = document.createElement('div');
    colsDiv.className = "flex flex-wrap gap-1";
    data.columnas_disponibles.forEach(col => {
        const chip = document.createElement('span');
        chip.className = "text-xs px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 border border-blue-300 cursor-pointer hover:bg-blue-200";
        chip.textContent = col;
        chip.addEventListener('click', () => {
            userInput.value += (userInput.value ? ', ' : '') + col;
            userInput.focus();
        });
        colsDiv.appendChild(chip);
    });
    container.appendChild(colsDiv);

    chatBox.appendChild(container);
    chatBox.scrollTop = chatBox.scrollHeight;
}

socket.on('error', (data) => {
    const errorDiv = document.createElement('div');
    errorDiv.className = "bg-red-100 text-red-700 p-2 rounded text-center text-xs";
    errorDiv.innerText = "Error: " + data.msg;
    chatBox.appendChild(errorDiv);
    userInput.disabled = false;
    sendBtn.disabled = false;
});

// --- Enviar mensaje ---
function enviar() {
    const msg = userInput.value.trim();
    if ((msg || selectedImagesBase64.length > 0 || archivoBase64) && currentSessionId) {
        const userDiv = document.createElement('div');
        userDiv.className = "mensaje-user p-3 rounded-2xl max-w-[80%] shadow-md flex flex-col space-y-2";

        // Mostrar badge de comando activo
        if (activeCommand) {
            const badge = document.createElement('span');
            badge.className = "text-xs bg-blue-800 text-blue-100 px-2 py-0.5 rounded-full self-start";
            badge.textContent = '/' + activeCommand;
            userDiv.appendChild(badge);
        }

        // Mostrar imágenes en la burbuja del usuario
        selectedImagesBase64.forEach(b64 => {
            const img = document.createElement('img');
            img.src = `data:image/jpeg;base64,${b64}`;
            img.className = "rounded-lg max-h-60 w-auto object-contain";
            userDiv.appendChild(img);
        });

        // Mostrar nombre de archivo si hay
        if (archivoNombre) {
            const fileTag = document.createElement('span');
            fileTag.className = "text-xs bg-green-800 text-green-100 px-2 py-0.5 rounded-full self-start";
            fileTag.textContent = archivoNombre;
            userDiv.appendChild(fileTag);
        }

        if (msg) {
            const textSpan = document.createElement('span');
            textSpan.innerText = msg;
            userDiv.appendChild(textSpan);
        }

        chatBox.appendChild(userDiv);

        socket.emit('enviar_mensaje', {
            session_id: currentSessionId,
            mensaje: msg,
            imagenes: selectedImagesBase64,
            comando: activeCommand,
            archivo_base64: archivoBase64,
            archivo_nombre: archivoNombre
        });

        userInput.value = '';
        clearImages();
        clearFile();
        userInput.disabled = true;
        sendBtn.disabled = true;
        currentBotMsgDiv = null;
        if (activeCommand === 'analizar') {
            statusText.innerText = "Analizando datos...";
        }
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

sendBtn.addEventListener('click', enviar);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') enviar();
});

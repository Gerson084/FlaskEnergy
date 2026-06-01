// EnergyGrid - Main JavaScript

/**
 * Función para obtener color según porcentaje de consumo
 * @param {number} percentage - Porcentaje de consumo (0-100)
 * @returns {string} Código de color hexadecimal
 */
function getColorByConsumption(percentage) {
    if (percentage < 50) return '#00FF00';      // Verde
    if (percentage < 75) return '#FFFF00';      // Amarillo
    if (percentage < 90) return '#FFA500';      // Naranja
    return '#FF0000';                           // Rojo
}

/**
 * Función para obtener clase CSS según porcentaje de consumo
 * @param {number} percentage - Porcentaje de consumo (0-100)
 * @returns {string} Nombre de la clase CSS
 */
function getConsumptionClass(percentage) {
    if (percentage < 50) return 'consumption-low';
    if (percentage < 75) return 'consumption-medium';
    return 'consumption-high';
}

/**
 * Mostrar notificación de éxito
 * @param {string} message - Mensaje a mostrar
 */
function showSuccessMessage(message) {
    showAlert(message, 'success');
}

/**
 * Mostrar notificación de error
 * @param {string} message - Mensaje a mostrar
 */
function showErrorMessage(message) {
    showAlert(message, 'danger');
}

/**
 * Mostrar notificación de advertencia
 * @param {string} message - Mensaje a mostrar
 */
function showWarningMessage(message) {
    showAlert(message, 'warning');
}

/**
 * Mostrar alerta genérica
 * @param {string} message - Mensaje
 * @param {string} type - Tipo de alerta (success, danger, warning, info)
 */
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insertar al inicio del main-content
    const mainContent = document.querySelector('.main-content');
    if (mainContent) {
        mainContent.insertBefore(alertDiv, mainContent.firstChild);
    } else {
        document.body.insertBefore(alertDiv, document.body.firstChild);
    }
    
    // Auto-cerrar después de 5 segundos
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

/**
 * Formatear fecha y hora
 * @param {Date} date - Fecha a formatear
 * @returns {string} Fecha formateada
 */
function formatDate(date) {
    if (typeof date === 'string') {
        date = new Date(date);
    }
    return new Intl.DateTimeFormat('es-ES', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    }).format(date);
}

/**
 * Hacer solicitud AJAX con manejo de errores
 * @param {string} url - URL de la solicitud
 * @param {object} options - Opciones de fetch
 * @returns {Promise} Promise con la respuesta JSON
 */
async function fetchAPI(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || `Error ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        showErrorMessage(`Error: ${error.message}`);
        throw error;
    }
}

/**
 * Confirmar acción
 * @param {string} message - Mensaje de confirmación
 * @returns {boolean} true si confirma, false si cancela
 */
function confirmAction(message) {
    return confirm(message);
}

/**
 * Eliminar elemento con confirmación
 * @param {string} url - URL para eliminar
 * @param {string} name - Nombre del elemento
 * @param {function} callback - Función a ejecutar después de eliminar
 */
async function deleteItem(url, name, callback) {
    if (!confirmAction(`¿Estás seguro que deseas eliminar ${name}?`)) {
        return;
    }
    
    try {
        await fetchAPI(url, {
            method: 'POST'
        });
        
        showSuccessMessage(`${name} eliminado exitosamente`);
        
        if (callback) {
            callback();
        } else {
            location.reload();
        }
    } catch (error) {
        showErrorMessage(`Error al eliminar ${name}`);
    }
}

/**
 * Validar email
 * @param {string} email - Email a validar
 * @returns {boolean} true si es válido
 */
function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

/**
 * Validar contraseña fuerte
 * @param {string} password - Contraseña a validar
 * @returns {object} Objeto con validación y mensajes
 */
function validatePassword(password) {
    const errors = [];
    
    if (password.length < 8) {
        errors.push('Mínimo 8 caracteres');
    }
    if (!/[A-Z]/.test(password)) {
        errors.push('Al menos una letra mayúscula');
    }
    if (!/[a-z]/.test(password)) {
        errors.push('Al menos una letra minúscula');
    }
    if (!/[0-9]/.test(password)) {
        errors.push('Al menos un número');
    }
    
    return {
        isValid: errors.length === 0,
        errors: errors
    };
}

/**
 * Inicializar event listeners comunes
 */
document.addEventListener('DOMContentLoaded', function() {
    // Cerrar alertas automáticamente
    document.querySelectorAll('.alert').forEach(alert => {
        new bootstrap.Alert(alert);
    });
    
    // Agregar tooltips de Bootstrap
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

/**
 * Habilitar/deshabilitar formularios
 * @param {string} formId - ID del formulario
 * @param {boolean} disabled - true para deshabilitar, false para habilitar
 */
function toggleFormDisabled(formId, disabled) {
    const form = document.getElementById(formId);
    if (form) {
        form.querySelectorAll('input, select, textarea, button').forEach(el => {
            el.disabled = disabled;
        });
    }
}

/**
 * Limpiar formulario
 * @param {string} formId - ID del formulario
 */
function clearForm(formId) {
    const form = document.getElementById(formId);
    if (form) {
        form.reset();
        form.querySelectorAll('.is-invalid').forEach(el => {
            el.classList.remove('is-invalid');
        });
    }
}

/**
 * Mostrar formulario de edición desde datos JSON
 * @param {object} data - Datos a llenar en el formulario
 * @param {string} formId - ID del formulario
 */
function populateForm(data, formId) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    Object.keys(data).forEach(key => {
        const field = form.querySelector(`[name="${key}"]`);
        if (field) {
            if (field.type === 'checkbox') {
                field.checked = data[key];
            } else if (field.type === 'radio') {
                const radio = form.querySelector(`[name="${key}"][value="${data[key]}"]`);
                if (radio) radio.checked = true;
            } else {
                field.value = data[key];
            }
        }
    });
}

/**
 * Obtener datos del formulario como objeto
 * @param {string} formId - ID del formulario
 * @returns {object} Objeto con los datos del formulario
 */
function getFormData(formId) {
    const form = document.getElementById(formId);
    if (!form) return {};
    
    const formData = new FormData(form);
    const data = {};
    
    formData.forEach((value, key) => {
        if (data[key]) {
            // Si la clave ya existe, convertir a array
            if (!Array.isArray(data[key])) {
                data[key] = [data[key]];
            }
            data[key].push(value);
        } else {
            data[key] = value;
        }
    });
    
    return data;
}

/**
 * Agregar validación visual a campos de formulario
 */
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.needs-validation').forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
});

/**
 * Funciones para el mapa
 */
function initializeMap(mapId, initialZoom = 10, initialCenter = [13.69, -89.22]) {
    const map = L.map(mapId).setView(initialCenter, initialZoom);
    
    // Agregar tiles de OpenStreetMap
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19,
        minZoom: 2
    }).addTo(map);
    
    return map;
}

/**
 * Agregar marcador de subestación al mapa
 */
function addSubstationMarker(map, substation, consumptionData = null) {
    const percentage = consumptionData ? consumptionData.porcentaje_uso : 0;
    const color = getColorByConsumption(percentage);
    
    const marker = L.circleMarker([substation.latitud, substation.longitud], {
        radius: 12,
        fillColor: color,
        color: '#000',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.8
    }).addTo(map);
    
    const popupContent = `
        <div>
            <strong>${substation.nombre}</strong><br>
            <small>ID: ${substation.id}</small><br>
            Capacidad: ${substation.capacidad_kw} kW<br>
            ${consumptionData ? `Consumo: <strong style="color: ${color};">${consumptionData.consumo_kw} kW (${percentage}%)</strong>` : 'Sin datos'}
        </div>
    `;
    
    marker.bindPopup(popupContent);
    return marker;
}

/**
 * Crear gráfico de líneas
 */
function createLineChart(canvasId, label, data, color = '#667eea') {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    // Destruir gráfico anterior si existe
    if (window.charts && window.charts[canvasId]) {
        window.charts[canvasId].destroy();
    }
    
    if (!window.charts) {
        window.charts = {};
    }
    
    window.charts[canvasId] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [{
                label: label,
                data: data.values,
                borderColor: color,
                backgroundColor: color + '15',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointBackgroundColor: color,
                pointBorderColor: '#fff',
                pointBorderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
    
    return window.charts[canvasId];
}

/**
 * Crear gráfico de barras
 */
function createBarChart(canvasId, label, data, color = '#667eea') {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    // Destruir gráfico anterior si existe
    if (window.charts && window.charts[canvasId]) {
        window.charts[canvasId].destroy();
    }
    
    if (!window.charts) {
        window.charts = {};
    }
    
    window.charts[canvasId] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.labels,
            datasets: [{
                label: label,
                data: data.values,
                backgroundColor: color,
                borderColor: color,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
    
    return window.charts[canvasId];
}

/**
 * Crear gráfico de torta/doughnut
 */
function createDoughnutChart(canvasId, label, data, colors = null) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    // Destruir gráfico anterior si existe
    if (window.charts && window.charts[canvasId]) {
        window.charts[canvasId].destroy();
    }
    
    if (!window.charts) {
        window.charts = {};
    }
    
    const defaultColors = [
        '#667eea',
        '#764ba2',
        '#f093fb',
        '#4facfe',
        '#00f2fe'
    ];
    
    window.charts[canvasId] = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.labels,
            datasets: [{
                data: data.values,
                backgroundColor: colors || defaultColors,
                borderColor: '#fff',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                }
            }
        }
    });
    
    return window.charts[canvasId];
}

console.log('EnergyGrid Main JavaScript loaded successfully!');

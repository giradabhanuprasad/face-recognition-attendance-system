// Utility Functions
const utils = {
    formatTime: (date) => new Date(date).toISOString().substr(11, 8), // HH:MM:SS
    showAlert: (message, type = 'info') => {
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        document.querySelector('.container').insertBefore(alert, document.querySelector('.container').firstChild);
        setTimeout(() => alert.remove(), 5000);
    },
    showLoading: () => {
        const spinner = document.createElement('div');
        spinner.className = 'spinner';
        spinner.id = 'loadingSpinner';
        spinner.style.position = 'fixed';
        spinner.style.top = '50%';
        spinner.style.left = '50%';
        spinner.style.transform = 'translate(-50%, -50%)';
        document.body.appendChild(spinner);
    },
    hideLoading: () => {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) spinner.remove();
    }
};

// Webcam Handling
const webcam = {
    stream: null,
    video: null,
    
    async init(videoElement) {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({ video: true });
            videoElement.srcObject = this.stream;
            this.video = videoElement;
            return true;
        } catch (err) {
            console.error('Error accessing webcam:', err);
            utils.showAlert('Error accessing webcam. Please grant camera permissions.', 'danger');
            return false;
        }
    },
    
    stop() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
    },
    
    capture() {
        if (!this.video) return null;
        const canvas = document.createElement('canvas');
        canvas.width = this.video.videoWidth;
        canvas.height = this.video.videoHeight;
        canvas.getContext('2d').drawImage(this.video, 0, 0);
        return canvas.toDataURL('image/jpeg');
    }
};

// API Handling
const api = {
    async request(url, options = {}) {
        try {
            const response = await fetch(url, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                credentials: 'same-origin'
            });
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.message || 'An error occurred');
            }
            return data;
        } catch (err) {
            utils.showAlert(err.message, 'danger');
            throw err;
        }
    },
    
    async markAttendance(imageData) {
        return this.request('/api/attendance/mark', {
            method: 'POST',
            body: JSON.stringify({ image: imageData })
        });
    },
    
    async markAttendanceOut() {
        return this.request('/api/attendance/out', {
            method: 'POST'
        });
    }
};

// Attendance Handling
const attendance = {
    setupWebcam: async (videoElement, captureBtn, clockOutBtn, currentStatus) => {
        const success = await webcam.init(videoElement);
        if (success) {
            attendance.checkStatus(captureBtn, clockOutBtn, currentStatus);
        }
    },
    
    markAttendance: async (captureBtn, clockOutBtn, statusElement, lastMarked, currentStatus, hoursWorked) => {
        captureBtn.disabled = true;
        utils.showLoading();
        const imageData = webcam.capture();
        if (!imageData) {
            utils.hideLoading();
            utils.showAlert('No video feed to capture.', 'danger');
            captureBtn.disabled = false;
            return;
        }
        
        try {
            const result = await api.markAttendance(imageData);
            utils.hideLoading();
            if (result.success) {
                statusElement.textContent = result.message;
                statusElement.className = 'attendance-status success';
                statusElement.style.display = 'block';
                setTimeout(() => statusElement.style.display = 'none', 5000);
                
                lastMarked.textContent = utils.formatTime(new Date());
                currentStatus.textContent = result.status;
                hoursWorked.textContent = '0.00';
                attendance.checkStatus(captureBtn, clockOutBtn, currentStatus);
            }
        } catch (err) {
            utils.hideLoading();
            statusElement.textContent = err.message;
            statusElement.className = 'attendance-status error';
            statusElement.style.display = 'block';
            setTimeout(() => statusElement.style.display = 'none', 5000);
            captureBtn.disabled = false;
        }
    },
    
    clockOut: async (captureBtn, clockOutBtn, statusElement, hoursWorked, currentStatus) => {
        clockOutBtn.disabled = true;
        utils.showLoading();
        try {
            const result = await api.markAttendanceOut();
            utils.hideLoading();
            if (result.success) {
                statusElement.textContent = result.message;
                statusElement.className = 'attendance-status success';
                statusElement.style.display = 'block';
                setTimeout(() => statusElement.style.display = 'none', 5000);
                
                hoursWorked.textContent = result.hours_worked.toFixed(2);
                attendance.checkStatus(captureBtn, clockOutBtn, currentStatus);
            }
        } catch (err) {
            utils.hideLoading();
            statusElement.textContent = err.message;
            statusElement.className = 'attendance-status error';
            statusElement.style.display = 'block';
            setTimeout(() => statusElement.style.display = 'none', 5000);
            clockOutBtn.disabled = false;
        }
    },
    
    checkStatus: (captureBtn, clockOutBtn, currentStatus) => {
        const status = currentStatus.textContent;
        const hours = parseFloat(document.getElementById('hoursWorked').textContent);
        if (status !== 'Not marked' && status !== 'N/A') {
            captureBtn.disabled = true;
            clockOutBtn.disabled = hours > 0;
        } else {
            captureBtn.disabled = false;
            clockOutBtn.disabled = true;
        }
    }
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('video');
    const captureBtn = document.getElementById('captureBtn');
    const clockOutBtn = document.getElementById('clockOutBtn');
    const attendanceStatus = document.getElementById('attendanceStatus');
    const lastMarked = document.getElementById('lastMarked');
    const currentStatus = document.getElementById('currentStatus');
    const hoursWorked = document.getElementById('hoursWorked');
    
    if (video && captureBtn && clockOutBtn && attendanceStatus) {
        attendance.setupWebcam(video, captureBtn, clockOutBtn, currentStatus);
        captureBtn.addEventListener('click', () => 
            attendance.markAttendance(captureBtn, clockOutBtn, attendanceStatus, lastMarked, currentStatus, hoursWorked)
        );
        clockOutBtn.addEventListener('click', () => 
            attendance.clockOut(captureBtn, clockOutBtn, attendanceStatus, hoursWorked, currentStatus)
        );
    }
});
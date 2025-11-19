// App State
let appState = {
    exercises: [],
    currentWorkout: [],
    workoutHistory: [],
    stats: {
        totalWorkouts: 0,
        currentStreak: 0,
        totalExercises: 0
    },
    settings: {
        restTimer: 90,
        theme: 'light'
    },
    filteredExercises: [],
    currentFilter: 'all'
};

// PWA Install
let deferredPrompt;

window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    const installBtn = document.getElementById('installBtn');
    if (installBtn) {
        installBtn.style.display = 'block';
    }
});

document.getElementById('installBtn')?.addEventListener('click', async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    const { outcome } = await deferredPrompt.userChoice;
    console.log(`User response: ${outcome}`);
    deferredPrompt = null;
    document.getElementById('installBtn').style.display = 'none';
});

// Initialize App
document.addEventListener('DOMContentLoaded', () => {
    loadFromLocalStorage();
    loadExercises();
    updateStats();
    registerServiceWorker();
});

// Service Worker Registration
async function registerServiceWorker() {
    if ('serviceWorker' in navigator) {
        try {
            const registration = await navigator.serviceWorker.register('/service-worker.js');
            console.log('Service Worker registered:', registration);
        } catch (error) {
            console.log('Service Worker registration failed:', error);
        }
    }
}

// Load Exercises from CSV
async function loadExercises() {
    try {
        const response = await fetch('/muscle_exercises.csv');
        const csvText = await response.text();
        const exercises = parseCSV(csvText);
        appState.exercises = exercises;
        appState.filteredExercises = exercises;

        // Update exercise count
        document.getElementById('exercisesAvailable').textContent = exercises.length;

        // Load directory
        renderDirectory();
    } catch (error) {
        console.error('Error loading exercises:', error);
        // Use sample data if CSV fails to load
        appState.exercises = getSampleExercises();
        appState.filteredExercises = appState.exercises;
        renderDirectory();
    }
}

// Parse CSV
function parseCSV(csv) {
    const lines = csv.split('\n');
    const headers = lines[0].split(',').map(h => h.trim().replace(/"/g, ''));
    const exercises = [];

    for (let i = 1; i < lines.length; i++) {
        if (!lines[i].trim()) continue;

        const values = parseCSVLine(lines[i]);
        if (values.length >= 2) {
            const exercise = {
                name: values[1] || 'Unknown Exercise',
                muscle: values[0] || 'general',
                difficulty: values[3] || 'beginner',
                force: values[4] || '',
                video: values[2] || ''
            };
            exercises.push(exercise);
        }
    }

    return exercises;
}

// Parse CSV Line (handles quoted fields)
function parseCSVLine(line) {
    const values = [];
    let current = '';
    let inQuotes = false;

    for (let i = 0; i < line.length; i++) {
        const char = line[i];

        if (char === '"') {
            inQuotes = !inQuotes;
        } else if (char === ',' && !inQuotes) {
            values.push(current.trim());
            current = '';
        } else {
            current += char;
        }
    }

    values.push(current.trim());
    return values.map(v => v.replace(/"/g, ''));
}

// Sample Exercises (fallback)
function getSampleExercises() {
    return [
        { name: 'Barbell Bench Press', muscle: 'chest', difficulty: 'intermediate', video: '' },
        { name: 'Pull-ups', muscle: 'back', difficulty: 'intermediate', video: '' },
        { name: 'Squats', muscle: 'legs', difficulty: 'beginner', video: '' },
        { name: 'Barbell Curl', muscle: 'biceps', difficulty: 'beginner', video: '' },
        { name: 'Tricep Dips', muscle: 'triceps', difficulty: 'intermediate', video: '' },
        { name: 'Shoulder Press', muscle: 'shoulders', difficulty: 'intermediate', video: '' },
        { name: 'Deadlift', muscle: 'back', difficulty: 'advanced', video: '' },
        { name: 'Dumbbell Row', muscle: 'back', difficulty: 'beginner', video: '' }
    ];
}

// Screen Navigation
function showScreen(screenId) {
    // Hide all screens
    const screens = document.querySelectorAll('.screen');
    screens.forEach(screen => screen.classList.add('hidden'));

    // Show selected screen
    const targetScreen = document.getElementById(screenId);
    if (targetScreen) {
        targetScreen.classList.remove('hidden');
    }

    // Update nav active state
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => item.classList.remove('active'));

    const navMap = {
        'homeScreen': 0,
        'workoutScreen': 1,
        'buildScreen': 2,
        'directoryScreen': 3,
        'statsScreen': 4,
        'settingsScreen': 5
    };

    const activeIndex = navMap[screenId];
    if (activeIndex !== undefined && navItems[activeIndex]) {
        navItems[activeIndex].classList.add('active');
    }

    // Load screen-specific data
    if (screenId === 'directoryScreen') {
        renderDirectory();
    } else if (screenId === 'statsScreen') {
        renderStats();
    } else if (screenId === 'homeScreen') {
        renderHome();
    } else if (screenId === 'workoutScreen') {
        renderWorkout();
    }
}

// Render Home Screen
function renderHome() {
    const recentList = document.getElementById('recentWorkoutsList');

    if (appState.workoutHistory.length === 0) {
        recentList.innerHTML = '<p class="empty-state">No workouts yet. Start your first workout!</p>';
        return;
    }

    const recentWorkouts = appState.workoutHistory.slice(-5).reverse();
    recentList.innerHTML = recentWorkouts.map(workout => `
        <div class="history-item">
            <div class="history-date">${new Date(workout.date).toLocaleDateString()}</div>
            <div class="history-exercises">${workout.exercises.length} exercises</div>
        </div>
    `).join('');
}

// Render Workout Screen
function renderWorkout() {
    const exerciseList = document.getElementById('exerciseList');

    if (appState.currentWorkout.length === 0) {
        exerciseList.innerHTML = '<p class="empty-state">Add exercises to your workout</p>';
        return;
    }

    exerciseList.innerHTML = appState.currentWorkout.map((exercise, index) => `
        <div class="exercise-card">
            <div class="exercise-info">
                <div class="exercise-name">${exercise.name}</div>
                <div class="exercise-muscle">${exercise.muscle}</div>
                <div class="exercise-sets">
                    <input type="number" class="set-input" placeholder="Sets" value="${exercise.sets || 3}"
                           onchange="updateExercise(${index}, 'sets', this.value)">
                    <span>×</span>
                    <input type="number" class="set-input" placeholder="Reps" value="${exercise.reps || 10}"
                           onchange="updateExercise(${index}, 'reps', this.value)">
                </div>
            </div>
            <button class="danger-btn" onclick="removeExercise(${index})">Remove</button>
        </div>
    `).join('');
}

// Update Exercise in Workout
function updateExercise(index, field, value) {
    if (appState.currentWorkout[index]) {
        appState.currentWorkout[index][field] = parseInt(value) || 0;
        saveToLocalStorage();
    }
}

// Remove Exercise from Workout
function removeExercise(index) {
    appState.currentWorkout.splice(index, 1);
    renderWorkout();
    saveToLocalStorage();
}

// Search Exercises
function searchExercises() {
    const searchTerm = document.getElementById('exerciseSearch').value.toLowerCase();
    filterExercises(searchTerm, appState.currentFilter);
}

// Filter by Muscle Group
function filterByMuscle(muscle) {
    appState.currentFilter = muscle;

    // Update chip active state
    const chips = document.querySelectorAll('.chip');
    chips.forEach(chip => {
        chip.classList.remove('active');
        if (chip.textContent.toLowerCase() === muscle) {
            chip.classList.add('active');
        }
    });

    const searchTerm = document.getElementById('exerciseSearch')?.value.toLowerCase() || '';
    filterExercises(searchTerm, muscle);
}

// Filter Exercises
function filterExercises(searchTerm, muscle) {
    let filtered = appState.exercises;

    // Filter by muscle
    if (muscle !== 'all') {
        filtered = filtered.filter(ex =>
            ex.muscle.toLowerCase().includes(muscle.toLowerCase())
        );
    }

    // Filter by search term
    if (searchTerm) {
        filtered = filtered.filter(ex =>
            ex.name.toLowerCase().includes(searchTerm) ||
            ex.muscle.toLowerCase().includes(searchTerm)
        );
    }

    appState.filteredExercises = filtered;
    renderDirectory();
}

// Search Directory
function searchDirectory() {
    const searchTerm = document.getElementById('directorySearch').value.toLowerCase();
    const filtered = appState.exercises.filter(ex =>
        ex.name.toLowerCase().includes(searchTerm) ||
        ex.muscle.toLowerCase().includes(searchTerm)
    );

    const directoryList = document.getElementById('fullDirectory');
    directoryList.innerHTML = filtered.slice(0, 50).map(exercise => `
        <div class="directory-item">
            <div class="directory-item-info">
                <h4>${exercise.name}</h4>
                <div class="directory-item-muscle">${exercise.muscle} • ${exercise.difficulty}</div>
            </div>
            <button class="add-btn" onclick='addExerciseToWorkout(${JSON.stringify(exercise)})'>Add</button>
        </div>
    `).join('');
}

// Render Directory
function renderDirectory() {
    const directoryList = document.getElementById('exerciseDirectory');
    if (!directoryList) return;

    const exercises = appState.filteredExercises.slice(0, 50); // Limit to 50 for performance

    if (exercises.length === 0) {
        directoryList.innerHTML = '<p class="empty-state">No exercises found</p>';
        return;
    }

    directoryList.innerHTML = exercises.map(exercise => `
        <div class="directory-item">
            <div class="directory-item-info">
                <h4>${exercise.name}</h4>
                <div class="directory-item-muscle">${exercise.muscle} • ${exercise.difficulty}</div>
            </div>
            <button class="add-btn" onclick='addExerciseToWorkout(${JSON.stringify(exercise).replace(/'/g, "&apos;")})'>Add</button>
        </div>
    `).join('');
}

// Add Exercise to Workout
function addExerciseToWorkout(exercise) {
    appState.currentWorkout.push({
        ...exercise,
        sets: 3,
        reps: 10
    });
    saveToLocalStorage();
    showScreen('workoutScreen');
}

// Complete Workout
function completeWorkout() {
    if (appState.currentWorkout.length === 0) {
        alert('Add exercises to your workout first!');
        return;
    }

    const workout = {
        date: new Date().toISOString(),
        exercises: [...appState.currentWorkout]
    };

    appState.workoutHistory.push(workout);
    appState.stats.totalWorkouts++;
    appState.currentWorkout = [];

    saveToLocalStorage();
    updateStats();
    renderWorkout();
    showScreen('homeScreen');

    alert('Workout completed! Great job! 💪');
}

// Cancel Workout
function cancelWorkout() {
    if (appState.currentWorkout.length > 0) {
        if (confirm('Are you sure you want to cancel this workout?')) {
            appState.currentWorkout = [];
            saveToLocalStorage();
            renderWorkout();
            showScreen('homeScreen');
        }
    } else {
        showScreen('homeScreen');
    }
}

// Render Stats
function renderStats() {
    document.getElementById('statsWorkouts').textContent = appState.stats.totalWorkouts;
    document.getElementById('statsStreak').textContent = `${appState.stats.currentStreak} days`;

    const totalExercises = appState.workoutHistory.reduce((sum, w) => sum + w.exercises.length, 0);
    document.getElementById('statsExercises').textContent = totalExercises;

    // This week count
    const weekAgo = new Date();
    weekAgo.setDate(weekAgo.getDate() - 7);
    const thisWeek = appState.workoutHistory.filter(w => new Date(w.date) > weekAgo).length;
    document.getElementById('statsWeek').textContent = thisWeek;

    // Render history
    const historyList = document.getElementById('workoutHistory');
    if (appState.workoutHistory.length === 0) {
        historyList.innerHTML = '<p class="empty-state">No workout history yet</p>';
        return;
    }

    historyList.innerHTML = appState.workoutHistory.slice().reverse().map(workout => `
        <div class="history-item">
            <div class="history-date">${new Date(workout.date).toLocaleDateString()} at ${new Date(workout.date).toLocaleTimeString()}</div>
            <div class="history-exercises">${workout.exercises.map(e => e.name).join(', ')}</div>
        </div>
    `).join('');
}

// Update Stats Display
function updateStats() {
    document.getElementById('totalWorkouts').textContent = appState.stats.totalWorkouts;
    document.getElementById('currentStreak').textContent = appState.stats.currentStreak;
}

// Export Data
function exportData() {
    const dataStr = JSON.stringify(appState, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `workout-data-${new Date().toISOString().split('T')[0]}.json`;
    link.click();
    URL.revokeObjectURL(url);
}

// Clear Data
function clearData() {
    if (confirm('Are you sure you want to clear all data? This cannot be undone.')) {
        if (confirm('Really? All your workout history will be lost!')) {
            appState = {
                exercises: appState.exercises, // Keep exercises
                currentWorkout: [],
                workoutHistory: [],
                stats: { totalWorkouts: 0, currentStreak: 0, totalExercises: 0 },
                settings: { restTimer: 90, theme: 'light' },
                filteredExercises: appState.exercises,
                currentFilter: 'all'
            };
            saveToLocalStorage();
            updateStats();
            alert('All data cleared!');
        }
    }
}

// Rest Timer
let timerInterval;
let timerSeconds = 90;

function startRestTimer() {
    timerSeconds = appState.settings.restTimer;
    document.getElementById('restTimerModal').classList.remove('hidden');
    updateTimerDisplay();

    timerInterval = setInterval(() => {
        timerSeconds--;
        updateTimerDisplay();

        if (timerSeconds <= 0) {
            clearInterval(timerInterval);
            skipRest();
            // Vibrate if available
            if (navigator.vibrate) {
                navigator.vibrate([200, 100, 200]);
            }
        }
    }, 1000);
}

function updateTimerDisplay() {
    const minutes = Math.floor(timerSeconds / 60);
    const seconds = timerSeconds % 60;
    document.getElementById('timerDisplay').textContent =
        `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

function pauseTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    } else {
        timerInterval = setInterval(() => {
            timerSeconds--;
            updateTimerDisplay();

            if (timerSeconds <= 0) {
                clearInterval(timerInterval);
                skipRest();
            }
        }, 1000);
    }
}

function skipRest() {
    clearInterval(timerInterval);
    document.getElementById('restTimerModal').classList.add('hidden');
}

// Local Storage
function saveToLocalStorage() {
    try {
        localStorage.setItem('workoutTrackerState', JSON.stringify({
            currentWorkout: appState.currentWorkout,
            workoutHistory: appState.workoutHistory,
            stats: appState.stats,
            settings: appState.settings
        }));
    } catch (error) {
        console.error('Error saving to localStorage:', error);
    }
}

function loadFromLocalStorage() {
    try {
        const saved = localStorage.getItem('workoutTrackerState');
        if (saved) {
            const data = JSON.parse(saved);
            appState.currentWorkout = data.currentWorkout || [];
            appState.workoutHistory = data.workoutHistory || [];
            appState.stats = data.stats || { totalWorkouts: 0, currentStreak: 0, totalExercises: 0 };
            appState.settings = data.settings || { restTimer: 90, theme: 'light' };
        }
    } catch (error) {
        console.error('Error loading from localStorage:', error);
    }
}

// Settings
document.getElementById('restTimer')?.addEventListener('change', (e) => {
    appState.settings.restTimer = parseInt(e.target.value) || 90;
    saveToLocalStorage();
});

document.getElementById('theme')?.addEventListener('change', (e) => {
    appState.settings.theme = e.target.value;
    saveToLocalStorage();
    // Could implement theme switching here
});

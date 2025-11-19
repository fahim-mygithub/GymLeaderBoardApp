# Mobile Testing Guide

## Quick Start

### 1. Start the Server

```bash
python3 server.py
```

The server will start on port 8000.

### 2. Access from Your Phone

#### For Cloud Environments (GitHub Codespaces, Gitpod, etc.)

1. **Check the Ports Tab**: Look for a "Ports" panel in your IDE
2. **Forward Port 8000**: Make sure port 8000 is exposed/forwarded
3. **Get Public URL**: Copy the public URL provided by your cloud environment
4. **Open on Phone**: Paste the URL in your phone's browser

#### For Local Development

1. **Get Your IP Address**:
   ```bash
   # On Linux/Mac
   hostname -I | awk '{print $1}'

   # On Windows
   ipconfig
   ```

2. **Access on Phone**:
   - Make sure phone and computer are on the same WiFi network
   - Open browser on phone
   - Navigate to `http://YOUR_IP_ADDRESS:8000`

### 3. Install as PWA (Optional)

Once opened on your phone:

1. **iOS (Safari)**:
   - Tap the Share button
   - Select "Add to Home Screen"
   - Tap "Add"

2. **Android (Chrome)**:
   - Tap the menu (⋮)
   - Select "Add to Home Screen" or "Install App"
   - Tap "Install"

## Features to Test

### Navigation
- ✅ Bottom navigation works
- ✅ All 6 screens are accessible
- ✅ Smooth transitions

### Workout Tracking
- ✅ Start a new workout
- ✅ Add exercises from directory
- ✅ Search and filter exercises
- ✅ Set reps and sets
- ✅ Complete workout
- ✅ View workout history

### Data Persistence
- ✅ Workouts save to localStorage
- ✅ Stats update correctly
- ✅ Data persists after closing app

### PWA Features
- ✅ Works offline (after first load)
- ✅ Installable on home screen
- ✅ Mobile-first design
- ✅ Responsive layout

### Exercise Directory
- ✅ Search through 5,342 exercises
- ✅ Filter by muscle group
- ✅ Add exercises to workout

## Troubleshooting

### Can't Connect from Phone

1. **Check firewall**: Make sure port 8000 is not blocked
2. **Check network**: Ensure both devices are on same network (local only)
3. **Check cloud setup**: For cloud environments, verify port forwarding

### PWA Not Installing

1. **Use HTTPS**: Some PWA features require HTTPS (cloud environments usually provide this)
2. **Check browser**: Use Chrome on Android or Safari on iOS
3. **Check manifest**: Make sure manifest.json is accessible

### Exercises Not Loading

1. **Check CSV**: Verify `muscle_exercises.csv` is in the app directory
2. **Check console**: Open browser DevTools to see errors
3. **Check cache**: Clear browser cache and reload

## Development Notes

### File Structure
```
app/
├── index.html          # Main app HTML
├── styles.css          # Styling (based on design docs)
├── app.js              # Application logic
├── manifest.json       # PWA manifest
├── service-worker.js   # Offline functionality
├── muscle_exercises.csv # Exercise database
└── icon.svg            # App icon
```

### Technology Stack
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **Data Storage**: LocalStorage
- **Offline**: Service Worker
- **Exercise Data**: 5,342 exercises from MuscleWiki

### Next Steps
- [ ] Add more workout templates
- [ ] Implement rest timer with notifications
- [ ] Add workout calendar view
- [ ] Social features (share workouts)
- [ ] Progressive enhancement with backend API

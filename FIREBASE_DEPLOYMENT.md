# Firebase Deployment Guide

## Prerequisites

1. **Firebase CLI** must be installed:
   ```bash
   npm install -g firebase-tools
   ```

2. **Firebase Project** - You should already have one set up

## Initial Setup (One-time)

### 1. Login to Firebase
```bash
firebase login
```

### 2. Set Your Project ID

Edit `.firebaserc` and replace `your-project-id` with your actual Firebase project ID:

```json
{
  "projects": {
    "default": "YOUR_ACTUAL_PROJECT_ID"
  }
}
```

Or use the Firebase CLI:
```bash
firebase use --add
```

## Deployment

### Deploy to Firebase Hosting

```bash
firebase deploy --only hosting
```

### View Your Live Site

After deployment, your app will be available at:
```
https://YOUR_PROJECT_ID.web.app
https://YOUR_PROJECT_ID.firebaseapp.com
```

## What Gets Deployed

The `app/` directory contains:
- ✅ `index.html` - Main app
- ✅ `styles.css` - Styling
- ✅ `app.js` - Application logic
- ✅ `manifest.json` - PWA manifest
- ✅ `service-worker.js` - Offline support
- ✅ `muscle_exercises.csv` - Exercise database (5,342 exercises)

## Firebase Configuration

### firebase.json
- **public**: `app` - Serves the app directory
- **rewrites**: All routes redirect to `index.html` (SPA behavior)
- **headers**: Optimized caching for assets

### Cache Strategy
- **Service Worker**: No cache (always fresh)
- **JS/CSS**: 1 year cache (with versioning)
- **Images**: 1 year cache
- **CSV data**: Cached by service worker

## Quick Commands

```bash
# Deploy to production
firebase deploy

# Deploy only hosting (faster)
firebase deploy --only hosting

# Preview locally before deploying
firebase serve

# View deployment history
firebase hosting:channel:list
```

## Troubleshooting

### "Project not found" error
- Check your `.firebaserc` has the correct project ID
- Run `firebase use --add` to select the project

### "Firebase command not found"
- Install Firebase CLI: `npm install -g firebase-tools`

### App not loading after deployment
- Check Firebase Console → Hosting for deployment status
- Verify `app/index.html` exists
- Check browser console for errors

### CSV data not loading
- Verify `muscle_exercises.csv` is in the `app/` directory
- Check file size (should be ~3MB)
- Check browser network tab for 404 errors

## Testing Before Deployment

Test locally with Firebase:
```bash
firebase serve
```

Or use the Python server:
```bash
python3 server.py
```

Both should work identically for local testing.

## Post-Deployment

After deploying:
1. ✅ Test on desktop browser
2. ✅ Test on mobile browser
3. ✅ Test PWA installation
4. ✅ Test offline mode (disconnect internet, refresh)
5. ✅ Test exercise search and workout tracking

## Updating the App

1. Make changes to files in `app/`
2. Test locally: `firebase serve` or `python3 server.py`
3. Deploy: `firebase deploy --only hosting`
4. Changes are live in ~1 minute

## Environment Info

- **Hosting Provider**: Firebase Hosting
- **App Type**: Progressive Web App (PWA)
- **Offline**: Yes (Service Worker)
- **Database**: Client-side (LocalStorage)
- **Exercise Data**: Static CSV (5,342 exercises)

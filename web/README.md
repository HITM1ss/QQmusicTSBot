# TSBot Music - Frontend

A modern Vue.js frontend for the TSBot music player with comprehensive music management features.

Music navigation uses one sliding selection rectangle. Each click immediately changes its destination, including during an unfinished transition; browser history and playlist detail routes keep the selection in sync. The 设置 entry opens the secondary settings menu without moving the primary selection: the capsule stays on the last music page (nothing is selected when `/settings` is the entry page), so 设置 is never left lit in the primary menu. Reduced-motion preferences disable the sliding transition. The navigation component also owns the account area at the bottom: hovering or focusing the avatar fades the login/logout actions in; touch devices keep them visible.

The interface uses a dark-first liquid glass theme ("Liquid Glass", inspired by the pure-CSS liquid glass in `greyd097/yzrt`) over a slow WebGL fluid shader, with a light sea-glass variant available from the top bar. Panels combine a translucent fill, a double-rim refraction ring (asymmetric inner shadows), and a blurred 45° edge highlight; a soft blueprint grid sits behind the workspace for the glass to refract, and the navigation uses a sliding capsule selection. A "?" button in the top bar opens an in-page explanation of the theme. The shader stays behind the workspace as a fixed, pointer-inert layer and does not follow the pointer. It falls back to CSS gradients when WebGL is unavailable, caps its rendering resolution and frame rate, pauses when the tab is hidden, and renders a single static frame when `prefers-reduced-motion` is enabled. Theme choice persists in `localStorage`, and a boot script applies the stored class before first paint to avoid a light flash. Administrators can tune the appearance under **Settings → Style**, grouped into glass material (blur, saturation, opacity, brightness, contrast, edge highlight, refraction rim, border, tint, shadow, radius), theme accent colours (light/dark), backdrop & grid (fluid background on/off and speed, grid size/strength, font scale), shader colours (dark/light base, primary fluid, glow/caustic, warm), shader motion (flow, texture scale, detail, caustics, glow, grain, vignette) and shader grading (hue, saturation, brightness, contrast), plus custom CSS. Changes preview immediately and are persisted server-side and exposed to every signed-in visitor via `/config/public`.

System settings include frontend/backend build versions, stable-release checks, and one-click updates for configured Linux/systemd Compose hosts. See [host updater setup](../docs/UPDATING.md). Vite injects `VITE_TSBOT_VERSION` and `VITE_TSBOT_REVISION` during builds and emits `version.json`; local development is labeled as a development build.

Clicking anywhere on the bottom player dock (outside its buttons, progress/volume controls and effects panel) opens the full-screen lyrics stage, the same destination as the album-artwork button; the artwork button remains the keyboard-focusable entry point. Browsers with the View Transitions API animate the change: the dock expands in every direction into the full-screen stage while the artwork, title, artist, transport buttons and progress bar morph into their lyrics-page counterparts that share the same `view-transition-name`s, and the lyrics back button plays the transition in reverse. A shared playback store (`src/playerStore.ts`) keeps the dock and the lyrics stage on the same track, progress and like state, so the lyrics page renders its real content during the transition instead of a placeholder. Browsers without View Transitions, and users who prefer reduced motion, navigate without the animation.

The settings page swaps the primary sidebar for its category menu. The primary navigation stays mounted and fades out to the left, while the settings panel slides in from the right over it. The secondary menu reuses the primary sidebar's glass panel backdrop, navigation spacing, row sizes and typography, sliding selection capsule, and an account-style footer row labelled only 返回. Its back row closes the secondary menu, reverses the slide transition to bring the primary menu back, and navigates to the first primary menu option (搜索), which becomes the selected item; 设置 itself never takes the primary selection. The settings content uses the full content area.

To preview that sidebar transition without a backend, run `npm --prefix web run preview:settings` (after `npm --prefix web ci`) and open `http://127.0.0.1:5173/preview.html`. The preview page includes a theme toggle, an auto-play button for repeatedly showing the enter/leave animation, and mock settings groups.

During image downloads, the panel places the version before the host-reported percentage. The status also reports completed images and active download, extraction, and verification layers. When no layer is downloading, the host omits the download percentage and reports the current phase, including waiting for Docker to exit after all images report completion. The existing three-second status refresh carries progress for both GHCR and NJU; cached or fast downloads may finish between refreshes. Later update stages display their status text.

Two vertically stacked radio buttons above the update actions select GHCR (default, with NJU fallback) or a direct NJU pull for this update. The selection is sent as `image_source: "ghcr" | "nju"`; it is locked while updating and restored from pending/running status after a reload.

GHCR has a ten-minute pull limit; both direct and fallback NJU pulls have forty minutes. The page polls active updates for up to sixty minutes, matching the host systemd service's overall deadline and leaving time for backup and recreation.

Music authorization automatically probes a Jay Chou track after QR login and offers a manual verification button. The verification result is returned only for that response and is never stored; after a reload the page shows only how long ago the last test was (`last_tested_at`). A preview URL is not accepted as a successful probe.

The login page offers administrator and guest access. Guests can search, browse playlists, keep local favorites, view playback/history, and enqueue songs without interrupting playback. Settings, QQ Music authorization, updates, queue editing, and global playback controls are restricted by both the UI and backend. Guest sessions use HttpOnly cookies, last seven days, and support logout or switching to administrator login. Browser writes include the session CSRF token; API tokens belong only in trusted external clients.

The log page displays new bot entries and TeamSpeak 3's UTC server logs in Beijing time (UTC+8), including subsecond precision from server logs. Older bot entries keep their original timestamps. Linux installation performs a one-time network clock synchronization on the host.

The **Clear logs** button sits before the line-count selector and sends `DELETE /admin/logs/bot` with the administrator session's CSRF token. It clears backend and Voice history, refreshes the view, and keeps new log writes working. The button is disabled for the read-only TeamSpeak source.

After an update check, the Version & updates panel displays the latest GitHub Release notes returned by `/admin/update/check` (`latest.notes`). The release body is rendered safely as headings, lists, inline code, and links without `v-html`; only http(s) links become anchors. Clicking one-click update opens an in-page confirmation dialog that repeats the target version, image source, and release notes before the request is submitted.

## Features

- 🎵 **Modern Music Player**: Full-featured player with playback controls, progress bar, and volume control
- 🎤 **Lyrics Display**: Real-time synchronized lyrics display
- 📱 **Responsive Design**: Mobile-first design that works on all devices
- 🎨 **Liquid Glass UI**: Dark-first translucent surfaces, fluid shader backdrop, and a light sea-glass variant built with TailwindCSS and Lucide icons
- 🔍 **Music Search**: Search and discover QQ Music songs
- 📋 **Playlist Management**: Drag-and-drop playlist organization
- ❤️ **Favorites**: Manage your liked songs
- 📚 **Music Library**: Browse your playlists and music collection
- 📈 **Play History**: Track your listening history
- ⚙️ **Settings**: Configure QQ Music authorization

## Technology Stack

- **Vue 3** - Progressive JavaScript framework
- **TypeScript** - Type-safe development
- **TailwindCSS** - Utility-first CSS framework
- **Lucide Icons** - Beautiful, customizable icons
- **Vue Router** - Client-side routing
- **Vite** - Fast build tool and dev server

## Installation

### Prerequisites

- Node.js 16+ and npm
- TSBot backend server running

### Setup

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Configure environment** (optional):
   The recommended default is same-origin `/api`, which works with the repository's Vite and Docker proxy setup:
   ```env
   VITE_API_BASE=/api
   ```
   If your backend is on a completely different origin and you do not use the built-in proxy, set it to an absolute URL instead.

3. **Development server**:
   ```bash
   npm run dev
   ```
   The app will be available at `http://localhost:5173` and proxies `/api` to the backend target derived from `TSBOT_HOST` / `TSBOT_PORT` (or `TSBOT_WEB_API_PROXY_TARGET`). If you access the dev server through a remote domain, also set `TSBOT_WEB_ALLOWED_HOSTS`.

4. **Build for production**:
   ```bash
   npm run build
   npm run preview -- --host 127.0.0.1 --port 8080
   ```

5. **Repository production helper**:
   ```bash
   ../run-web.sh
   ```

## Project Structure

```
web/
├── src/
│   ├── components/          # Reusable components
│   │   ├── MusicPlayer.vue  # Main music player component
│   │   ├── LyricsDisplay.vue # Lyrics display component
│   │   └── PlaylistView.vue # Enhanced playlist component
│   ├── views/              # Page components
│   │   ├── SearchView.vue  # Music search page
│   │   ├── QueueView.vue   # Playback queue
│   │   ├── PlaylistsView.vue # User playlists
│   │   ├── HistoryView.vue # Play history
│   │   └── CookieView.vue  # Settings page
│   ├── api.ts             # API client functions
│   ├── router.ts          # Vue Router configuration
│   ├── style.css          # Global styles and Tailwind
│   ├── App.vue            # Main app component
│   └── main.ts            # App entry point
├── public/                # Static assets
├── index.html            # HTML template
├── package.json          # Dependencies and scripts
├── tailwind.config.js    # Tailwind configuration
├── postcss.config.js     # PostCSS configuration
└── vite.config.ts        # Vite configuration
```

## Key Components

### MusicPlayer
The main music player component featuring:
- Play/pause, skip controls
- Progress bar with seeking
- Volume control
- Current track display with artwork
- Like/unlike functionality

### LyricsDisplay
Real-time lyrics display with:
- Auto-scrolling synchronized lyrics
- Highlighted current line
- Smooth animations
- Error handling for missing lyrics

### PlaylistView
Enhanced playlist management with:
- Drag-and-drop reordering
- Multi-select operations
- Search and filtering
- Batch operations

## API Integration

The frontend communicates with the TSBot backend through REST APIs:

- `GET /queue` - Get current playback queue
- `POST /queue/qqmusic` - Add a QQ Music song to the queue
- `GET /qqmusic/search/songs` - Search QQ Music
- `GET /voice/status` - Get player status
- `POST /voice/play` - Control playback
- `GET /lyrics/{queueItemId}` - Get lyrics for the queued media

## Configuration

### Music Authorization
To authorize protected music sources:

1. Go to the Settings page (`/settings?group=authorization`)
2. Scan the QR code or enter a QQ Music cookie
3. The credential is encrypted and stored server-side for playback or source-specific requests

### Customization

The app uses TailwindCSS for styling. You can customize:

- Colors in `tailwind.config.js`
- Component styles in `src/style.css`
- Layout and spacing throughout the components

## Development

### Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build

### Code Style

- TypeScript for type safety
- Vue 3 Composition API
- Consistent component structure
- Responsive design patterns
- Accessibility considerations

## Browser Support

- Chrome/Chromium 88+
- Firefox 78+
- Safari 14+
- Edge 88+

## Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Ensure backend server is running
   - Recommended default is `VITE_API_BASE=/api`
   - If you bypass same-origin proxying, point `VITE_API_BASE` or `TSBOT_WEB_API_PROXY_TARGET` at the correct backend
   - If you access Vite through a domain, whitelist it via `TSBOT_WEB_ALLOWED_HOSTS`

2. **Music Authorization Not Working**
   - Refresh the authorization status in Settings
   - Scan a new QR code or verify the cookie format and validity
   - Check the backend log for the upstream source response

3. **Styling Issues**
   - Run `npm run build` to ensure Tailwind is processed
   - Check browser console for CSS errors
   - Verify PostCSS configuration

## Contributing

1. Follow the existing code style
2. Add TypeScript types for new features
3. Test on multiple screen sizes
4. Ensure accessibility standards
5. Update documentation for new features

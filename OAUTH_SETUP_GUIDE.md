# Static Deployment & Access Notes

DraftPro Studio is deployed as a **100% static, zero-login web application** on GitHub Pages (`https://topjgapadsup804-pixel.github.io/ai-cad-studio/`).

- **No OAuth or external database required**: All 2D CAD drafting, 3D WebGL walkthroughs, and DXF/PDF exports run locally inside the user's browser.
- **Project storage**: Floor plans auto-save to browser `localStorage`, and users can export/import portable `.json` project backups at any time.
- **Deployment**: Pushing to the `main` branch automatically triggers a GitHub Pages rebuild.

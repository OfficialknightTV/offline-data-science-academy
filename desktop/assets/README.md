# MBANI Academy app icon

`mbani-academy.ico` and `mbani-academy.png` are packaging exports of the locked silver symbol in `frontend/assets/mbani-icon.svg`. The source paths, gradients, colours and proportions are unchanged. A neutral dark rounded square supplies contrast, with clear space around the mark. `icon-manifest.json` records provenance and output hashes.

The ICO includes 32-bit DIB frames at 16, 20, 24, 32, 40, 48, 64, 96, 128 and 256 pixels, including alpha transparency and AND masks. This supports Windows shell, title-bar and high-DPI sizes, plus NSIS installer/uninstaller resources. The PNG is a 1024-pixel preview/export.

The committed exports are used directly by `python scripts/build_windows_app.py`. Rendering is a development-only action; end users and normal Windows builds do not need Node or Sharp.

To recreate the exports, use Node and Sharp 0.35.5. For example, install Sharp in the ignored packaging tools folder with `npm install --prefix .desktop-build/icon-tools --no-save sharp@0.35.5`, set `NODE_PATH` to that folder's `node_modules`, then run `node scripts/build_windows_icon.cjs`. This checks the source against `BRAND_LOCK.json` before writing exports. Review the result and any changed renderer/output hashes before committing.

The launcher and learning-tools checker embed the ICO and use it for their window icons. NSIS embeds the same icon for setup and uninstall. Desktop/Start menu shortcuts and the Installed apps entry inherit their target executable's icon. The browser retains its existing locked SVG favicon.

Setup artwork is exported by scripts/build_setup_brand.cjs. The 2x sidebar/header BMPs and transparent helper wordmark preserve the original locked wordmark. NSIS uses AspectFitHeight to preserve proportions. setup-brand-manifest.json records source/export hashes; the assets share the Academy neutral dark, warm light and amber interface colours.

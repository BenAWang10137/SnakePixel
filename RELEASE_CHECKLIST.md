# Pixel Snake Release Checklist

## 1) Build executable

1. Open PowerShell in this folder.
2. Run:
   - Standard package (recommended): `./build_release.ps1 -Version 1.1.0`
   - Single EXE option: `./build_release.ps1 -OneFile -Version 1.1.0`
3. Test start:
   - Onedir: `dist/PixelSnake/PixelSnake.exe`
   - Onefile: `dist/PixelSnake.exe`

## 2) Build installer (recommended for non-technical users)

1. Install Inno Setup once.
2. Open `installer/PixelSnake.iss`.
3. Update `AppVersion` if needed.
4. Compile script.
5. Installer output will be in `installer/output/`.

## 3) Test on clean machine

1. Copy installer or zip to another Windows PC without Python.
2. Confirm game opens and music folder works.
3. Verify controls, help overlay (`H`), and level quick guide overlays.

## 4) Publish for players

1. Primary public page: itch.io or GitHub Releases.
2. China-friendly mirror: upload the same zip/installer to Tencent COS or Alibaba OSS (or Baidu Netdisk).
3. Share one short download page with all mirrors.

## 5) Each new release

1. Increase version in:
   - build command `-Version`
   - `installer/PixelSnake.iss` `AppVersion`
2. Rebuild.
3. Smoke-test again.
4. Publish changelog + files.
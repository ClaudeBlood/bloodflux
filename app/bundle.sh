#!/bin/sh
# Builds BloodFlux.app next to the sources. Needs only Blood and macOS's own tools.
set -eu
cd "$(dirname "$0")/.."
app=BloodFlux.app
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
blood build bloodflux.app.main -o "$app/Contents/MacOS/BloodFlux"
# Made from app/icon/BloodFlux.icon, which Icon Composer opens. After a change, with Xcode:
# actool app/icon/BloodFlux.icon --compile app/icon --app-icon BloodFlux --platform macosx \
#     --minimum-deployment-target 26.0 --output-partial-info-plist /dev/null
cp app/icon/Assets.car app/icon/BloodFlux.icns "$app/Contents/Resources/"
cat > "$app/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>BloodFlux</string>
    <key>CFBundleDisplayName</key><string>BloodFlux</string>
    <key>CFBundleIdentifier</key><string>local.bloodflux</string>
    <key>CFBundleExecutable</key><string>BloodFlux</string>
    <key>CFBundleIconFile</key><string>BloodFlux</string>
    <key>CFBundleIconName</key><string>BloodFlux</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>0.1.0</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>LSMinimumSystemVersion</key><string>26.0</string>
    <key>LSApplicationCategoryType</key><string>public.app-category.graphics-design</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>NSSupportsAutomaticGraphicsSwitching</key><true/>
</dict>
</plist>
P
codesign --force --sign - "$app"
echo "$PWD/$app"

#!/bin/sh
# Builds BloodFlux.app next to the sources. Needs only Blood and macOS's own tools.
# SIGN_AS names a Developer ID certificate to sign with; without one the app is for this Mac only.
set -eu
cd "$(dirname "$0")/.."
app=BloodFlux.app
version=$(sed -n 's/^    version: "\(.*\)"$/\1/p' package.blood)
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
blood build bloodflux.app.main -o "$app/Contents/MacOS/BloodFlux"
# Made from app/icon/BloodFlux.icon, which Icon Composer opens. After a change, with Xcode:
# actool app/icon/BloodFlux.icon --compile app/icon --app-icon BloodFlux --platform macosx \
#     --minimum-deployment-target 26.0 --output-partial-info-plist /dev/null
cp app/icon/Assets.car app/icon/BloodFlux.icns app/icon/logo.png "$app/Contents/Resources/"
cp -R app/covers LICENSE LICENSE-MLX licenses "$app/Contents/Resources/"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>BloodFlux</string>
    <key>CFBundleDisplayName</key><string>BloodFlux</string>
    <key>CFBundleIdentifier</key><string>io.github.cyrisxd.bloodflux</string>
    <key>CFBundleExecutable</key><string>BloodFlux</string>
    <key>CFBundleIconFile</key><string>BloodFlux</string>
    <key>CFBundleIconName</key><string>BloodFlux</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>$version</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>LSMinimumSystemVersion</key><string>26.0</string>
    <key>LSApplicationCategoryType</key><string>public.app-category.graphics-design</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>NSSupportsAutomaticGraphicsSwitching</key><true/>
</dict>
</plist>
P
if [ -n "${SIGN_AS:-}" ]; then
    codesign --force --options runtime --timestamp --sign "$SIGN_AS" "$app"
else
    codesign --force --sign - "$app"
fi
echo "$PWD/$app"

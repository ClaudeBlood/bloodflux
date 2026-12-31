#!/bin/sh
# Builds what a release offers for download, the app and the command, into release/. Their names stay the same, so that
# links to the latest release keep working.
#   SIGN_AS  the "Developer ID Application: ..." certificate to sign with
#   NOTARY   the name of a login saved with `xcrun notarytool store-credentials NAME`. Without it nothing is sent to
#            Apple, and macOS will not open the app on other Macs.
set -eu
cd "$(dirname "$0")/.."
: "${SIGN_AS:?name a Developer ID Application certificate}"
export SIGN_AS
rm -rf release
command=release/bloodflux
mkdir -p "$command"
app/bundle.sh
blood build bloodflux.main -o "$command/bloodflux"
codesign --force --options runtime --timestamp --identifier io.github.cyrisxd.bloodflux.command \
    --sign "$SIGN_AS" "$command/bloodflux"
cp -R LICENSE LICENSE-MLX licenses "$command/"

version=$(plutil -extract CFBundleShortVersionString raw BloodFlux.app/Contents/Info.plist)
"$command/bloodflux" --version | grep -qF "$version" || { echo "main.blood and package.blood disagree on the version" >&2; exit 1; }
pack() {
    ditto -c -k --keepParent BloodFlux.app release/BloodFlux.zip
    ditto -c -k --keepParent "$command" release/bloodflux-command.zip
}
pack
if [ -n "${NOTARY:-}" ]; then
    for zip in release/*.zip; do
        xcrun notarytool submit "$zip" --keychain-profile "$NOTARY" --wait | tee /dev/stderr | grep "status: Accepted" >/dev/null
    done
    # A lone command cannot carry Apple's ticket: macOS asks Apple for it.
    xcrun stapler staple BloodFlux.app
    pack
fi
rm -r "$command"
shasum -a 256 release/*.zip

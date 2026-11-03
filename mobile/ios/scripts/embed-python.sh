#!/bin/bash
# Xcode build phase: vendor-provided, slice-aware stdlib/.fwork framework packaging.
set -euo pipefail

if [[ "${PLATFORM_NAME:-}" != "iphoneos" && "${PLATFORM_NAME:-}" != "iphonesimulator" ]]; then
  echo "MBANI Academy supports only iOS device and simulator build targets." >&2
  exit 1
fi

FRAMEWORK="Generated/Vendor/Python.xcframework"
read -r -a ACADEMY_ARCHITECTURES <<< "${ARCHS:-}"
if [[ ${#ACADEMY_ARCHITECTURES[@]} -ne 1 ]]; then
  echo 'Build one Python slice at a time. For a simulator build, pass ARCHS="$(uname -m)" to xcodebuild.' >&2
  exit 1
fi
if [[ ! -f "$PROJECT_DIR/$FRAMEWORK/build/utils.sh" ]]; then
  echo "Run python3 scripts/prepare.py --download-runtime, then xcodegen generate." >&2
  exit 1
fi

# Loaded Python extension frameworks require signatures even for a build that
# has no Apple provisioning. Device builds use Xcode's identity unless the
# caller explicitly requests a device IPA for later signing.
if [[ "${PLATFORM_NAME}" == "iphonesimulator" && -z "${EXPANDED_CODE_SIGN_IDENTITY:-}" ]]; then
  export EXPANDED_CODE_SIGN_IDENTITY="-"
  export EXPANDED_CODE_SIGN_IDENTITY_NAME="Ad-hoc simulator"
elif [[ "${PLATFORM_NAME}" == "iphoneos" && "${ACADEMY_UNSIGNED_DEVICE_BUILD:-}" == "YES" && "${CODE_SIGNING_ALLOWED:-}" == "NO" && -z "${EXPANDED_CODE_SIGN_IDENTITY:-}" ]]; then
  export EXPANDED_CODE_SIGN_IDENTITY="-"
  export EXPANDED_CODE_SIGN_IDENTITY_NAME="Ad-hoc device frameworks; Apple signing required"
  echo "Preparing an unsigned device IPA. Apple signing and provisioning are still required for installation."
elif [[ -z "${EXPANDED_CODE_SIGN_IDENTITY:-}" ]]; then
  echo "Choose an Apple development/distribution signing team for the device build." >&2
  exit 1
fi

# The pinned BeeWare3.13-b18 archive calls this file utils.sh (not build_utils.sh).
# It copies common + selected-architecture standard library, converts every .so
# to a signed Frameworks/*.framework, and writes matching .fwork/.origin markers.
# Its .fwork redirection is unquoted upstream; repair exactly that line in an
# Xcode temporary copy so spaces in a checkout or DerivedData path work too.
# The checked-in pin verifies the vendor helper's bytes before applying the fix.
HELPER_COPY="$TEMP_DIR/mbani-python-utils.sh"
python3 "$PROJECT_DIR/scripts/vendor_helper.py" \
  "$PROJECT_DIR/$FRAMEWORK/build/utils.sh" "$HELPER_COPY"
source "$HELPER_COPY"
install_python "$FRAMEWORK" app

if find "$CODESIGNING_FOLDER_PATH/python" "$CODESIGNING_FOLDER_PATH/app" -name '*.so' -print -quit | grep -q .; then
  echo "A Python extension escaped framework conversion." >&2
  exit 1
fi

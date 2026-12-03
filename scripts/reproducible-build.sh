#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VERIFY=false
OUTPUT_DIR="$ROOT_DIR/dist/reproducible"
GRADLE_ARGS=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --verify)
            VERIFY=true
            ;;
        --output-dir)
            if [ "$#" -lt 2 ]; then
                echo "--output-dir requires a directory" >&2
                exit 2
            fi
            OUTPUT_DIR="$2"
            shift
            ;;
        --)
            shift
            GRADLE_ARGS+=("$@")
            break
            ;;
        -h|--help)
            echo "Usage: $0 [--verify] [--output-dir DIR] [-- extra Gradle arguments]"
            exit 0
            ;;
        *)
            GRADLE_ARGS+=("$1")
            ;;
    esac
    shift
done

export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }-XX:ActiveProcessorCount=1"

SOURCE_DATE_EPOCH="$(git show -s --format=%ct HEAD)"
export SOURCE_DATE_EPOCH
export TZ=UTC
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

build_once() {
    local destination="$1"
    local identity_hash_mode="${2:-5}"
    local target=arm
    local argument
    for argument in "${GRADLE_ARGS[@]}"; do
        if [[ "$argument" == -PreleaseAbi=* ]]; then
            target="${argument#*=}"
        fi
    done

    echo "Building with HotSpot identity-hash strategy $identity_hash_mode"
    JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS -XX:+UnlockExperimentalVMOptions -XX:hashCode=$identity_hash_mode" \
    ./gradlew \
        --init-script "$ROOT_DIR/gradle/reproducible-r8.init.gradle.kts" \
        --no-daemon \
        --max-workers=1 \
        --no-build-cache \
        --no-configuration-cache \
        clean assembleRelease \
        --stacktrace \
        -DskipFormatKtlint \
        "${GRADLE_ARGS[@]}"

    local metadata=app/build/outputs/apk/release/output-metadata.json
    local version
    version="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["elements"][0]["versionName"])' "$metadata")"
    python3 scripts/prepare-apk-assets.py "$metadata" "$destination" "sawn_v$version" "$target"
    (cd "$destination" && sha256sum ./*.apk > SHA256SUMS)
}

mkdir -p "$OUTPUT_DIR"
rm -f "$OUTPUT_DIR"/sawn_v*.apk "$OUTPUT_DIR/SHA256SUMS"

if [ "$VERIFY" = true ]; then
    build_once "$TMP_DIR/first"
    # Sequential identity hashes exercise a different IdentityHashMap iteration order
    # without the severe collision cost of HotSpot's constant-hash strategy (2).
    build_once "$TMP_DIR/second" 3

    if ! diff -u "$TMP_DIR/first/SHA256SUMS" "$TMP_DIR/second/SHA256SUMS"; then
        cp -r "$TMP_DIR/first" "$TMP_DIR/second" "$OUTPUT_DIR/"
        echo "Non-reproducible release APKs (see first/ and second/)" >&2
        exit 1
    fi

    cp "$TMP_DIR/second/"* "$OUTPUT_DIR/"
    echo "All release APKs match with identity-hash strategies 5 and 3"
else
    build_once "$OUTPUT_DIR"
fi
cat "$OUTPUT_DIR/SHA256SUMS"

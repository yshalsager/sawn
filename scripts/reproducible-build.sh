#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VERIFY=false
OUTPUT_DIR="$ROOT_DIR/dist/reproducible"
GRADLE_ARGS=()
NATIVE_MP3_ABIS=()
NATIVE_MP3_TARGET=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --verify)
            VERIFY=true
            ;;
        --native-mp3-candidate)
            if [ "$#" -lt 2 ]; then
                echo "--native-mp3-candidate requires arm or x86_64" >&2
                exit 2
            fi
            case "$2" in
                arm) NATIVE_MP3_ABIS=(arm64-v8a armeabi-v7a) ;;
                x86_64) NATIVE_MP3_ABIS=(x86_64) ;;
                *) echo "Unsupported native candidate target: $2" >&2; exit 2 ;;
            esac
            NATIVE_MP3_TARGET="$2"
            shift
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
            echo "Usage: $0 [--verify] [--native-mp3-candidate arm|x86_64] [--output-dir DIR] [-- extra Gradle arguments]"
            exit 0
            ;;
        *)
            GRADLE_ARGS+=("$1")
            ;;
    esac
    shift
done

if [ -n "$NATIVE_MP3_TARGET" ]; then
    GRADLE_ARGS+=("-PreleaseAbi=$NATIVE_MP3_TARGET" "-PnativeMp3Candidate=true")
fi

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

    local gradle_tasks=(clean assembleRelease)
    if [ -n "$NATIVE_MP3_TARGET" ]; then
        # clean removes app/build/generated. Generate fresh JNI inputs independently
        # for each APK, after clean and before Gradle consumes the source sets.
        ./gradlew --no-daemon --max-workers=1 --no-build-cache \
            --no-configuration-cache clean -DskipFormatKtlint "${GRADLE_ARGS[@]}"
        local abi
        for abi in "${NATIVE_MP3_ABIS[@]}"; do
            bash scripts/build-native-mp3-probe.sh "$abi" candidate
        done
        gradle_tasks=(assembleRelease)
    fi

    echo "Building with HotSpot identity-hash strategy $identity_hash_mode"
    JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS -XX:+UnlockExperimentalVMOptions -XX:hashCode=$identity_hash_mode" \
    ./gradlew \
        --init-script "$ROOT_DIR/gradle/reproducible-r8.init.gradle.kts" \
        --no-daemon \
        --max-workers=1 \
        --no-build-cache \
        --no-configuration-cache \
        "${gradle_tasks[@]}" \
        --stacktrace \
        -DskipFormatKtlint \
        "${GRADLE_ARGS[@]}"

    local metadata=app/build/outputs/apk/release/output-metadata.json
    local version
    version="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["elements"][0]["versionName"])' "$metadata")"
    python3 scripts/prepare-apk-assets.py "$metadata" "$destination" "sawn_v$version" "$target"
    if [ -n "$NATIVE_MP3_TARGET" ]; then
        local apk entries expected_abi
        for apk in "$destination"/*.apk; do
            entries="$(unzip -Z1 "$apk")"
            for expected_abi in "${NATIVE_MP3_ABIS[@]}"; do
                grep -q "^lib/$expected_abi/" <<< "$entries" || continue
                grep -Fx "lib/$expected_abi/libwizestream_mp3.so" <<< "$entries"
                unzip -p "$apk" "lib/$expected_abi/libwizestream_mp3.so" \
                    | sha256sum | awk -v abi="$expected_abi" -v apk="$(basename "$apk")" '{print apk, abi, $1}' \
                    >> "$destination.native-sha256"
            done
            grep -Fx 'assets/native-mp3/LAME-COPYING.txt' <<< "$entries"
            grep -Fx 'assets/native-mp3/source.txt' <<< "$entries"
            if grep -q 'libwizestream_mp3_probe.so' <<< "$entries"; then
                echo "Unexpected test-only MP3 probe in release" >&2
                exit 1
            fi
        done
    fi
    (cd "$destination" && sha256sum ./*.apk > SHA256SUMS)
}

mkdir -p "$OUTPUT_DIR"
rm -f "$OUTPUT_DIR"/sawn_v*.apk "$OUTPUT_DIR/SHA256SUMS"

if [ "$VERIFY" = true ]; then
    build_once "$TMP_DIR/first"
    # Sequential identity hashes exercise a different IdentityHashMap iteration order
    # without the severe collision cost of HotSpot's constant-hash strategy (2).
    build_once "$TMP_DIR/second" 3

    if [ -n "$NATIVE_MP3_TARGET" ]; then
        cp "$TMP_DIR/first.native-sha256" "$OUTPUT_DIR/first-native-sha256.txt"
        cp "$TMP_DIR/second.native-sha256" "$OUTPUT_DIR/second-native-sha256.txt"
        diff -u "$OUTPUT_DIR/first-native-sha256.txt" "$OUTPUT_DIR/second-native-sha256.txt"
    fi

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

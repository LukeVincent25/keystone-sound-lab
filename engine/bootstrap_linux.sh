#!/usr/bin/env bash
# Reproducible Linux bootstrap for the Keystone real-engine renderer.
# Installs Surge XT + factory/3rd-party patches, Odin2, Dragonfly, LSP,
# FluidSynth + FluidR3, Csound, SoX, Rubber Band, and surgepy.
set -euo pipefail

PREFIX_VST3="${KEYSTONE_VST3_PATH:-/usr/lib/vst3}"
SURGE_DEB_URL="${KEYSTONE_SURGE_DEB_URL:-https://github.com/surge-synthesizer/surge/releases/download/v1.4.0/surge-xt-linux-x64-1.4.0.deb}"
ODIN_DEB_URL="${KEYSTONE_ODIN_DEB_URL:-https://github.com/TheWaveWarden/odin2/releases/download/v2.4.2/Odin2-synth_2.4-2.deb}"
WORKDIR="${KEYSTONE_BOOTSTRAP_DIR:-/tmp/keystone-engine-bootstrap}"

mkdir -p "$WORKDIR"
export DEBIAN_FRONTEND=noninteractive

sudo apt-get update
sudo apt-get install -y \
  ffmpeg fluidsynth fluid-soundfont-gm csound sox rubberband-cli \
  dragonfly-reverb-vst3 \
  cmake g++ python3-dev python3-pip \
  libx11-dev libxrandr-dev libxinerama-dev libxcursor-dev \
  libasound2-dev libfreetype-dev libfontconfig1-dev libglib2.0-dev

# LSP VST3 on Ubuntu 24.04 needs the matching backports runtime.
if ! sudo apt-get install -y lsp-plugins-vst3; then
  sudo apt-get install -y -t noble-backports lsp-plugins-vst3
fi

curl -fL --retry 4 --retry-delay 4 -o "$WORKDIR/surge-xt.deb" "$SURGE_DEB_URL"
curl -fL --retry 4 --retry-delay 4 -o "$WORKDIR/odin2.deb" "$ODIN_DEB_URL"
sudo dpkg -i "$WORKDIR/surge-xt.deb" "$WORKDIR/odin2.deb" || sudo apt-get install -f -y

if [[ ! -d "$WORKDIR/surge-src" ]]; then
  git clone --depth 1 --branch v1.4.0 --recurse-submodules --shallow-submodules \
    https://github.com/surge-synthesizer/surge.git "$WORKDIR/surge-src"
fi
python3 -m pip install --user --break-system-packages "$WORKDIR/surge-src/src/surge-python" mido

echo "VST3 root: $PREFIX_VST3"
ls -d "$PREFIX_VST3/Surge XT.vst3" "$PREFIX_VST3/Odin2.vst3" "$PREFIX_VST3/DragonflyHallReverb.vst3" || true
test -f /usr/share/sounds/sf2/FluidR3_GM.sf2
python3 -c "import surgepy; print('surgepy', surgepy.getVersion())"
echo "Keystone engine bootstrap complete."

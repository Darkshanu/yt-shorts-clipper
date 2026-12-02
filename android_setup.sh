#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=========================================="
echo " YT Shorts Clipper - Android Termux Setup "
echo "=========================================="

pkg update -y
pkg install -y python ffmpeg git termux-api

if [ ! -d "$HOME/storage" ]; then
  echo "Grant storage permission so Shorts save directly to Downloads..."
  termux-setup-storage || true
fi

pip install --upgrade pip
pip install -r requirements.txt

mkdir -p "$HOME/.shortcuts"
REPO_DIR="$(pwd)"
cat > "$HOME/.shortcuts/YT-Shorts-App.sh" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
cd "$REPO_DIR"
python mobile_app.py
EOF
chmod +x "$HOME/.shortcuts/YT-Shorts-App.sh"

echo ""
echo "Setup complete!"
echo "1) Run anytime with: python mobile_app.py"
echo "2) Or install the 'Termux:Widget' app to launch 'YT-Shorts-App' in 1 tap from your Android home screen!"
echo ""
python mobile_app.py

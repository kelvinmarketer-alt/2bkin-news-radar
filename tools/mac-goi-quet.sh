#!/bin/bash
# Máy Mac gọi workflow Scan lúc 8h, 12h, 19h (launchd: vn.2bkin.radar-quet),
# vì lịch tự động của GitHub chạy thưa và thất thường.
# Dùng đăng nhập sẵn của gh trên máy, không chứa khoá nào.
export PATH="$HOME/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin" GH_PROMPT_DISABLED=1
REPO="kelvinmarketer-alt/2bkin-news-radar"
LAN=10; NGHI=60   # máy vừa thức có thể chưa có mạng: thử lại tối đa ~10 phút
for i in $(seq 1 $LAN); do
  if out=$(gh workflow run scan.yml --repo "$REPO" -f nguon=mac 2>&1); then
    echo "$(date '+%F %T') ✅ đã gọi quét (lần $i) $out"; exit 0
  fi
  echo "$(date '+%F %T') ⚠️ lần $i/$LAN lỗi: $out"
  [ "$i" -lt "$LAN" ] && sleep $NGHI
done
echo "$(date '+%F %T') ❌ bỏ lượt này"; exit 1

#!/bin/sh
# 9:16 Short from a 16:9 split-screen render (left 녕이, right 짱우): title PNG band 330px on top, 녕이 half, 짱우 half
# (each half: bottom 960x707 kept so the subtitle boxes stay). usage: sh make_short.sh wide.mp4 <skip_s> title.png out_name
# out_name.mp4 = 1080x1920 CRF17, out_name_미리보기.mp4 = 720x1280 2-pass ~1 Mbps (< 7 MB for 50 s)
set -e
W=$1; SK=$2; T=$3; N=$4
ffmpeg -v error -y -ss "$SK" -i "$W" -loop 1 -i "$T" -filter_complex "[0:v]split[a][b];[a]crop=960:707:0:373,scale=1080:795[top];[b]crop=960:707:960:373,scale=1080:795[bot];color=black:s=1080x1920:r=30[bg];[bg][top]overlay=0:330:shortest=1[x];[x][bot]overlay=0:1125[y];[y][1:v]overlay=0:0:shortest=1,setsar=1[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 17 -preset slow -c:a aac -b:a 192k -movflags +faststart "$N.mp4"
ffmpeg -v error -y -i "$N.mp4" -vf scale=720:1280 -c:v libx264 -b:v 960k -preset slow -pass 1 -passlogfile pv -an -f null NUL
ffmpeg -v error -y -i "$N.mp4" -vf scale=720:1280 -c:v libx264 -b:v 960k -preset slow -pass 2 -passlogfile pv -c:a aac -b:a 96k -movflags +faststart "${N}_미리보기.mp4"
ls -la "$N.mp4" "${N}_미리보기.mp4"

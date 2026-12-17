set -e
cd "$(dirname "$0")"
F=ffmpeg
python -B mix.py
printf "file '%s'\n" part0.mp4 part1.mp4 application.mp4 ../insertion/insertion.mp4 part2.mp4 part3.mp4 part4.mp4 part7.mp4 ../data/candidate_pulses.mp4 part6.mp4 > cuts.txt
"$F" -hide_banner -v warning -y -f concat -safe 0 -i cuts.txt -i mix.wav -i ../Tracking_Levodopa.srt -f ffmetadata -i chapters.ini -map_chapters 3 -map 0:v -map 1:a -map 2:s -c:v copy -c:a aac -ar 48000 -b:a 192k -c:s mov_text -metadata:s:s:0 language=eng -disposition:s:0 0 -metadata title="Tracking levodopa" -metadata comment="BioMEMS simulation • 37-needle hydrogel patch • synthetic narration • Higgsfield concept footage at 0 and 15 seconds" -movflags +faststart ../Tracking_Levodopa.mp4
"$F" -nostdin -hide_banner -v error -i ../Tracking_Levodopa.mp4 -vf 'fps=1/4,scale=384:216,tile=4x6:padding=2' -frames:v 1 -y QA.jpg
"$F" -nostdin -hide_banner -v error -i ../Tracking_Levodopa.mp4 -f null -
ffprobe -v error -show_entries stream=codec_name,duration,nb_frames,width,height,avg_frame_rate -of csv ../Tracking_Levodopa.mp4

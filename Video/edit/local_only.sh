set -e
cd "$(dirname "$0")"
F=ffmpeg
# Rebuild the 80-second simulation version independently.
(cd prev80 && python -B mix.py)
cp -p model_only.srt ../Tracking_Levodopa_model_only.srt
printf "file '%s'\n" originals/part0.mp4 part1.mp4 prev80/part2.mp4 part3.mp4 part4.mp4 part7.mp4 ../data/candidate_pulses.mp4 part6.mp4 > cuts.txt
"$F" -hide_banner -v warning -y -f concat -safe 0 -i cuts.txt -i prev80/mix.wav -i ../Tracking_Levodopa_model_only.srt -f ffmetadata -i prev80/chapters.ini -map_chapters 3 -map 0:v -map 1:a -map 2:s -c:v copy -c:a aac -ar 48000 -b:a 192k -c:s mov_text -metadata:s:s:0 language=eng -disposition:s:0 0 -metadata title="Tracking levodopa" -metadata comment="BioMEMS simulation • 37-needle hydrogel patch • synthetic narration" -movflags +faststart ../Tracking_Levodopa_model_only.mp4
"$F" -nostdin -hide_banner -v error -i ../Tracking_Levodopa_model_only.mp4 -vf 'fps=1/4,scale=480:270,tile=4x5:padding=2' -frames:v 1 -y simulationQA.jpg
"$F" -nostdin -hide_banner -v error -i ../Tracking_Levodopa_model_only.mp4 -f null -
ffprobe -v error -show_entries stream=codec_name,duration,nb_frames,width,height,avg_frame_rate -of csv ../Tracking_Levodopa_model_only.mp4

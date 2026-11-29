"""Assemble actual captures in requested order. Does not read evaluation data."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def call(ffmpeg, args):
    subprocess.run([ffmpeg, '-y', '-loglevel', 'error', *args], check=True)


def encode(ffmpeg, name, duration):
    timings = json.loads((ROOT / f'{name}-timings.json').read_text())
    start = max(0, timings[0]['t'] + .15)
    target = ROOT / f'{name}-segment.mp4'
    if name == 'tuned' and len(timings) > 1:
        # Hold the verified measured screenshot; keep the final app shot as recorded motion.
        score_card = ROOT / 'tuned-score-segment.mp4'
        call(ffmpeg, ['-loop', '1', '-i', str(ROOT / 'tuned-preview.png'), '-t', '20',
                      '-vf', 'scale=1440:900', '-c:v', 'libx264', '-threads', '2', '-preset', 'fast',
                      '-crf', '20', '-r', '25', '-video_track_timescale', '12800',
                      '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', str(score_card)])
        last = timings[-1]['t'] + .15
        inputs = ['-ss', str(last), '-i', str(ROOT / f'{name}.webm'), '-t', '6', '-vf', 'scale=1440:900']
    else:
        filters = 'scale=1440:900' + (',tpad=stop_mode=clone:stop_duration=20' if name == 'base' else '')
        inputs = ['-ss', str(start), '-i', str(ROOT / f'{name}.webm'), '-t', str(duration), '-vf', filters]
    call(ffmpeg, inputs + ['-c:v', 'libx264', '-threads', '2', '-preset', 'fast',
                           '-crf', '20', '-r', '25', '-video_track_timescale', '12800', '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', str(target)])
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    # Reuse inspected previews when present; regenerate them from fresh captures otherwise.
    for name, duration in (('factory', 34), ('training', 16)):
        preview = ROOT / f'{name}-preview.mp4'
        if not preview.exists():
            encode(args.ffmpeg, name, duration).replace(preview)
    base = encode(args.ffmpeg, 'base', 16)
    tuned = encode(args.ffmpeg, 'tuned', 27)
    clips = [ROOT / 'factory-preview.mp4', base, ROOT / 'training-preview.mp4', ROOT / 'tuned-score-segment.mp4', tuned]
    if not all(p.exists() for p in clips):
        raise SystemExit('Missing inspected capture segment')
    manifest = ROOT / 'concat.txt'
    manifest.write_text(''.join("file '" + str(p).replace("'", "'\\''") + "'\n" for p in clips))
    output = ROOT / 'factory-observatory-demo.mp4'
    call(args.ffmpeg, ['-f', 'concat', '-safe', '0', '-i', str(manifest), '-c', 'copy',
                      '-movflags', '+faststart', str(output)])
    # Decode the entire result to detect corrupt/truncated media before delivery.
    call(args.ffmpeg, ['-i', str(output), '-f', 'null', '-'])
    print(output)


if __name__ == '__main__':
    main()

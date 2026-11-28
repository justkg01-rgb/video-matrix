#!/usr/bin/env python3
"""
VIDEO MATRIX — 푸티지 아틀라스 생성기

footage 폴더의 영상들을 작은 타일(기본 160x120)로 줄여 격자 한 장짜리 영상(atlas.mp4)으로
합치고, 웹 페이지가 읽을 목록(atlas.json)을 만든다. 브라우저는 영상 수십 개 대신 이 영상
하나만 재생하면 되므로 가볍게 돌아간다.

  python tools/make_atlas.py                       # footage/ → atlas/
  python tools/make_atlas.py 내폴더 -o atlas -d 10  # 10초 루프
  python tools/make_atlas.py --fade 0              # 루프 이음새 크로스페이드 끄기

필요: ffmpeg, ffprobe (PATH에 있어야 함)
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".mts", ".mxf"}


def probe(path: Path):
    """(길이 초, 영상 스트림 있음 여부)"""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_type:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True)
    if r.returncode != 0:
        return 0.0, False
    info = json.loads(r.stdout or "{}")
    has_video = bool(info.get("streams"))
    try:
        dur = float(info.get("format", {}).get("duration", 0))
    except ValueError:
        dur = 0.0
    return dur, has_video


def main():
    ap = argparse.ArgumentParser(description="푸티지 폴더 → 아틀라스 영상 + JSON")
    ap.add_argument("src", nargs="?", default="footage", help="푸티지 폴더 (기본: footage)")
    ap.add_argument("-o", "--out", default="atlas", help="출력 폴더 (기본: atlas)")
    ap.add_argument("-d", "--duration", type=float, default=8.0, help="루프 길이 초 (기본 8)")
    ap.add_argument("--fade", type=float, default=0.5, help="루프 이음새 크로스페이드 초 (0=끔)")
    ap.add_argument("--tile", default="160x120", help="타일 크기 (기본 160x120, 페이지와 같게)")
    ap.add_argument("--cols", type=int, default=8, help="아틀라스 가로 칸 수 (기본 8)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--max", type=int, default=64, help="최대 클립 수 (페이지 한도 64)")
    ap.add_argument("-n", "--per-video", default="auto",
                    help="영상 하나에서 뽑을 구간 수. auto = 최대 클립 수를 영상 수로 나눈 만큼 (기본)")
    ap.add_argument("--crf", type=int, default=18, help="화질 (낮을수록 고화질, 기본 18)")
    a = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"[오류] {tool} 을(를) 찾을 수 없습니다. FFmpeg를 설치하고 PATH에 추가하세요.")

    tw, th = (int(v) for v in a.tile.lower().split("x"))
    if tw % 2 or th % 2:
        sys.exit("[오류] 타일 가로·세로는 짝수여야 합니다.")
    L, F = a.duration, max(0.0, a.fade)
    if F * 2 >= L:
        sys.exit("[오류] --fade 는 루프 길이의 절반보다 짧아야 합니다.")

    src, out = Path(a.src), Path(a.out)
    if not src.is_dir():
        sys.exit(f"[오류] 폴더가 없습니다: {src}")
    out.mkdir(parents=True, exist_ok=True)
    out_video = out / "atlas.mp4"

    files = sorted(p for p in src.iterdir()
                   if p.suffix.lower() in VIDEO_EXT and p.resolve() != out_video.resolve())
    sources = []
    for p in files:
        dur, ok = probe(p)
        if not ok:
            print(f"  건너뜀 (영상 스트림 없음): {p.name}")
            continue
        sources.append((p, dur))
    if not sources:
        sys.exit("[오류] 사용할 영상이 없습니다.")

    if a.per_video == "auto":
        per = max(1, a.max // len(sources))
    else:
        per = max(1, int(a.per_video))

    # 영상마다 앞뒤 5%를 빼고 고르게 구간을 나눠 뽑는다. 짧은 영상은 한 구간만(반복해서 채움).
    need = L + F
    per_source = []
    for p, dur in sources:
        k = per if dur > need * 1.5 else 1
        lo, hi = dur * .05, dur * .95
        segs = []
        for j in range(k):
            if dur > need:
                center = lo + (hi - lo) * (j + .5) / k
                start = min(max(0.0, center - need / 2), dur - need)
            else:
                start = 0.0
            name = p.stem if k == 1 else f"{p.stem} #{j + 1}"
            segs.append({"name": name, "file": p.name, "path": p,
                         "src_duration": round(dur, 3), "start": round(start, 3)})
        per_source.append(segs)

    # 한도를 넘으면 영상끼리 번갈아 가며 골라 특정 영상이 통째로 빠지지 않게 한다
    clips = []
    for j in range(max(len(s) for s in per_source)):
        for segs in per_source:
            if j < len(segs) and len(clips) < a.max:
                clips.append(segs[j])
    print(f"영상 {len(sources)}개 × 최대 {per}구간")

    n, cols = len(clips), min(a.cols, len(clips))
    rows = -(-n // cols)
    print(f"클립 {n}개 → {cols}x{rows} 격자, 타일 {tw}x{th}, 루프 {L}초 (페이드 {F}초)")

    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y"]
    for c in clips:
        cmd += ["-stream_loop", "-1", "-ss", str(c["start"]), "-t", f"{L + F:.3f}", "-i", str(c["path"])]

    parts = []
    for i in range(n):
        base = (f"[{i}:v]fps={a.fps},scale={tw}:{th}:force_original_aspect_ratio=increase,"
                f"crop={tw}:{th},setsar=1,format=yuv420p,setpts=PTS-STARTPTS")
        if F > 0:
            # 끝 F초 동안 클립 앞부분이 서서히 겹쳐 들어와 루프 지점이 이어지게 만든다
            parts.append(f"{base},trim=duration={L + F:.3f},split[a{i}][b{i}]")
            parts.append(f"[a{i}]trim=start={F:.3f}:end={L + F:.3f},setpts=PTS-STARTPTS[body{i}]")
            parts.append(f"[b{i}]trim=end={F:.3f},setpts=PTS-STARTPTS[head{i}]")
            parts.append(f"[body{i}][head{i}]xfade=transition=fade:duration={F:.3f}:offset={L - F:.3f}[v{i}]")
        else:
            parts.append(f"{base},trim=duration={L:.3f}[v{i}]")
    if n == 1:
        parts.append("[v0]null[out]")
    else:
        layout = "|".join(f"{(i % cols) * tw}_{(i // cols) * th}" for i in range(n))
        ins = "".join(f"[v{i}]" for i in range(n))
        parts.append(f"{ins}xstack=inputs={n}:layout={layout}:fill=black[out]")

    cmd += ["-filter_complex", ";".join(parts), "-map", "[out]", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
            "-pix_fmt", "yuv420p", "-g", str(a.fps), "-movflags", "+faststart",
            "-t", f"{L:.3f}", str(out_video)]

    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("[오류] ffmpeg 실패 — 위 메시지를 확인하세요.")

    meta = {
        "version": 1,
        "video": out_video.name,
        "tile": [tw, th],
        "cols": cols,
        "rows": rows,
        "fps": a.fps,
        "duration": L,
        "clips": [{k: c[k] for k in ("name", "file", "start", "src_duration")} for c in clips],
    }
    (out / "atlas.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    size = out_video.stat().st_size / 1e6
    print(f"완료: {out_video} ({cols * tw}x{rows * th}, {size:.1f}MB) + {out / 'atlas.json'}")


if __name__ == "__main__":
    main()

from pathlib import Path
from pydub import AudioSegment


def concatenate_segments(segment_paths, output_path, pause_ms=500):
    """
    Concatenate audio segments into a single MP3 file with pauses between speakers.

    Args:
        segment_paths: list of Paths to MP3 segment files
        output_path: Path for the final MP3
        pause_ms: milliseconds of silence between segments

    Returns:
        Path to the final MP3 file
    """
    if not segment_paths:
        raise ValueError("No audio segments to concatenate")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    silence = AudioSegment.silent(duration=pause_ms)
    combined = AudioSegment.empty()

    for i, segment_path in enumerate(segment_paths):
        segment = AudioSegment.from_mp3(str(segment_path))
        combined += segment
        if i < len(segment_paths) - 1:
            combined += silence

    combined.export(str(output_path), format="mp3")
    return output_path


def get_audio_duration_seconds(audio_path):
    """Get duration of an audio file in seconds."""
    audio = AudioSegment.from_mp3(str(audio_path))
    return len(audio) / 1000.0

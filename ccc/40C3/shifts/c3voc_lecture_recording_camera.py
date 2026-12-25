from .c3voc_lecture_recording_video import C3VocLectureRecordingVideo


class C3VocLectureRecordingCamera(C3VocLectureRecordingVideo):
    """One camera recording shift per recordable talk on VOC stages (+15 min lead/lag), skipping recording opt-outs."""

    identifier = "VOC Camera"

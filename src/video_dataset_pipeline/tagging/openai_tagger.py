from datetime import datetime, timezone
from pathlib import Path

from .base import BaseTagger


class OpenAITagger(BaseTagger):
    def __init__(self, model: str = "gpt-4.1-mini", dry_run: bool = False):
        self.model = model
        self.dry_run = dry_run

    def tag_video(self, video_uid: str, video_path: Path) -> dict:
        if self.dry_run:
            return {
                "video_uid": video_uid,
                "caption": f"Dry-run placeholder caption for {video_path.name}",
                "scene": "unknown",
                "location_type": "unknown",
                "time_of_day": "unknown",
                "weather": "unknown",
                "primary_subjects": [],
                "secondary_objects": [],
                "actions": [],
                "camera_motion": "unknown",
                "shot_type": "unknown",
                "style": "unknown",
                "text_in_video": "",
                "sensitive_content": "unknown",
                "confidence": 0.2,
                "model_info": {
                    "provider": "openai",
                    "model": self.model,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "prompt_version": "v1"
                }
            }
        raise NotImplementedError("Real OpenAI tagging integration intentionally left configurable; use --dry-run for pipeline checks.")

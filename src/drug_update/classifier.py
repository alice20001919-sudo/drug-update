from __future__ import annotations

import re


STATUS_KEYWORDS = {
    "approval": ["approval", "批准", "承認", "authorised", "authorized", "上市"],
    "submission": ["application", "申报", "申請", "提交", "filed"],
}


class StatusClassifier:
    """Classify announcement status using simple keyword heuristics."""

    @staticmethod
    def detect_status(text: str, default: str = "update") -> str:
        normalized = text.lower()
        for status, keywords in STATUS_KEYWORDS.items():
            for keyword in keywords:
                if re.search(re.escape(keyword.lower()), normalized):
                    return status
        return default

    @staticmethod
    def normalize_region(region: str) -> str:
        region_map = {
            "usa": "美国",
            "us": "美国",
            "fda": "美国",
            "europe": "欧盟",
            "eu": "欧盟",
            "ema": "欧盟",
            "japan": "日本",
            "pmda": "日本",
            "china": "中国",
            "nmpa": "中国",
        }
        key = region.lower()
        return region_map.get(key, region)

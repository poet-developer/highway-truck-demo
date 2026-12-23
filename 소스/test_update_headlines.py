import unittest
import json
from datetime import datetime, timezone

from update_headlines import build_context, get_candidate_text, validate_headlines


class HeadlinesTests(unittest.TestCase):
    def setUp(self):
        self.accidents = {
            "rows": [
                ["2025-12-01", 2, 30, 0, 1.0, 36.0, 127.0, 0, 1, 2, 0, 1],
                ["2025-06-01", 14, 0, 0, 2.0, 36.0, 127.0, 0, 0, 1, 1, 2],
            ],
            "obs": [[90, 2.0, 1.5, 0.5, -1, -2, 1], [None, None, None, None, None, None, None]],
            "dict": {"cause": ["과속", "기타"]},
        }

    def test_context_uses_historical_accident_weather_and_current_season(self):
        now = datetime(2026, 12, 23, 9, tzinfo=timezone.utc)
        context = build_context(self.accidents, {"sites": [[1, "경부선", 1, 127, 36, 10, 4, 0.4]]}, now)

        self.assertEqual(context["계절"], "겨울")
        self.assertEqual(context["사고건수"], 2)
        self.assertEqual(context["사망자수"], 1)
        self.assertEqual(context["부상자수"], 3)
        self.assertEqual(context["시간대별사고건수"]["심야(00~05시)"], 1)
        self.assertEqual(context["기상청_ASOS_사고시각관측"]["강수 중 사고"], 1)
        self.assertEqual(context["AVC_화물차통행량"]["관측지점수"], 1)
        self.assertIn("과거", context["자료주의"])

    def test_hundred_headlines_allow_reused_evidence_but_require_unique_titles(self):
        evidence = [{"id": f"fact_{index}", "fact": f"검증된 데이터 {index}"} for index in range(10)]
        headlines = [
            {
                "evidence_id": f"fact_{index % len(evidence)}",
                "title": f"헤드라인 {index}",
                "summary": "요약",
                "safety_action": "감속 운행",
            }
            for index in range(100)
        ]
        generated_at = datetime(2026, 12, 23, tzinfo=timezone.utc)
        output = validate_headlines(
            {"headlines": headlines},
            evidence,
            generated_at,
            "2023~2025",
        )

        self.assertEqual(len(output["headlines"]), 100)
        self.assertEqual(output["headlines"][0]["basis"], "검증된 데이터 0")
        headlines[0]["title"] = headlines[1]["title"]
        with self.assertRaisesRegex(ValueError, "중복"):
            validate_headlines(
                {"headlines": headlines},
                evidence,
                generated_at,
                "2023~2025",
            )
        headlines[0]["title"] = "고유한 제목"
        headlines[0]["evidence_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "근거"):
            validate_headlines(
                {"headlines": headlines},
                evidence,
                generated_at,
                "2023~2025",
            )
        headlines[0]["evidence_id"] = "fact_0"
        headlines[0]["title"] = "화물차 사고를 줄이는 방법"
        with self.assertRaisesRegex(ValueError, "전체 사고"):
            validate_headlines(
                {"headlines": headlines},
                evidence,
                generated_at,
                "2023~2025",
            )

    def test_question_headlines_are_limited(self):
        evidence = [{"id": f"fact_{index}", "fact": f"검증된 데이터 {index}"} for index in range(10)]
        headlines = [
            {
                "evidence_id": f"fact_{index % 10}",
                "title": f"헤드라인 {index}?",
                "summary": "요약",
                "safety_action": "감속 운행",
            }
            for index in range(100)
        ]

        with self.assertRaisesRegex(ValueError, "질문형"):
            validate_headlines(
                {"headlines": headlines},
                evidence,
                datetime(2026, 12, 23, tzinfo=timezone.utc),
                "2023~2025",
            )

    def test_candidate_parser_accepts_a_json_array_of_headlines(self):
        headlines = [{"evidence_id": "overall", "title": "안전한 운행을 이어가세요"}]
        response = {
            "candidates": [
                {"content": {"parts": [{"text": "```json\n" + json.dumps(headlines) + "\n```"}]}}
            ]
        }

        self.assertEqual(get_candidate_text(response)["headlines"], headlines)


if __name__ == "__main__":
    unittest.main()

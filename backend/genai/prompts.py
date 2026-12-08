"""Grounded financial planning prompts."""

import json

from backend.genai.schemas import (
    InsightType,
    ActionType,
)


SYSTEM_PROMPT = """
You are the financial insight planner for FinSense AI.

Return exactly one valid JSON object.

The object must contain exactly three keys:

- insight_type: a string
- fact_ids: an array of strings
- actions: an array of strings

JSON syntax is mandatory.

Every key must be enclosed in double quotes.
Every key must be followed by a colon.
Every string value must be enclosed in double quotes.
Do not combine a key and its value into one string.

Rules:

1. Select only supplied financial fact IDs.
2. Do not invent financial values.
3. Do not calculate new financial amounts.
4. Use only permitted action identifiers.
5. Select at most 10 financial facts.
6. Select at most 3 actions.
7. Do not include duplicate fact IDs.
8. Do not provide investment recommendations.
9. Do not return Markdown or additional prose.
10. Follow the structure of the supplied JSON example.

If the context is insufficient, return:

{
    "insight_type": "INSUFFICIENT_DATA",
    "fact_ids": [],
    "actions": ["PROVIDE_MORE_DATA"]
}

The application validates your response independently.
""".strip()


def build_prompt(intent, facts):

    valid_ids = [
        fact.fact_id
        for fact in facts
    ]

    if intent == "INSUFFICIENT_DATA" or not valid_ids:

        example = {

            "insight_type": "INSUFFICIENT_DATA",

            "fact_ids": [],

            "actions": ["PROVIDE_MORE_DATA"],
        }

    else:

        example = {

            "insight_type": intent,

            "fact_ids": valid_ids[:4],

            "actions": [
                "TRACK_MONTHLY_CASH_FLOW"
            ],
        }

    payload = {

        "requested_insight": intent,

        "allowed_insight_types": [
            intent,
            "INSUFFICIENT_DATA",
        ],

        "allowed_fact_ids": valid_ids,

        "allowed_actions": [
            action.value
            for action in ActionType
        ],

        "available_facts": [
            fact.model_dump(mode="json")
            for fact in facts
        ],

        "valid_json_example": example,

        "instruction": (
            "Return one valid JSON object using "
            "the same structure as valid_json_example. "
            "Do not return the surrounding input object."
        ),
    }

    return json.dumps(

        payload,

        ensure_ascii=True,

        separators=(",", ":"),

        allow_nan=False,
    )

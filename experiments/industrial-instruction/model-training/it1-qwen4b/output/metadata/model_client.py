import argparse
import json

from openai import OpenAI

DEFAULT_CONVERSATION = [{"role": "system", "content": "Answer industrial component questions for a factory technical-support benchmark. Read the provided reference excerpt and question, and select all correct options. There may be one or multiple correct options. Use the option letters shown in this ticket; their order varies. Output only the selected uppercase letters in alphabetical order separated by commas, without spaces, explanation, brackets or punctuation. Example formats: B or A,C. Do not output an explanation."}, {"role": "user", "content": "Factory technical-support ticket\n\nReference excerpt:\n# Adjustment\n\n## Receiver indicator operation 4\n<Conditions: Optical synchronization (frequency 1), Test input function invalid, Interlock function invalid>\n\n<table><thead><tr><th rowspan=\"8\">Receiver</th><th colspan=\"4\">Light blocked state</th><th colspan=\"4\">Light received state (all beam channels)</th></tr><tr><th colspan=\"4\">Top end beam channel</th><th rowspan=\"3\">Unstable<br>light recep-<br>tion state</th><th rowspan=\"3\">Stable light reception state</th></tr><tr><th>Light<br>blocked</th><th>Light<br>received</th><th>Light<br>blocked</th><th>Light<br>received</th></tr><tr><th colspan=\"4\">Bottom end beam</th><th rowspan=\"3\">Received light intensity</th></tr><tr><th>Light<br>blocked</th><th>Light<br>blocked</th><th>Light<br>received</th><th>Light<br>received</th></tr><tr><th colspan=\"4\">Other beam channels</th></tr><tr><th>Light received<br>/ Light blocked</th><th>Light received<br>/ Light blocked</th><th>Light received<br>/ Light blocked</th><th>Light<br>blocked</th><th>Level 1</th><th>Level 1</th><th>Level 2</th><th>Level 3</th></tr></thead><tbody><tr><td>Control output<br>(OSSD 1 / 2)</td><td>OFF</td><td>OFF</td><td>OFF</td><td>OFF</td><td>ON</td><td>ON</td><td>ON</td><td>ON</td></tr><tr><td>Upper application<br>indicator (Note 1)</td><td>Turns OFF</td><td>Lights red</td><td>Turns OFF</td><td>Lights red</td><td>Lights blue</td><td>Lights blue</td><td>Lights blue</td><td>Lights blue</td></tr><tr><td>Lower application<br>indicator (Note 1)</td><td>Turns OFF</td><td>Turns OFF</td><td>Lights red</td><td>Lights red</td><td>Lights blue</td><td>Lights blue</td><td>Lights blue</td><td>Lights blue</td></tr><tr><td>Stable light re-<br>ception indicator</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Lights<br>orange</td><td>Lights<br>green</td><td>Lights<br>green</td><td>Lights<br>green</td></tr><tr><td>Digital indicator</td><td>Yellow c<br>lights</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Green 1<br>lights</td><td>Green 1<br>lights</td><td>Green 2<br>lights</td><td>Green 3<br>lights</td></tr><tr><td>Frequency<br>indicator</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td><td>Lights<br>orange</td></tr><tr><td>Function setting<br>indicator (Note 2)</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td></tr><tr><td>Interlock<br>indicator</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td><td>Turns OFF</td></tr><tr><td>OSSD indicator</td><td>Lights red</td><td>Lights red</td><td>Lights red</td><td>Lights red</td><td>Lights<br>green</td><td>Lights<br>green</td><td>Lights<br>green</td><td>Lights<br>green</td></tr></tbody></table>\n\nNotes: 1) The states of the upper application indicator and lower application indicator can also be checked from the side of the device.\n2) The function setting indicator (yellow / orange) lights yellow when the blanking function or parallel connection is used, and blinks orange when the communication module SF4D-TM1 (option) is connected.\n\n88\n\n© Panasonic Industrial Devices SUNX Co., Ltd. 2016\n\nTechnician question:\nWhen the receiver detects a stable light reception state under optical synchronization with all beam channels receiving light, which indicator will display a green light to confirm stable operation?\nOptions:\nA. Interlock indicator\nB. Digital indicator\nC. Function setting indicator\nD. Stable light reception indicator\nE. Frequency indicator"}]

TOOLS = None

SAMPLING = {'temperature': 0.7, 'top_p': 0.8}

EXTRA_SAMPLING = {'top_k': 20}

RESPONSE_FORMAT = None


class DistilLabsLLM(object):
    def __init__(self, model_name: str, base_url: str, api_key: str = "EMPTY"):
        self.model_name = model_name
        self.client = OpenAI(base_url=base_url, api_key=api_key)

    def invoke(self, conversation_history: list[dict]):
        if not conversation_history or conversation_history[0].get("role") != "system":
            raise ValueError("The conversation must start with a system message")
        messages = conversation_history

        tool_kwargs = {"tools": TOOLS, "tool_choice": "auto"} if TOOLS else {}
        response_kwargs = {"response_format": RESPONSE_FORMAT} if RESPONSE_FORMAT else {}
        chat_response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            **SAMPLING,
            **tool_kwargs,
            **response_kwargs,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}, **EXTRA_SAMPLING},
        )
        return chat_response.choices[0].message


def to_openai_arguments(tool_call, i):
    if not isinstance(tool_call["function"]["arguments"], str):
        tool_call["function"]["arguments"] = json.dumps(tool_call["function"]["arguments"], ensure_ascii=False)
    if "id" not in tool_call:
        tool_call["id"] = str(i)
    return tool_call


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    # --conversation takes a JSON conversation (list of role/content messages, the system
    # message first); defaults to the bundled example conversation when omitted.
    parser.add_argument("--conversation", type=str, default=None, required=False)
    parser.add_argument("--api-key", type=str, default="EMPTY", required=False)
    parser.add_argument("--model", type=str, default="model", required=False)
    parser.add_argument("--base-url", type=str, default="http://127.0.0.1:8000/v1", required=False)
    args = parser.parse_args()

    conversation = json.loads(args.conversation) if args.conversation else DEFAULT_CONVERSATION
    for msg in conversation:
        if "tool_calls" in msg:
            msg["tool_calls"] = [to_openai_arguments(t, i) for i, t in enumerate(msg["tool_calls"])]

    client = DistilLabsLLM(model_name=args.model, base_url=args.base_url, api_key=args.api_key)

    answer = client.invoke(conversation)
    print(answer.model_dump_json(exclude_none=True))
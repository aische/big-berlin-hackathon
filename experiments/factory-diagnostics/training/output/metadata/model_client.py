import argparse
import json

from openai import OpenAI

DEFAULT_CONVERSATION = [{"role": "system", "content": "Classify the current condition of a simulated bottle production line from the visible observations at the specified cutoff. The input supplies operating context, site profile, station roles, persistence thresholds, events and any contemporaneous maintenance notes. Use those supplied definitions and timing rules; distinguish current persistent faults from transient or recovered events. Output exactly one of: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence. Use insufficient_evidence when the visible evidence cannot support a unique current-condition diagnosis under the supplied rules. Return only the exact lowercase label, with no explanation, punctuation, Markdown or additional text."}, {"role": "user", "content": "Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.\nSimulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.\nSite roles: infeed=infeed, filler=filler, capper=capper, inspection=inspection, outfeed=outfeed. Samples every 1.075s. Persistence limit 2.881s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.\nObservation cutoff 17.2s. Recent events:\ne66 13.975s infeed: Inlet ready to receive; bottle arrived; 1 waiting.\ne67 13.975s filler: Transfer not commanded; next station accepting; eye clear; no crossing.\ne68 13.975s capper: 0 bottles waiting; feed idle; cap detected; no cycle completion.\ne69 13.975s inspection: Trigger for bottle 8321; frame tagged 8321; transport advancing.\ne70 13.975s outfeed: Downstream accepting; bottle exited.\ne71 15.05s infeed: Inlet ready to receive; bottle arrived; 1 waiting.\ne72 15.05s filler: Transfer not commanded; next station accepting; eye occupied; no crossing.\ne73 15.05s capper: 0 bottles waiting; feed idle; cap detected; no cycle completion.\ne74 15.05s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.\ne75 15.05s outfeed: Downstream accepting; bottle exited.\ne76 16.125s infeed: Inlet ready to receive; bottle arrived; 1 waiting.\ne77 16.125s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.\ne78 16.125s capper: 1 bottles waiting; feed idle; cap detected; no cycle completion.\ne79 16.125s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.\ne80 16.125s outfeed: Downstream accepting; no exit pulse.\ne81 17.2s infeed: Inlet ready to receive; bottle arrived; 1 waiting.\ne82 17.2s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.\ne83 17.2s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.\ne84 17.2s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.\ne85 17.2s outfeed: Downstream accepting; no exit pulse.\nn1 17.2s shift: No downstream pause is authorized in this observation period. Automatic mode is selected and the discharge pallet is in service."}]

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
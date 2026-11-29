import argparse
import json

from openai import OpenAI

DEFAULT_CONVERSATION = [{"role": "system", "content": "You monitor the FL-200 bottle filling line (FL200). Rotary filler with 6 filling valves (V1-V6), an infeed conveyor and a main drive motor with a drive-side bearing. Target fill volume is 500 ml.\nYou receive the last 30 numbered log lines of the machine. Decide the machine's condition.\n\nLog formats:\n- Controller firmware 3.x, key=value: \"2026-11-28T10:14:02 FL200 SNS vib=2.1 brg=61.0 tmp=66.2 cur=12.1 spd=12010 rej=0.4 st=RUN\", alarms \"2026-11-28T10:14:32 FL200 ALM W-207 DRV vib_high 3.6\", events \"2026-11-28T10:15:02 FL200 EVT I-010 START\".\n- Older controller firmware 2.x, pipe-separated with positional columns and numeric codes: \"28.11.2026 10:14:02|FL200|fw2.1|SNS|<vib>|<brg>|<tmp>|<cur>|<spd>|<rej>|<st>\", warnings \"...|WARN|207|vib_hi|3.6\", alarms \"...|ALRM|431|brg_tmp|91.2\", events \"...|INFO|010|start\". Numeric code 207 means W-207, 431 means E-431, 010 means I-010.\n- Lines from the plant MES (any firmware): quality checks \"[MES 10:14] QC V3 fill=486.9ml\" and operator notes \"[MES 10:15] OPR Schicht B: <free text, German or English>\".\n\nSensors (log interval 30 s):\n- vib: drive vibration, normal 1.0-2.8 mm/s\n- brg: drive bearing temperature, normal 45-70 C\n- tmp: motor winding temperature, normal 55-75 C\n- cur: main motor current, normal 10-14 A\n- spd: line speed, normal 11500-12500 bottles/h\n- rej: reject rate, normal 0.0-1.0 %\n- fill: QC fill volume per valve, normal 495-505 ml\n\nCodes:\n- I-010: line start\n- I-011: line stop by operator\n- I-020: format changeover\n- I-030: CIP cleaning start\n- I-031: CIP cleaning end\n- W-112: fill deviation on a valve\n- E-118: reject limit exceeded, line stopped\n- W-207: drive vibration high\n- E-431: drive bearing overtemperature, line tripped\n- W-221: main motor current high\n- E-502: main motor overload trip\n- W-305: infeed backlog, line speed dropping\n- E-340: infeed conveyor jam, line stopped\n- W-901: sensor plausibility check failed\n- E-902: sensor signal lost\n\nRules:\n- Normal ranges apply only while st=RUN. Speed 0 and low current during STOP or CIP are expected.\n- Within 2 minutes after I-010 START, vibration up to 4.5 mm/s, line speed below normal and W-207 are normal run-up, not a fault.\n- W-112 between I-030 CIP start and I-031 CIP end is expected during cleaning, not a fault.\n- A stop after I-011 or I-020 is planned, not a fault.\n- One sensor showing impossible values (negative, 0.0, 99.9 or 999.9, NaN, ---) while the others stay normal is sensor_fault, not a machine fault.\n- Bearing wear: vibration rises first, bearing temperature follows. Motor overload: current and winding temperature rise while vibration stays normal.\n- Operator notes are evidence only when they describe a symptom of the machine. Ignore unrelated notes.\n\nFaults:\n- bearing_wear: component drive_bearing; vibration rises, then bearing temperature rises, W-207, then E-431 trip.\n  warning action: \"plan drive bearing replacement within 24h and monitor vibration\"\n  alarm action: \"stop line, replace drive bearing, check lubrication\"\n- motor_overload: component main_motor; current and winding temperature rise, vibration normal, W-221, then E-502 trip.\n  warning action: \"reduce line speed and check motor load and cooling fan\"\n  alarm action: \"lock out main motor, inspect motor and drive for blockage before restart\"\n- valve_clog: component filler_valve_V{n}; reject rate rises, QC shows low fill on one valve, W-112 for that valve, then E-118 stop.\n  warning action: \"clean and recalibrate the affected filling valve at next stop\"\n  alarm action: \"stop line, disassemble and clean the affected filling valve, recalibrate\"\n- conveyor_jam: component infeed_conveyor; line speed drops quickly, current spikes, W-305, then E-340 stop.\n  warning action: \"check infeed conveyor for fallen or stuck bottles\"\n  alarm action: \"clear infeed conveyor jam and check guide rails before restart\"\n- sensor_fault: component sensor_{s}; one sensor jumps to impossible values while others stay normal, W-901, then E-902.\n  warning action: \"check wiring and connector of the affected sensor\"\n  alarm action: \"replace the affected sensor, machine itself is not damaged\"\nFor valve_clog use the valve number, e.g. filler_valve_V3. For sensor_fault use the sensor key, e.g. sensor_brg.\n\nOutput one JSON object with exactly these keys:\n- \"status\": \"normal\" (no symptom of a fault), \"warning\" (symptoms or W- codes of a fault, no E- code yet) or \"alarm\" (the fault's E- code is in the window)\n- \"fault\": one of \"none\", \"bearing_wear\", \"motor_overload\", \"valve_clog\", \"conveyor_jam\", \"sensor_fault\"\n- \"component\": the affected component, or \"none\"\n- \"action\": the exact action text for that fault and status from the list above, or \"none\"\n- \"evidence\": up to 5 line numbers that show the fault (E- and W- codes, operator symptom notes, QC deviations, readings out of range), ascending; [] when normal\nOutput only the JSON object."}, {"role": "user", "content": "[01] 28.11.2026 17:50:00|FL200|fw2.1|SNS|0.17|60.8|62.8|0.1|0|0.0|STOP\n[02] 28.11.2026 17:50:15|FL200|fw2.1|INFO|010|start\n[03] 28.11.2026 17:50:30|FL200|fw2.1|SNS|3.14|58.6|64.3|13.5|2720|0.2|RUN\n[04] 28.11.2026 17:51:00|FL200|fw2.1|SNS|3.76|58.2|63.8|12.7|5370|0.2|RUN\n[05] 28.11.2026 17:51:12|FL200|fw2.1|WARN|207|vib_hi|3.8\n[06] 28.11.2026 17:51:30|FL200|fw2.1|SNS|3.80|59.5|61.3|13.1|8240|0.3|RUN\n[07] 28.11.2026 17:52:00|FL200|fw2.1|SNS|3.12|60.8|63.0|12.2|12280|0.1|RUN\n[08] 28.11.2026 17:52:30|FL200|fw2.1|SNS|2.02|57.2|60.4|12.0|12080|0.3|RUN\n[09] 28.11.2026 17:53:00|FL200|fw2.1|SNS|2.33|58.8|62.4|12.6|11960|0.1|RUN\n[10] [MES 17:53] QC V5 fill=501.1ml\n[11] 28.11.2026 17:53:30|FL200|fw2.1|SNS|2.19|62.6|64.5|11.9|12140|0.3|RUN\n[12] 28.11.2026 17:54:00|FL200|fw2.1|SNS|2.23|59.8|63.7|11.9|12090|0.3|RUN\n[13] [MES 17:54] QC V6 fill=497.7ml\n[14] 28.11.2026 17:54:30|FL200|fw2.1|SNS|2.36|58.1|65.3|11.8|12130|0.3|RUN\n[15] 28.11.2026 17:55:00|FL200|fw2.1|SNS|2.27|59.8|66.0|12.6|12200|0.4|RUN\n[16] [MES 17:55] QC V1 fill=501.1ml\n[17] 28.11.2026 17:55:30|FL200|fw2.1|SNS|2.70|57.5|63.2|12.7|12140|0.1|RUN\n[18] 28.11.2026 17:56:00|FL200|fw2.1|SNS|2.12|61.4|63.1|11.9|12200|0.4|RUN\n[19] [MES 17:56] QC V2 fill=500.5ml\n[20] 28.11.2026 17:56:30|FL200|fw2.1|SNS|2.14|58.8|62.5|13.1|11820|0.3|RUN\n[21] 28.11.2026 17:57:00|FL200|fw2.1|SNS|2.16|59.4|63.2|11.2|12110|0.3|RUN\n[22] [MES 17:57] QC V3 fill=499.4ml\n[23] 28.11.2026 17:57:30|FL200|fw2.1|SNS|2.19|60.5|62.5|11.6|11840|0.5|RUN\n[24] 28.11.2026 17:58:00|FL200|fw2.1|SNS|1.82|58.4|64.7|12.5|12230|0.2|RUN\n[25] [MES 17:58] QC V4 fill=500.1ml\n[26] 28.11.2026 17:58:30|FL200|fw2.1|SNS|2.08|60.4|62.9|11.5|11940|0.1|RUN\n[27] 28.11.2026 17:59:00|FL200|fw2.1|SNS|2.60|58.2|63.9|12.4|12070|0.1|RUN\n[28] [MES 17:59] QC V5 fill=501.4ml\n[29] 28.11.2026 17:59:30|FL200|fw2.1|SNS|2.38|61.4|64.0|11.3|12140|0.1|RUN\n[30] [MES 17:59] OPR Schicht B: new operator on training today"}]

TOOLS = None

SAMPLING = {'temperature': 0.1}

EXTRA_SAMPLING = {'top_k': 50, 'repetition_penalty': 1.05}

RESPONSE_FORMAT = {'type': 'json_object'}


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
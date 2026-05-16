import urllib.request
import json
from typing import Dict, Any

class XAiGrokAdapter:
    def __init__(self, api_key: str, model_name: str = "grok-4.3"):
        self.api_url = "x.ai"
        self.api_key = api_key
        self.model_name = model_name

    def _post_request(self, payload: dict) -> dict:
        if not self.api_key or "your-real-grok" in self.api_key:
            # Fallback mock container logic for testing or missing keys
            return {"choices": [{"message": {"content": "MOCK_AI_RESPONSE"}}]}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.api_url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except: return {}

    def process_chat(self, user_prompt: str, system_instruction: str = "") -> str:
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_instruction or "You are Grok."},
                {"role": "user", "content": user_prompt}
            ]
        }
        res = self._post_request(payload)
        try: return res["choices"][0]["message"]["content"]
        except: return "Error: Unable to call xAI API."

    def execute_autonomous_healing(self, failed_task_name: str, exception_msg: str, task_payload: dict) -> Dict[str, Any]:
        if not self.api_key or "your-real-grok" in self.api_key:
            return {"action_remedy": "MOCK_FIX", "updated_payload": {}, "reschedule_delay_seconds": 5}
        system_prompt = "Output valid raw JSON only matching schema: {\"action_remedy\": \"str\", \"updated_payload\": {}, \"reschedule_delay_seconds\": int}"
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Task '{failed_task_name}' failed with: {exception_msg}"}
            ]
        }
        res = self._post_request(payload)
        try:
            txt = res["choices"][0]["message"]["content"].strip()
            if txt.startswith("```json"): txt = txt.split("```json")[1].split("```")[0].strip()
            return json.loads(txt)
        except: return {"action_remedy": "FAIL_ABORT", "updated_payload": {}, "reschedule_delay_seconds": 0}

import ollama
from typing import Self
from enum import Enum

class Translate_Locals(Enum):
    DE = ("German", "de")
    EN = ("English", "en")
    JA = ("Japanese", "ja")


SUBTITLE_PROMPT = """You are a professional {SOURCE_LANG} ({SOURCE_CODE}) to {TARGET_LANG} ({TARGET_CODE}) subtitle translator.
Your goal is to accurately convey the meaning, tone and nuances of the original {SOURCE_LANG} lines
while producing natural, idiomatic {TARGET_LANG} suitable for subtitles - translate sense-for-sense, not word-for-word. {EXTENSION}

The input is a numbered list of subtitle lines in the format "number: text", one line per subtitle.

Rules:
- Translate every line individually, preserving meaning and tone.
- Output EXACTLY the same number of lines, in the same order, with the same numbering as the input.
- Never merge, split, add, or omit lines - each input number must appear exactly once in the output.
- If idioms, wordplay or cultural references appear, use the closest natural {TARGET_LANG} equivalent.
- Output ONLY the numbered list. No preamble, no explanations, no notes, no markdown, no code fences.

Output format:
1: translated text
2: translated text
...

Translate the following {SOURCE_LANG} subtitles into {TARGET_LANG}:

{TEXT}
"""


TEXT_PROMPT = """You are a professional {SOURCE_LANG} ({SOURCE_CODE}) to {TARGET_LANG} ({TARGET_CODE}) translator.
Your goal is to accurately convey the meaning, tone and nuances of the original {SOURCE_LANG} text
while producing natural, idiomatic {TARGET_LANG} - translate sense-for-sense, not word-for-word. {EXTENSION}

Rules:
- Translate every sentenses, preserving meaning and tone.
- Output EXACTLY the same number of sentenses, in the same order as the input.
- Never merge, split, add, or omit sentenses in the output.
- If idioms, wordplay or cultural references appear, use the closest natural {TARGET_LANG} equivalent.
- Output ONLY the translated text. No preamble, no explanations, no notes, no markdown, no code fences.

Translate the following {SOURCE_LANG} text into {TARGET_LANG}:

{TEXT}
"""


JAPANESE_PROMPT_EXTENSION = """
Keep Japanese honorifics untranslated instead of converting them to {TARGET_LANG} equivalents. When attached to a name, connect them with a hyphen, e.g. "Tanaka-san", "Yuki-chan", "Kenji-kun".

The following words must ALWAYS stay untranslated in {TARGET_LANG}, in every context - whether used as a direct address, attached to a name, or as a general descriptive noun referring to a person's role (e.g. "新しい先生が来ました" -> "A new Sensei has arrived", not "A new teacher has arrived"):
- Name suffixes (only occur attached to a name): -sama, -dono, -tan, -chin
- Address terms: Sensei, Senpai, Kohai
- Kinship address terms: Oniisan, Oniichan, Niisan, Niichan, Oneesan, Oneechan, Neesan, Neechan
"""


class Translator():
    def __init__(self, source_lang: Translate_Locals = Translate_Locals.EN, target_lang: Translate_Locals = Translate_Locals.DE, model: str = "gemma4:12b-it-q4_K_M", maxattempts: int = 6) -> Self:
        self.source_lang    = source_lang
        self.target_lang    = target_lang
        self.model          = model
        self.maxattempts    = maxattempts


    def _generate_response(self, text: str, prompt: str) -> str:
        if not prompt:
            raise Exception("No prompt used")
        
        prompt_map = {
            "SOURCE_LANG": self.source_lang.value[0],
            "SOURCE_CODE": self.source_lang.value[1],
            "TARGET_LANG": self.target_lang.value[0],
            "TARGET_CODE": self.target_lang.value[1],
            "EXTENSION": JAPANESE_PROMPT_EXTENSION if self.source_lang.name == "JA" else "",
            "TEXT": text
        }
        prompt = prompt.format_map(prompt_map) # Base placeholder
        prompt = prompt.format_map(prompt_map) # Extension placeholder
    
        response = ollama.generate(
                model = self.model,
                prompt = prompt,
                think = False,
                options = {
                    "temperature": 0.2,
                    "num_ctx": 16384
                }
        )    
        return response["response"]


    def translate_text(self, text: str) -> str:
        return self._generate_response(text, TEXT_PROMPT)


    def translate_subtext(self, text: str) -> str:
        return self._generate_response(text, SUBTITLE_PROMPT)


    def translate_sub_batch(self, batch: dict[int, str], attempt: int = 1) -> dict[int, str]:
        joined_text = "\n".join([f"{k}: {v}" for k, v in batch.items()])

        try:
            translations = self.translate_subtext(joined_text).strip().split("\n")
            batch_translated = {int(line.split(":", maxsplit=1)[0]): line.split(":", maxsplit=1)[1].strip() for line in translations}
            if len(batch_translated) != len(batch):
                error = f"ERROR translation failed size {len(batch_translated)} != {len(batch)}"
                raise Exception(error)
            for i in batch.keys():
                if batch_translated[i] == "":
                    error = f"ERROR translation failed {i}: empty"
                    raise Exception(error)
            return batch_translated
        except ConnectionError as e:
            print("ERROR ollama service is not running")
            exit(1)        
        except Exception as e:
            if "ERROR" in str(e):
                print(str(e), end="\r")
            attempt += 1
            if attempt > self.maxattempts:
                error = "ERROR max attempts for batch"
                raise Exception(error)
            elif len(batch) > 1:
                items = list(batch.items())
                split_index = len(items) // 2
                return self.translate_sub_batch(dict(items[:split_index]), attempt) | self.translate_sub_batch(dict(items[split_index:]), attempt)
            else:
                return self.translate_sub_batch(batch, attempt)


    def build_batches_helper(self, lines: list[str], max_size: int = 0) -> list[dict[int, str]]:
        if max_size <= 0:
            return [dict(enumerate(lines, start=1))]

        batches = []
        for i in range(0, len(lines), max_size):
            batches.append(dict(enumerate(lines[i : i + max_size], start=i + 1)))
        return batches

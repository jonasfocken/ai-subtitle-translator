# ai-subtitle-translator

An AI subtitle translator. It translates ASS- and SRT-subtitles with LLMs using Ollama on your local gpu.  

## Requirements

- Python 3.12 or newer
- Ollama

## Installation

```bash
git clone https://github.com/jonasfocken/ai-subtitle-translator.git
cd ai-subtitle-translator

python -m venv .venv
.venv\Scripts\activate

pip install -e .
```

## Usage

```bash
# Basic CLI
python -m ai_subtitle_translator ./in_file.ass ./out_file.ass

# All arguments
python -m ai_subtitle_translator    [-h] [-model MODEL] [-source_lang {en,de,jp}] [-target_lang {en,de,jp}]
                                    [-batchsize BATCHSIZE] [-maxattempts MAXATTEMPTS] [--merge]
                                    in_path out_path

# positional arguments:
#   in_path                         The path to the base subtitle file (.ass or .srt)
#   out_path                        The path to the translated subtitle file (always .ass)
#
# options:
#   -h, --help                
#   -model MODEL                    The model to use for translation (default=gemma4:12b-it-q4_K_M)
#   -source_lang {en,de,jp}         The source language of the subtitle file (default=en)
#   -target_lang {en,de,jp}         The target language of the subtitle file (default=de)
#   -batchsize BATCHSIZE            The size of the translation batches (default=30)
#   -maxattempts MAXATTEMPTS        The max attampts for each batch (default=6)
#   --merge                         Merge subtitle lines for better translation
```

```python
# As module
from ai_subtitle_translator.main import Subtitle_Translator
from ai_subtitle_translator.translator import Translate_Locals

st = Subtitle_Translator(30, Translate_Locals.EN, Translate_Locals.DE, "gemma4:12b-it-q4_K_M", 6)
st.translate_sub("./in_file.ass", "./out_file.ass", merge=False)
```

## Further development

- Add more AI APIs
- Expand CLI
- Add more languages
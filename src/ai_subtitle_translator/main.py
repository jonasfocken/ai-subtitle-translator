from .translator import Translator, Translate_Locals
from .utils import ass, srt
from typing import Self
import os
import argparse


class Subtitle_Translator():
    def __init__(self, batch_size: int = 30, source_lang: Translate_Locals = Translate_Locals.EN, target_lang: Translate_Locals = Translate_Locals.DE, model: str = "gemma4:12b-it-q4_K_M", maxattempts: int = 6) -> Self:
        self.translator = Translator(source_lang, target_lang, model, maxattempts)
        self.batch_size = batch_size


    def translate_sub(self, in_path: str, out_path: str, filter_map: dict[str, list[str]] | None = None, style_map: dict[str, str] | None = None, replace_list: list[tuple[str, str]] | None = None, merge: bool = False, head: list[str] | None = None):
        if not os.path.exists(in_path):
            return False

        if self.translator.maxattempts <= 0:
            return False
        if self.batch_size <= 0:
            return False

        if filter_map is None:
            filter_map = {}
        if style_map is None:
            style_map = {}
        if head is None:
            head = []

        if in_path.endswith(".ass"):
            raw_head, lines = ass.load_subs(in_path, filter_map, style_map, replace_list, merge)
        elif in_path.endswith(".srt"):
            raw_head, lines = srt.load_subs(in_path, replace_list, merge)
        else:
            return False
        
        head = head if len(head) > 0 else raw_head

        translations = {}
        batches = self.translator.build_batches_helper([line.text.replace("\\N", " ").lstrip("-").strip() for line in lines], self.batch_size)
        counter = 0
        for batch in batches:
            counter += 1
            print(f"Processing batch {counter:02} of {len(batches):02}", end="\r")
            translations |= self.translator.translate_sub_batch(batch)
            print(" "*40, end="\r")

        for i in range(0, len(lines)):
            lines[i].translation = translations[i + 1]

        ass.save(out_path, head, lines)
        return True


def main():
    parser = argparse.ArgumentParser(description='Translates a subtitle file with ollama')
    parser.add_argument('in_path', type=str, help='The path to the base subtitle file (.ass or .srt)')
    parser.add_argument('out_path', type=str, help='The path to the translated subtitle file (always .ass)')
    parser.add_argument('-model', default="gemma4:12b-it-q4_K_M", type=str, help='The model to use for translation (default=gemma4:12b-it-q4_K_M)')
    parser.add_argument('-source_lang', default="en", type=str.lower, choices=["en", "de", "jp"], help='The source language of the subtitle file (default=en)')
    parser.add_argument('-target_lang', default="de", type=str.lower, choices=["en", "de", "jp"], help='The target language of the subtitle file (default=de)')
    parser.add_argument('-batchsize', default=30, type=int, help='The size of the translation batches (default=30)')
    parser.add_argument('-maxattempts', default=6, type=int, help='The max attampts for each batch (default=6)')
    parser.add_argument('--merge', default=False, action='store_const', const=True, help='Merge subtitle lines for better translation')
    args = parser.parse_args()

    if not args.out_path.endswith(".ass"):
        args.out_path + ".ass"

    if args.in_path == args.out_path:
        print("IN and OUT paths are equal")
        return False

    if args.source_lang == "en":
        source_lang = Translate_Locals.EN
    elif args.source_lang == "de":
        source_lang = Translate_Locals.DE
    elif args.source_lang == "jp":
        source_lang = Translate_Locals.JP
    else:
        return False

    if args.target_lang == "en":
        target_lang = Translate_Locals.EN
    elif args.target_lang == "de":
        target_lang = Translate_Locals.DE
    elif args.target_lang == "jp":
        target_lang = Translate_Locals.JP
    else:
        return False

    if args.batchsize <= 0:
        print("Batchsize must be bigger than 0")
        return False

    if args.maxattempts <= 0:
        print("Maxattempts must be bigger than 0")
        return False

    st = Subtitle_Translator(args.batchsize, source_lang, target_lang, args.model, args.maxattempts)
    return st.translate_sub(args.in_path, args.out_path, merge=args.merge)
        
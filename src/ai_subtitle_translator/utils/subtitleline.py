from typing import Self


class Subtitleline():
    def __init__(self, start: str | None = None, end: str | None = None, style: str | None = None, name: str | None = None, text: str | None = None, tranlation: str | None = None) -> Self:
        self.start          = start
        self.end            = end
        self.style          = style
        self.name           = name
        self.text           = text
        self.translation    = tranlation


    def copy(self) -> Self:
        return Subtitleline(self.start, self.end, self.style, self.name, self.text, self.translation)


    def to_string(self) -> str:
        return f"{"Comment" if self.name == "MERGED" else "Dialogue"}: 0,{self.start},{self.end},{self.style},{self.name },0,0,0,,{self.translation}{{{self.text}}}\n"
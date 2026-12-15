"""搜索框关键字解析。

文件名 / 子表名输入框支持一次搜索多个名称，多个关键字之间是「任一命中」(OR)：

    年报, 预算表；季度总结  "2024 年度报表"

分隔符：英文逗号、中文逗号、顿号、英文/中文分号、空白（空格/Tab/换行）。
名称本身含空格或分隔符时，用英文或中文引号包住，整段视为一个关键字。
"""

from typing import List

_SEPARATORS = frozenset(' \t\r\n,，、;；')
# 起始引号 -> 结束引号
_QUOTE_PAIRS = {'"': '"', "'": "'", '“': '”', '‘': '’'}


def split_keywords(text: str) -> List[str]:
    """把输入框文本拆成去重后的关键字列表（不区分大小写去重，保留原始大小写）。"""
    if not text:
        return []

    tokens: List[str] = []
    buffer: List[str] = []
    closing_quote = None

    for char in text:
        if closing_quote:
            if char == closing_quote:
                closing_quote = None
            else:
                buffer.append(char)
            continue
        if char in _QUOTE_PAIRS:
            closing_quote = _QUOTE_PAIRS[char]
            continue
        if char in _SEPARATORS:
            token = ''.join(buffer).strip()
            if token:
                tokens.append(token)
            buffer = []
            continue
        buffer.append(char)

    token = ''.join(buffer).strip()
    if token:
        tokens.append(token)

    return _dedupe(tokens)


def _dedupe(keywords: List[str]) -> List[str]:
    """去掉首尾空白与空项，并按小写去重（保留首次出现的写法）。"""
    result: List[str] = []
    seen = set()
    for keyword in keywords or []:
        normalized = (keyword or '').strip()
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(normalized)
    return result

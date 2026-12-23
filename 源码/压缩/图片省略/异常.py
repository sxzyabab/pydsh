from __future__ import annotations

class 图片省略错误(Exception):
    '图片省略投影或选图失败'
    def __init__(自身,消息:str):
        '记下失败说明'
        super().__init__(消息)
